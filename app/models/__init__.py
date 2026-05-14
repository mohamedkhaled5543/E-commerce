"""
app/models/__init__.py
─────────────────────────────────────────────────────────────────────────────
Import all ORM models so that SQLAlchemy's metadata knows about every table.
This file MUST be imported before calling Base.metadata.create_all() or
running Alembic migrations.
─────────────────────────────────────────────────────────────────────────────
"""
from app.database import Base
from app.models.user import User
from app.models.product import Category, Product
from app.models.order import Order, OrderItem

from app.models.user import User, UserRole          # noqa: F401
from app.models.product import Category, Product    # noqa: F401
from app.models.order import Order, OrderItem, OrderStatus  # noqa: F401

__all__ = [
    "User",
    "UserRole",
    "Category",
    "Product",
    "Order",
    "OrderItem",
    "OrderStatus",
]