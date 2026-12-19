"""
app/schemas/category.py
─────────────────────────────────────────────────────────────────────────────
Pydantic schemas for Category request/response validation.

Defined next to the product schemas in app/schemas/product.py (ProductResponse
embeds CategoryResponse); re-exported here so
`from app.schemas.category import CategoryCreate` works as expected.
─────────────────────────────────────────────────────────────────────────────
"""

from app.schemas.product import CategoryCreate, CategoryResponse, CategoryUpdate

__all__ = ["CategoryCreate", "CategoryUpdate", "CategoryResponse"]
