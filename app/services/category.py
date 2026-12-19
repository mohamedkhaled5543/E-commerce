"""
app/services/category.py
─────────────────────────────────────────────────────────────────────────────
Category business logic (CRUD + Redis cache invalidation).

Implemented in app/services/product.py next to the product service
(Member 2 owned products + categories + caching); re-exported here.
─────────────────────────────────────────────────────────────────────────────
"""

from app.services.product import (
    create_category,
    delete_category,
    get_all_categories,
    get_category_by_id,
    update_category,
)

__all__ = [
    "get_all_categories",
    "get_category_by_id",
    "create_category",
    "update_category",
    "delete_category",
]
