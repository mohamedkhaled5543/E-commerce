"""
app/schemas/order.py
─────────────────────────────────────────────────────────────────────────────
Pydantic v2 schemas for Order and OrderItem request/response validation.
─────────────────────────────────────────────────────────────────────────────
Member responsibility: Member 3 (orders-cart branch)
"""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field

from app.models.order import OrderStatus


# ─── Order Item schemas ───────────────────────────────────────────────────────

class OrderItemCreate(BaseModel):
    """A single line item when placing an order."""
    product_id: int
    quantity: Annotated[int, Field(gt=0, examples=[2])]


class OrderItemResponse(BaseModel):
    """A single line item in an order response."""
    id: int
    product_id: int
    product_name: str = ""        # Populated from the relationship
    quantity: int
    unit_price: Decimal
    subtotal: Decimal

    model_config = {"from_attributes": True}


# ─── Order schemas ────────────────────────────────────────────────────────────

class OrderCreate(BaseModel):
    """Body for POST /orders — customer places a new order."""
    items: Annotated[
        list[OrderItemCreate],
        Field(min_length=1, description="At least one item required"),
    ]
    shipping_address: Annotated[
        str | None,
        Field(max_length=500, default=None, examples=["123 Nile St, Cairo, Egypt"]),
    ]


class OrderStatusUpdate(BaseModel):
    """Body for PUT /orders/{id}/status — admin updates order status."""
    status: OrderStatus


class OrderResponse(BaseModel):
    """Full order representation returned to clients."""
    id: int
    user_id: int
    status: OrderStatus
    total_amount: Decimal
    shipping_address: str | None
    items: list[OrderItemResponse]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrderListResponse(BaseModel):
    """Paginated order list wrapper."""
    items: list[OrderResponse]
    total: int
    page: int
    page_size: int
    total_pages: int