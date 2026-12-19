"""
app/services/product.py
─────────────────────────────────────────────────────────────────────────────
Business logic for categories and products.
Implements Cache-Aside: reads check Redis first; writes invalidate cache.
─────────────────────────────────────────────────────────────────────────────
Member responsibility: Member 2 (products-categories branch)
"""

import math
from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from loguru import logger

from app.models.product import Category, Product
from app.schemas.product import (
    CategoryCreate, CategoryUpdate, CategoryResponse,
    ProductCreate, ProductUpdate, ProductResponse, ProductListResponse,
)
from app.services.cache import cache_get, cache_set, cache_delete, cache_delete_pattern


# ══════════════════════════════════════════════════════════════════════════════
# CATEGORY SERVICE
# ══════════════════════════════════════════════════════════════════════════════

def get_all_categories(db: Session) -> list[CategoryResponse]:
    """Return all active categories. Result is cached."""
    key = "categories:all"
    cached = cache_get(key)
    if cached is not None:
        return cached

    categories = db.query(Category).filter(Category.is_active == True).all()  # noqa: E712
    result = [CategoryResponse.model_validate(c).model_dump() for c in categories]
    cache_set(key, result)
    return result


def get_category_by_id(category_id: int, db: Session) -> CategoryResponse:
    """Fetch a single category. Result is cached per ID."""
    key = f"categories:{category_id}"
    cached = cache_get(key)
    if cached is not None:
        return cached

    category = db.query(Category).filter(
        Category.id == category_id, Category.is_active == True  # noqa: E712
    ).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with id={category_id} not found.",
        )
    result = CategoryResponse.model_validate(category).model_dump()
    cache_set(key, result)
    return result


def create_category(payload: CategoryCreate, db: Session) -> CategoryResponse:
    """Create a new category and invalidate the categories list cache."""
    if db.query(Category).filter(Category.name == payload.name).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Category '{payload.name}' already exists.",
        )
    category = Category(**payload.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)

    cache_delete("categories:all")
    logger.info("Category created: id={} name={}", category.id, category.name)
    return CategoryResponse.model_validate(category)


def update_category(
    category_id: int, payload: CategoryUpdate, db: Session
) -> CategoryResponse:
    """Update a category and invalidate related cache keys."""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found.")

    updates = payload.model_dump(exclude_unset=True)
    if updates.get("name") and updates["name"] != category.name:
        if db.query(Category).filter(Category.name == updates["name"]).first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Category '{updates['name']}' already exists.",
            )
    for field, value in updates.items():
        setattr(category, field, value)

    db.commit()
    db.refresh(category)

    cache_delete(f"categories:{category_id}")
    cache_delete("categories:all")
    logger.info("Category updated: id={}", category_id)
    return CategoryResponse.model_validate(category)


def delete_category(category_id: int, db: Session) -> dict:
    """Soft-delete a category (set is_active=False)."""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found.")

    category.is_active = False
    db.commit()

    cache_delete(f"categories:{category_id}")
    cache_delete("categories:all")
    # Products in this category now render without it / filtered out
    cache_delete_pattern("products:list:*")
    logger.info("Category deleted (soft): id={}", category_id)
    return {"detail": f"Category id={category_id} deleted successfully."}


# ══════════════════════════════════════════════════════════════════════════════
# PRODUCT SERVICE
# ══════════════════════════════════════════════════════════════════════════════

def get_all_products(
    db: Session,
    page: int = 1,
    page_size: int = 10,
    search: str | None = None,
    category_id: int | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
) -> ProductListResponse:
    """
    Return paginated, filtered products.
    Cache key encodes all filter params so different queries are cached separately.
    """
    key = f"products:list:p{page}:ps{page_size}:s{search}:cat{category_id}:min{min_price}:max{max_price}"
    cached = cache_get(key)
    if cached is not None:
        return cached

    query = (
        db.query(Product)
        .options(joinedload(Product.category))
        .filter(Product.is_active == True)  # noqa: E712
    )

    # ── Filters ──────────────────────────────────────────────────────────────
    if search:
        query = query.filter(
            or_(
                Product.name.ilike(f"%{search}%"),
                Product.description.ilike(f"%{search}%"),
            )
        )
    if category_id:
        query = query.filter(Product.category_id == category_id)
    if min_price is not None:
        query = query.filter(Product.price >= min_price)
    if max_price is not None:
        query = query.filter(Product.price <= max_price)

    # ── Pagination ────────────────────────────────────────────────────────────
    total = query.count()
    total_pages = math.ceil(total / page_size) if total else 1
    products = query.offset((page - 1) * page_size).limit(page_size).all()

    result = ProductListResponse(
        items=[ProductResponse.model_validate(p) for p in products],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    ).model_dump()

    cache_set(key, result)
    return result


def get_product_by_id(product_id: int, db: Session) -> ProductResponse:
    """Fetch a single product. Result cached per ID."""
    key = f"products:{product_id}"
    cached = cache_get(key)
    if cached is not None:
        return cached

    product = (
        db.query(Product)
        .options(joinedload(Product.category))
        .filter(Product.id == product_id, Product.is_active == True)  # noqa: E712
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail=f"Product id={product_id} not found.")

    result = ProductResponse.model_validate(product).model_dump()
    cache_set(key, result)
    return result


def create_product(payload: ProductCreate, db: Session) -> ProductResponse:
    """Create a product, validate category exists, invalidate list cache."""
    if payload.category_id:
        cat = db.query(Category).filter(
            Category.id == payload.category_id, Category.is_active == True  # noqa: E712
        ).first()
        if not cat:
            raise HTTPException(status_code=404, detail="Category not found.")

    product = Product(**payload.model_dump())
    db.add(product)
    db.commit()
    # Reload with the category relationship so the response embeds it
    product = (
        db.query(Product)
        .options(joinedload(Product.category))
        .filter(Product.id == product.id)
        .first()
    )

    # Invalidate all product list caches
    cache_delete_pattern("products:list:*")
    logger.info("Product created: id={} name={}", product.id, product.name)
    return ProductResponse.model_validate(product)


def update_product(
    product_id: int, payload: ProductUpdate, db: Session
) -> ProductResponse:
    """Update a product and invalidate its cache entry + all list caches."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    if payload.category_id is not None:
        cat = db.query(Category).filter(
            Category.id == payload.category_id, Category.is_active == True  # noqa: E712
        ).first()
        if not cat:
            raise HTTPException(status_code=404, detail="Category not found.")

    # exclude_unset (not exclude_none) so category_id can be cleared to null
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, field, value)

    db.commit()
    product = (
        db.query(Product)
        .options(joinedload(Product.category))
        .filter(Product.id == product.id)
        .first()
    )

    cache_delete(f"products:{product_id}")
    cache_delete_pattern("products:list:*")
    logger.info("Product updated: id={}", product_id)
    return ProductResponse.model_validate(product)


def delete_product(product_id: int, db: Session) -> dict:
    """Soft-delete a product (set is_active=False)."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    product.is_active = False
    db.commit()

    cache_delete(f"products:{product_id}")
    cache_delete_pattern("products:list:*")
    logger.info("Product deleted (soft): id={}", product_id)
    return {"detail": f"Product id={product_id} deleted successfully."}