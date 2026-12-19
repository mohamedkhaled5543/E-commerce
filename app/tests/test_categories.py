"""
app/tests/test_categories.py
─────────────────────────────────────────────────────────────────────────────
Category CRUD end-to-end + regression tests for fixed behaviours:
  - soft-deleted category is no longer publicly readable
  - renaming a category to an existing name returns 409 (not 500)
  - created product response embeds its category
  - product category can be cleared with category_id: null
  - duplicate order lines cannot oversell stock
  - cancelling via status update restores stock
  - changing a user's email to a taken one returns 409 (not 500)
─────────────────────────────────────────────────────────────────────────────
"""

CATEGORIES_URL = "/api/v1/categories"
PRODUCTS_URL = "/api/v1/products"
ORDERS_URL = "/api/v1/orders"


def _make_category(client, admin_headers, name="Gadgets"):
    resp = client.post(CATEGORIES_URL, json={"name": name}, headers=admin_headers)
    assert resp.status_code == 201, resp.text
    return resp.json()


def _make_product(client, admin_headers, category_id=None, stock=10, name="Widget"):
    resp = client.post(
        PRODUCTS_URL,
        json={
            "name": name,
            "price": 10.0,
            "stock_quantity": stock,
            "category_id": category_id,
        },
        headers=admin_headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestCategoryCrud:
    def test_create_list_get_update_delete(self, client, admin_headers):
        category = _make_category(client, admin_headers, "Audio")
        assert category["name"] == "Audio"
        assert category["is_active"] is True

        listed = client.get(CATEGORIES_URL)
        assert listed.status_code == 200
        assert any(c["id"] == category["id"] for c in listed.json())

        fetched = client.get(f"{CATEGORIES_URL}/{category['id']}")
        assert fetched.status_code == 200
        assert fetched.json()["name"] == "Audio"

        updated = client.put(
            f"{CATEGORIES_URL}/{category['id']}",
            json={"description": "Headphones and speakers"},
            headers=admin_headers,
        )
        assert updated.status_code == 200
        assert updated.json()["description"] == "Headphones and speakers"

        deleted = client.delete(
            f"{CATEGORIES_URL}/{category['id']}", headers=admin_headers
        )
        assert deleted.status_code == 200

    def test_deleted_category_not_publicly_readable(self, client, admin_headers):
        category = _make_category(client, admin_headers, "Temporary")
        client.delete(f"{CATEGORIES_URL}/{category['id']}", headers=admin_headers)

        assert client.get(f"{CATEGORIES_URL}/{category['id']}").status_code == 404
        listed = client.get(CATEGORIES_URL).json()
        assert all(c["id"] != category["id"] for c in listed)

    def test_rename_to_existing_name_conflicts(self, client, admin_headers):
        _make_category(client, admin_headers, "First")
        second = _make_category(client, admin_headers, "Second")
        resp = client.put(
            f"{CATEGORIES_URL}/{second['id']}",
            json={"name": "First"},
            headers=admin_headers,
        )
        assert resp.status_code == 409

    def test_customer_cannot_create_category(self, client, customer_headers):
        resp = client.post(
            CATEGORIES_URL, json={"name": "Nope"}, headers=customer_headers
        )
        assert resp.status_code == 403


class TestProductCategoryLink:
    def test_created_product_embeds_category(self, client, admin_headers):
        category = _make_category(client, admin_headers, "Embedded")
        product = _make_product(client, admin_headers, category_id=category["id"])
        assert product["category_id"] == category["id"]
        assert product["category"]["name"] == "Embedded"

    def test_product_category_can_be_cleared(self, client, admin_headers):
        category = _make_category(client, admin_headers, "Clearable")
        product = _make_product(client, admin_headers, category_id=category["id"])
        resp = client.put(
            f"{PRODUCTS_URL}/{product['id']}",
            json={"category_id": None},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["category_id"] is None
        assert resp.json()["category"] is None


class TestOrderRegressions:
    def test_duplicate_lines_cannot_oversell(self, client, customer_headers, admin_headers):
        product = _make_product(client, admin_headers, stock=10, name="Scarce")
        resp = client.post(
            ORDERS_URL,
            json={"items": [
                {"product_id": product["id"], "quantity": 6},
                {"product_id": product["id"], "quantity": 6},
            ]},
            headers=customer_headers,
        )
        assert resp.status_code == 400
        after = client.get(f"{PRODUCTS_URL}/{product['id']}").json()
        assert after["stock_quantity"] == 10

    def test_duplicate_lines_within_stock_merge(self, client, customer_headers, admin_headers):
        product = _make_product(client, admin_headers, stock=10, name="Plenty")
        resp = client.post(
            ORDERS_URL,
            json={"items": [
                {"product_id": product["id"], "quantity": 2},
                {"product_id": product["id"], "quantity": 3},
            ]},
            headers=customer_headers,
        )
        assert resp.status_code == 201, resp.text
        assert resp.json()["total_amount"] == "50.00"
        after = client.get(f"{PRODUCTS_URL}/{product['id']}").json()
        assert after["stock_quantity"] == 5

    def test_status_cancel_restores_stock(self, client, customer_headers, admin_headers):
        product = _make_product(client, admin_headers, stock=10, name="Restock")
        order = client.post(
            ORDERS_URL,
            json={"items": [{"product_id": product["id"], "quantity": 4}]},
            headers=customer_headers,
        ).json()
        assert client.get(f"{PRODUCTS_URL}/{product['id']}").json()["stock_quantity"] == 6

        resp = client.put(
            f"{ORDERS_URL}/{order['id']}/status",
            json={"status": "cancelled"},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert client.get(f"{PRODUCTS_URL}/{product['id']}").json()["stock_quantity"] == 10


class TestUserRegressions:
    def test_change_email_to_taken_email_conflicts(self, client, customer_headers):
        me = client.get("/api/v1/auth/me", headers=customer_headers).json()
        resp = client.put(
            f"/api/v1/users/{me['id']}",
            json={"email": "admin@ecommerce.com"},
            headers=customer_headers,
        )
        assert resp.status_code == 409


class TestCartWithoutRedis:
    def test_cart_survives_without_redis(self, client, customer_headers, admin_headers):
        """No Redis running: in-memory fallback keeps the cart consistent."""
        product = _make_product(client, admin_headers, stock=5, name="FallbackItem")
        added = client.post(
            "/api/v1/cart",
            json={"product_id": product["id"], "quantity": 2},
            headers=customer_headers,
        )
        assert added.status_code == 200
        fetched = client.get("/api/v1/cart", headers=customer_headers)
        assert fetched.status_code == 200
        assert fetched.json()["items"][0]["quantity"] == 2
        cleared = client.delete("/api/v1/cart", headers=customer_headers)
        assert cleared.status_code == 204
        assert client.get("/api/v1/cart", headers=customer_headers).json()["items"] == []
