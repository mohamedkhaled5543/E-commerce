"""
app/models/order.py
─────────────────────────────────────────────────────────────────────────────
SQLAlchemy ORM models for `orders` and `order_items` tables.

Order lifecycle:
  PENDING → CONFIRMED → SHIPPED → DELIVERED
  Any state → CANCELLED  (if not yet DELIVERED)

Relationships:
  User       1 ──< Orders
  Order      1 ──< OrderItems
  Product    1 ──< OrderItems
─────────────────────────────────────────────────────────────────────────────
Member responsibility: Member 3 (orders-cart branch)
"""

import enum
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    DateTime, Enum, ForeignKey, Integer,
    Numeric, String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class OrderStatus(str, enum.Enum):
    """Valid order statuses with their allowed transitions."""
    PENDING = "pending"        # Created, awaiting confirmation
    CONFIRMED = "confirmed"    # Confirmed by admin / payment received
    SHIPPED = "shipped"        # Dispatched from warehouse
    DELIVERED = "delivered"    # Customer received the order
    CANCELLED = "cancelled"    # Cancelled before delivery


class Order(Base):
    __tablename__ = "orders"

    # ── Primary key ──────────────────────────────────────────────────────────
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # ── Foreign key ──────────────────────────────────────────────────────────
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ── Order details ────────────────────────────────────────────────────────
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus),
        default=OrderStatus.PENDING,
        nullable=False,
        index=True,
    )

    # Snapshot of total at time of order; recalculated on item changes
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )

    # Optional delivery address stored as free text for simplicity
    shipping_address: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    # ── Timestamps ───────────────────────────────────────────────────────────
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # ── Relationships ────────────────────────────────────────────────────────
    user: Mapped["User"] = relationship("User", back_populates="orders")  # noqa: F821
    items: Mapped[list["OrderItem"]] = relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return (
            f"<Order id={self.id} user_id={self.user_id} "
            f"status={self.status} total={self.total_amount}>"
        )


class OrderItem(Base):
    __tablename__ = "order_items"

    # ── Primary key ──────────────────────────────────────────────────────────
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # ── Foreign keys ─────────────────────────────────────────────────────────
    order_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # ── Line item details ────────────────────────────────────────────────────
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)

    # Snapshot of the unit price at time of order so historical orders
    # are not affected by future price changes
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    # ── Relationships ────────────────────────────────────────────────────────
    order: Mapped["Order"] = relationship("Order", back_populates="items")
    product: Mapped["Product"] = relationship(  # noqa: F821
        "Product", back_populates="order_items"
    )

    @property
    def subtotal(self) -> Decimal:
        """Computed line total: quantity × unit_price."""
        return self.quantity * self.unit_price

    def __repr__(self) -> str:
        return (
            f"<OrderItem id={self.id} order_id={self.order_id} "
            f"product_id={self.product_id} qty={self.quantity}>"
        )