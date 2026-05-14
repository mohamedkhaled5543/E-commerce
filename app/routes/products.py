"""
app/routes/products.py
─────────────────────────────────────────────────────────────────────────────
FIX: Added proper response_model to GET /categories and GET /categories/{id}
     so OpenAPI docs and type checking work correctly.

Category endpoints:
  GET    /api/v1/categories          → list all            [public]
  GET    /api/v1/categories/{id}     → single category     [public]
  POST   /api/v1/categories          → create              [admin]
  PUT    /api/v1/categories/{id}     → update              [admin]
  DELETE /api/v1/categories/{id}     → soft-delete         [admin]

Product endpoints:
  GET    /api/v1/products            → paginated list with filters [public]
  GET    /api/v1/products/{id}       → single product              [public]
  POST   /api/v1/products            → create                      [admin]
  PUT    /api/v1/products/{id}       → update                      [admin]
  DELETE /api/v1/products/{id}       → soft-delete                 [admin]
─────────────────────────────────────────────────────────────────────────────
"""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user, require_admin
from app.database import get_db
from app.models.user import User
from app.schemas.product import (
    CategoryCreate, CategoryResponse, CategoryUpdate,
    ProductCreate, ProductListResponse, ProductResponse, ProductUpdate,
)
from app.services import product as product_service

# ─── Categories router ────────────────────────────────────────────────────────
categories_router = APIRouter(prefix="/categories", tags=["Categories"])


@categories_router.get(
    "",
    response_model=list[CategoryResponse],
    summary="List all active categories [Public]",
)
def list_categories(db: Session = Depends(get_db)):
    """Returns all active categories. Response is cached in Redis."""
    return product_service.get_all_categories(db)


@categories_router.get(
    "/{category_id}",
    response_model=CategoryResponse,
    summary="Get category by ID [Public]",
)
def get_category(category_id: int, db: Session = Depends(get_db)):
    """Fetch a single category by ID. Response is cached in Redis."""
    return product_service.get_category_by_id(category_id, db)


@categories_router.post(
    "",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a category [Admin only]",
)
def create_category(
    payload: CategoryCreate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return product_service.create_category(payload, db)


@categories_router.put(
    "/{category_id}",
    response_model=CategoryResponse,
    summary="Update a category [Admin only]",
)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return product_service.update_category(category_id, payload, db)


@categories_router.delete(
    "/{category_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a category [Admin only]",
)
def delete_category(
    category_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return product_service.delete_category(category_id, db)


# ─── Products router ──────────────────────────────────────────────────────────
products_router = APIRouter(prefix="/products", tags=["Products"])


@products_router.get(
    "",
    response_model=ProductListResponse,
    summary="List products with search, filter, and pagination [Public]",
)
def list_products(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=10, ge=1, le=100, description="Items per page"),
    search: str | None = Query(default=None, description="Search in name and description"),
    category_id: int | None = Query(default=None, description="Filter by category"),
    min_price: float | None = Query(default=None, ge=0, description="Minimum price"),
    max_price: float | None = Query(default=None, ge=0, description="Maximum price"),
    db: Session = Depends(get_db),
):
    """
    Returns a paginated list of active products.
    Supports free-text search, category filter, and price range filter.
    Results are cached per unique combination of filters.
    """
    return product_service.get_all_products(
        db, page, page_size, search, category_id, min_price, max_price
    )


@products_router.get(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Get a product by ID [Public]",
)
def get_product(product_id: int, db: Session = Depends(get_db)):
    """Fetch a single product by ID. Response is cached in Redis."""
    return product_service.get_product_by_id(product_id, db)


@products_router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a product [Admin only]",
)
def create_product(
    payload: ProductCreate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return product_service.create_product(payload, db)


@products_router.put(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Update a product [Admin only]",
)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return product_service.update_product(product_id, payload, db)


@products_router.delete(
    "/{product_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a product [Admin only]",
)
def delete_product(
    product_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return product_service.delete_product(product_id, db)
