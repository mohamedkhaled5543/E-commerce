"""
scripts/seed_demo.py
─────────────────────────────────────────────────────────────────────────────
Seed demo categories + products so the storefront has something to show.

Idempotent: categories/products that already exist (by name) are skipped.
Uses the same DATABASE_URL as the app (SQLite locally, PostgreSQL in Docker).

Usage:
    python scripts/seed_demo.py
─────────────────────────────────────────────────────────────────────────────
"""

import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models.product import Category, Product  # noqa: E402
from app.services.auth import seed_admin_user  # noqa: E402

DEMO = {
    "Electronics": [
        ("Wireless Headphones", "Bluetooth over-ear headphones with noise cancellation.", "79.99", 50),
        ("Mechanical Keyboard", "Hot-swappable switches, RGB backlight.", "119.50", 30),
        ("USB-C Hub", "7-in-1 hub with HDMI and SD card reader.", "39.99", 80),
    ],
    "Books": [
        ("Clean Code", "A handbook of agile software craftsmanship.", "34.99", 40),
        ("Designing Data-Intensive Applications", "The big ideas behind reliable, scalable systems.", "44.99", 25),
    ],
    "Home": [
        ("Ceramic Mug Set", "Set of 4 hand-glazed ceramic mugs.", "24.99", 60),
        ("Desk Lamp", "Adjustable LED desk lamp with warm/cool modes.", "29.99", 45),
    ],
}


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_admin_user(db)
        created = 0
        for category_name, products in DEMO.items():
            category = db.query(Category).filter(Category.name == category_name).first()
            if category is None:
                category = Category(name=category_name, description=f"{category_name} products")
                db.add(category)
                db.flush()
            for name, description, price, stock in products:
                if db.query(Product).filter(Product.name == name).first():
                    continue
                db.add(Product(
                    name=name,
                    description=description,
                    price=Decimal(price),
                    stock_quantity=stock,
                    category_id=category.id,
                ))
                created += 1
        db.commit()
        print(f"Seed complete: {created} new product(s) added.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
