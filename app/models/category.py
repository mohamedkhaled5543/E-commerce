"""
app/models/category.py
─────────────────────────────────────────────────────────────────────────────
Category ORM model.

The Category table is defined next to Product in app/models/product.py
because the two models reference each other. This module re-exports it so
`from app.models.category import Category` works as expected.
─────────────────────────────────────────────────────────────────────────────
"""

from app.models.product import Category

__all__ = ["Category"]
