"""
app/routes/cart.py
─────────────────────────────────────────────────────────────────────────────
Shopping cart endpoints (Redis-backed, per user session):

  GET    /api/v1/cart          → view current cart
  POST   /api/v1/cart          → add / update item in cart
  DELETE /api/v1/cart/{id}     → remove item from cart
  DELETE /api/v1/cart          → clear entire cart
─────────────────────────────────────────────────────────────────────────────
Member responsibility: Member 3 (orders-cart branch)
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user
from app.database import get_db
from app.models.user import User
from app.schemas.cart import CartItemAdd, CartResponse
from app.services import cart as cart_service

router = APIRouter(prefix="/cart", tags=["Cart"])


@router.get(
    "",
    response_model=CartResponse,
    summary="View current cart [Customer / Admin]",
)
def get_cart(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Return all items currently in the authenticated user's cart."""
    return cart_service.get_cart(current_user.id, db)


@router.post(
    "",
    response_model=CartResponse,
    summary="Add or update item in cart [Customer / Admin]",
)
def add_to_cart(
    payload: CartItemAdd,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Add a product to the cart or update its quantity.
    If the product is already in the cart, its quantity is replaced.
    Validates stock availability before adding.
    """
    return cart_service.add_to_cart(
        current_user.id, payload.product_id, payload.quantity, db
    )


@router.delete(
    "/{product_id}",
    response_model=CartResponse,
    summary="Remove item from cart [Customer / Admin]",
)
def remove_from_cart(
    product_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Remove a specific product from the cart."""
    return cart_service.remove_from_cart(current_user.id, product_id, db)


@router.delete(
    "",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Clear entire cart [Customer / Admin]",
)
def clear_cart(
    current_user: User = Depends(get_current_active_user),
):
    """Remove all items from the cart."""
    cart_service.clear_cart(current_user.id)
