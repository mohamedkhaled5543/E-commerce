"""
app/routes/categories.py
─────────────────────────────────────────────────────────────────────────────
Category endpoints:
  GET    /api/v1/categories          → list all            [public]
  GET    /api/v1/categories/{id}     → single category     [public]
  POST   /api/v1/categories          → create              [admin]
  PUT    /api/v1/categories/{id}     → update              [admin]
  DELETE /api/v1/categories/{id}     → soft-delete         [admin]

The router is defined in app/routes/products.py next to the product router
(Member 2 owned both) and re-exported here.
─────────────────────────────────────────────────────────────────────────────
"""

from app.routes.products import categories_router as router

__all__ = ["router"]
