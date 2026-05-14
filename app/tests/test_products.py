"""
app/tests/test_products.py
─────────────────────────────────────────────────────────────────────────────
Tests for categories and products:
  - CRUD operations (admin creates/updates/deletes; public reads)
  - Role-based access (customer cannot create/delete)
  - Pagination and filtering
  - Validation errors
─────────────────────────────────────────────────────────────────────────────
Member responsibility: Member 4 (testing-dashboard branch)
"""

import pytest

CATEGORIES_URL = "/api/v1/categories"
PRODUCTS_URL = "/api/v1/products"

CATEGORY_DATA = {"name": "Electronics", "description": "Electronic devices and gadgets"}
PRODUCT_DATA = {
    "name": "Wireless Headphones",
    "description": "Noise-cancelling Bluetooth headphones",
    "price": 99.99,
    "stock_quantity": 50,
}


# ──────────────────────────────────────────────────────────────────────────────
# CATEGORY TESTS
# ──────────────────────────────────────────────────────────────────────────────

class TestCategoryAccess:
    def test_list_categories_public(self, client):
        """Anyone can list categories without authentication."""
        resp = client.get(CATEGORIES_URL)
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_create_category_admin(self, client, admin_headers):
        resp = client.post(CATEGORIES_URL, json=CATEGORY_DATA, headers=admin_headers)
        assert resp.status_code == 201
        assert resp.json()["name"] == CATEGORY_DATA["name"]

    def test_create_category_customer_forbidden(self, client, customer_headers):
        resp = client.post(CATEGORIES_URL, json=CATEGORY_DATA, headers=customer_headers)
        assert resp.status_code == 403

    def test_create_category_unauthenticated(self, client):
        resp = client.post(CATEGORIES_URL, json=CATEGORY_DATA)
        assert resp.status_code == 403

    def test_create_duplicate_category(self, client, admin_headers):
        client.post(CATEGORIES_URL, json=CATEGORY_DATA, headers=admin_headers)
        resp = client.post(CATEGORIES_URL, json=CATEGORY_DATA, headers=admin_headers)
        assert resp.status_code == 409

    def test_update_category_admin(self, client, admin_headers):
        cat = client.post(CATEGORIES_URL, json=CATEGORY_DATA, headers=admin_headers).json()
        resp = client.put(
            f"{CATEGORIES_URL}/{cat['id']}",
            json={"name": "Updated Electronics"},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated Electronics"

    def test_delete_category_admin(self, client, admin_headers):
        cat = client.post(CATEGORIES_URL, json=CATEGORY_DATA, headers=admin_headers).json()
        resp = client.delete(f"{CATEGORIES_URL}/{cat['id']}", headers=admin_headers)
        assert resp.status_code == 200

    def test_get_category_not_found(self, client):
        resp = client.get(f"{CATEGORIES_URL}/99999")
        assert resp.status_code == 404


# ──────────────────────────────────────────────────────────────────────────────
# PRODUCT TESTS
# ──────────────────────────────────────────────────────────────────────────────

class TestProductCRUD:
    def _create_category(self, client, admin_headers):
        return client.post(CATEGORIES_URL, json=CATEGORY_DATA, headers=admin_headers).json()

    def test_list_products_public(self, client):
        resp = client.get(PRODUCTS_URL)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data

    def test_create_product_admin(self, client, admin_headers):
        cat = self._create_category(client, admin_headers)
        payload = {**PRODUCT_DATA, "category_id": cat["id"]}
        resp = client.post(PRODUCTS_URL, json=payload, headers=admin_headers)
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == PRODUCT_DATA["name"]
        assert float(data["price"]) == PRODUCT_DATA["price"]

    def test_create_product_customer_forbidden(self, client, customer_headers, admin_headers):
        cat = self._create_category(client, admin_headers)
        payload = {**PRODUCT_DATA, "category_id": cat["id"]}
        resp = client.post(PRODUCTS_URL, json=payload, headers=customer_headers)
        assert resp.status_code == 403

    def test_get_product_by_id(self, client, admin_headers):
        cat = self._create_category(client, admin_headers)
        product = client.post(PRODUCTS_URL, json={**PRODUCT_DATA, "category_id": cat["id"]}, headers=admin_headers).json()
        resp = client.get(f"{PRODUCTS_URL}/{product['id']}")
        assert resp.status_code == 200
        assert resp.json()["id"] == product["id"]

    def test_get_product_not_found(self, client):
        resp = client.get(f"{PRODUCTS_URL}/99999")
        assert resp.status_code == 404

    def test_update_product_admin(self, client, admin_headers):
        cat = self._create_category(client, admin_headers)
        product = client.post(PRODUCTS_URL, json={**PRODUCT_DATA, "category_id": cat["id"]}, headers=admin_headers).json()
        resp = client.put(
            f"{PRODUCTS_URL}/{product['id']}",
            json={"price": 79.99, "stock_quantity": 30},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert float(resp.json()["price"]) == 79.99

    def test_delete_product_admin(self, client, admin_headers):
        cat = self._create_category(client, admin_headers)
        product = client.post(PRODUCTS_URL, json={**PRODUCT_DATA, "category_id": cat["id"]}, headers=admin_headers).json()
        resp = client.delete(f"{PRODUCTS_URL}/{product['id']}", headers=admin_headers)
        assert resp.status_code == 200

    def test_create_product_negative_price(self, client, admin_headers):
        payload = {**PRODUCT_DATA, "price": -10}
        resp = client.post(PRODUCTS_URL, json=payload, headers=admin_headers)
        assert resp.status_code == 422

    def test_create_product_invalid_category(self, client, admin_headers):
        payload = {**PRODUCT_DATA, "category_id": 99999}
        resp = client.post(PRODUCTS_URL, json=payload, headers=admin_headers)
        assert resp.status_code == 404


class TestProductFiltering:
    def _setup_products(self, client, admin_headers):
        cat = client.post(CATEGORIES_URL, json=CATEGORY_DATA, headers=admin_headers).json()
        client.post(PRODUCTS_URL, json={**PRODUCT_DATA, "category_id": cat["id"]}, headers=admin_headers)
        client.post(PRODUCTS_URL, json={
            "name": "Budget Speaker",
            "price": 19.99,
            "stock_quantity": 100,
            "category_id": cat["id"],
        }, headers=admin_headers)
        return cat

    def test_search_by_name(self, client, admin_headers):
        self._setup_products(client, admin_headers)
        resp = client.get(f"{PRODUCTS_URL}?search=Headphones")
        assert resp.status_code == 200
        items = resp.json()["items"]
        assert all("headphones" in i["name"].lower() or "headphone" in i["name"].lower() for i in items)

    def test_filter_by_max_price(self, client, admin_headers):
        self._setup_products(client, admin_headers)
        resp = client.get(f"{PRODUCTS_URL}?max_price=30")
        assert resp.status_code == 200
        for item in resp.json()["items"]:
            assert float(item["price"]) <= 30

    def test_pagination(self, client, admin_headers):
        self._setup_products(client, admin_headers)
        resp = client.get(f"{PRODUCTS_URL}?page=1&page_size=1")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) <= 1
        assert data["page"] == 1