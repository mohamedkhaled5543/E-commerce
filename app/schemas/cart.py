"""
app/schemas/cart.py
─────────────────────────────────────────────────────────────────────────────
Pydantic schemas for the in-session shopping cart (server-side, per user).
Cart is stored in Redis — no DB table required.
─────────────────────────────────────────────────────────────────────────────
Member responsibility: Member 3 (orders-cart branch)
"""

from pydantic import BaseModel, Field


class CartItemAdd(BaseModel):
    """Payload to add or update a product in the cart."""
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., ge=1)


class CartItemResponse(BaseModel):
    """Single cart line item."""
    product_id: int
    product_name: str
    unit_price: float
    quantity: int
    subtotal: float


class CartResponse(BaseModel):
    """Full cart for the current user."""
    user_id: int
    items: list[CartItemResponse]
    total: float
