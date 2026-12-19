# 🛒 E-Commerce API — DSC 306 Group Project

A backend e-commerce system built with **FastAPI**, **PostgreSQL** (SQLite for
local development), **Redis** caching, and **JWT authentication**, with a
static storefront and a monitoring dashboard.

## 👥 Team Member Responsibilities

| Member | Branch | Responsibility |
|--------|--------|----------------|
| Member 1 | `feature/auth-jwt` | Auth, Users, Security, Config, Database |
| Member 2 | `feature/products-categories` | Products, Categories, Redis Caching |
| Member 3 | `feature/orders-cart` | Orders, Cart, Inventory Management |
| Member 4 | `feature/testing-dashboard` | pytest Suite, Logging, Monitoring Dashboard |

## ✨ Features

- **Auth & users** — register/login with bcrypt-hashed passwords, JWT access
  tokens (60 min), admin/customer roles, seeded first admin.
- **Categories & products** — full CRUD (admin writes, public reads),
  soft deletes, search, category + price filters, pagination, Redis
  cache-aside with invalidation on writes.
- **Cart** — per-user Redis cart with 24 h TTL and stock validation
  (in-memory fallback when Redis is not running locally).
- **Orders** — atomic stock deduction with row locking, duplicate-line
  aggregation, price snapshots, status lifecycle
  `pending → confirmed → shipped → delivered` (+ `cancelled` with stock
  restoration), ownership rules for customers.
- **Dashboard** — admin health/metrics/logs JSON endpoints plus an HTML
  monitoring page.
- **Storefront** — static HTML/JS shop served at `/shop`, wired to the API
  (auth, product browsing/search/filter, cart, checkout, order history).

## 🏗️ Architecture

```
frontend/index.html        Static storefront (served at /shop)
app/
  main.py                  App entry point, middleware, error handlers
  config.py                pydantic-settings (env / .env)
  database.py              SQLAlchemy engine + session dependency
  core/                    security (JWT/bcrypt), dependencies, logging
  models/                  User, Category, Product, Order, OrderItem
  schemas/                 Pydantic request/response models
  services/                Business logic (auth, product, category, cart,
                           order, cache)
  routes/                  Thin HTTP layer per resource
  tests/                   pytest suite (SQLite in-memory, Redis mocked)
scripts/seed_demo.py       Idempotent demo categories + products
```

Tables are created on startup with SQLAlchemy `create_all` (no migration
tool in this course project). PostgreSQL is used in Docker; SQLite is the
zero-setup local default.

## 🚀 How to Run

### Option A — Docker (PostgreSQL + Redis + API)

```bash
docker compose up --build
```

- Storefront: http://localhost:8000/shop
- API docs: http://localhost:8000/docs
- Dashboard: http://localhost:8000/api/v1/dashboard/

Stop with `docker compose down`, reset data with `docker compose down -v`.
Secrets can be overridden: `SECRET_KEY=... POSTGRES_PASSWORD=... docker compose up`.

### Option B — Local (SQLite, no Docker)

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/macOS
pip install -r requirements.txt
cp .env.example .env         # optional; defaults already work
python scripts/seed_demo.py  # optional demo categories/products
uvicorn app.main:app --reload
```

Redis is optional locally: reads fall back to the database and the cart to
in-memory storage when it is unreachable.

## 🔐 Default Admin (development only)

Seeded on first startup from `FIRST_ADMIN_*` env vars:

```
Email:    admin@ecommerce.com
Password: Admin@123
```

Change `SECRET_KEY` and the admin password before any real deployment.

## ⚙️ Environment Variables

| Variable | Default (local dev) | Purpose |
|----------|---------------------|---------|
| `DATABASE_URL` | `sqlite:///./ecommerce.db` | SQLAlchemy database URL |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis cache/cart |
| `CACHE_EXPIRE_SECONDS` | `300` | Cache TTL |
| `SECRET_KEY` | dev-only placeholder | JWT signing key — **set in production** |
| `ALGORITHM` | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Access token lifetime |
| `FIRST_ADMIN_EMAIL` / `FIRST_ADMIN_PASSWORD` / `FIRST_ADMIN_USERNAME` | see above | Seeded admin account |
| `DEBUG` | `false` | SQL echo, log level, permissive CORS |

## 🧪 Running Tests

```bash
pytest app/tests/ -v
```

91 tests: auth, users, categories, products, cart, orders, dashboard.
Tests use in-memory SQLite and mocked Redis — no services required.

## 📡 API Endpoints

Base prefix: `/api/v1`. Authenticated requests send
`Authorization: Bearer <token>` from `POST /auth/login`.

### Authentication & Users
| Method | Endpoint | Access |
|--------|----------|--------|
| POST | `/auth/register` | Public |
| POST | `/auth/login` | Public |
| GET | `/auth/me` | Authenticated |
| GET | `/users`, `/users/{id}` | Admin |
| PUT | `/users/{id}` | Admin or self |
| DELETE | `/users/{id}` | Admin (deactivate) |

### Categories
| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/categories`, `/categories/{id}` | Public |
| POST | `/categories` | Admin |
| PUT | `/categories/{id}` | Admin |
| DELETE | `/categories/{id}` | Admin (soft-delete) |

### Products
| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/products` (search, category_id, min/max price, pagination) | Public |
| GET | `/products/{id}` | Public |
| POST | `/products` | Admin |
| PUT | `/products/{id}` | Admin |
| DELETE | `/products/{id}` | Admin (soft-delete) |

### Cart
| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/cart` | Authenticated |
| POST | `/cart` | Authenticated (add/update item) |
| DELETE | `/cart/{product_id}` | Authenticated |
| DELETE | `/cart` | Authenticated (clear) |

### Orders
| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/orders`, `/orders/{id}` | Authenticated (admin: all) |
| POST | `/orders` | Authenticated |
| PUT | `/orders/{id}/status` | Admin |
| DELETE | `/orders/{id}` | Authenticated (cancel, restores stock) |

### Dashboard
| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/dashboard/` | HTML dashboard |
| GET | `/dashboard/health` | Admin |
| GET | `/dashboard/metrics` | Admin |
| GET | `/dashboard/logs` | Admin |

## 📝 Notes & Limitations

- Course project scope: no payments, no email verification, no refresh
  tokens, no Alembic migrations (`create_all` on startup).
- The committed `ecommerce.db` from earlier development was removed from
  the repo and gitignored; databases are created locally/on startup.
