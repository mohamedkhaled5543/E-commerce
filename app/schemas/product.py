"""
app/schemas/product.py
─────────────────────────────────────────────────────────────────────────────
Pydantic v2 schemas for Category and Product request/response validation.
─────────────────────────────────────────────────────────────────────────────
Member responsibility: Member 2 (products-categories branch)
"""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field


# ══════════════════════════════════════════════════════════════════════════════
# CATEGORY SCHEMAS
# ══════════════════════════════════════════════════════════════════════════════

class CategoryCreate(BaseModel):
    """Body for POST /categories — admin only."""
    name: Annotated[str, Field(min_length=1, max_length=100, examples=["Electronics"])]
    description: Annotated[str | None, Field(default=None, max_length=500)]


class CategoryUpdate(BaseModel):
    """Body for PUT /categories/{id} — all fields optional."""
    name: Annotated[str | None, Field(min_length=1, max_length=100, default=None)]
    description: Annotated[str | None, Field(default=None, max_length=500)]
    is_active: bool | None = None


class CategoryResponse(BaseModel):
    """Returned by all category endpoints."""
    id: int
    name: str
    description: str | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ══════════════════════════════════════════════════════════════════════════════
# PRODUCT SCHEMAS
# ══════════════════════════════════════════════════════════════════════════════

class ProductCreate(BaseModel):
    """Body for POST /products — admin only."""
    name: Annotated[str, Field(min_length=1, max_length=200, examples=["Wireless Headphones"])]
    description: Annotated[str | None, Field(default=None)]
    price: Annotated[Decimal, Field(gt=0, decimal_places=2, examples=[49.99])]
    stock_quantity: Annotated[int, Field(ge=0, default=0)]
    category_id: int | None = None


class ProductUpdate(BaseModel):
    """Body for PUT /products/{id} — admin only, all fields optional."""
    name: Annotated[str | None, Field(min_length=1, max_length=200, default=None)]
    description: str | None = None
    price: Annotated[Decimal | None, Field(gt=0, decimal_places=2, default=None)]
    stock_quantity: Annotated[int | None, Field(ge=0, default=None)]
    category_id: int | None = None
    is_active: bool | None = None


class ProductResponse(BaseModel):
    """Returned by all product endpoints."""
    id: int
    name: str
    description: str | None
    price: Decimal
    stock_quantity: int
    is_active: bool
    category_id: int | None
    category: CategoryResponse | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProductListResponse(BaseModel):
    """Paginated product list wrapper."""
    items: list[ProductResponse]
    total: int
    page: int
    page_size: int
    total_pages: int