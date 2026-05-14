# 🛒 E-Commerce API — DSC 306 Group Project

Backend system built with **FastAPI**, **PostgreSQL**, **Redis**, and **JWT authentication**.

---

## 👥 Team Member Responsibilities

| Member | Branch | Responsibility |
|--------|--------|----------------|
| Member 1 | `feature/auth-jwt` | Auth, Users, Security, Config, Database |
| Member 2 | `feature/products-categories` | Products, Categories, Redis Caching |
| Member 3 | `feature/orders-cart` | Orders, Cart, Inventory Management |
| Member 4 | `feature/testing-dashboard` | pytest Suite, Logging, Monitoring Dashboard |

---

## 🚀 How to Run

### Option A — Docker (Recommended)

```bash
cd ecommerce
docker-compose up --build
```

- API docs: http://localhost:8000/docs
- Dashboard: http://localhost:8000/api/v1/dashboard/

To stop: `docker-compose down`
To reset: `docker-compose down -v`

---

### Option B — Local Setup

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

---

## 🧪 Running Tests

```bash
pytest app/tests/ -v
```

---

## 🔐 Default Admin Credentials

```
Email:    admin@ecommerce.com
Password: Admin@123456
```

---

## 📡 API Endpoints

### Authentication
| Method | Endpoint | Access |
|--------|----------|--------|
| POST | `/api/v1/auth/register` | Public |
| POST | `/api/v1/auth/login` | Public |
| GET  | `/api/v1/auth/me` | Authenticated |

### Categories
| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/api/v1/categories` | Public |
| POST | `/api/v1/categories` | Admin |
| PUT | `/api/v1/categories/{id}` | Admin |
| DELETE | `/api/v1/categories/{id}` | Admin |

### Products
| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/api/v1/products` | Public |
| POST | `/api/v1/products` | Admin |
| PUT | `/api/v1/products/{id}` | Admin |
| DELETE | `/api/v1/products/{id}` | Admin |

### Orders
| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/api/v1/orders` | Authenticated |
| POST | `/api/v1/orders` | Authenticated |
| PUT | `/api/v1/orders/{id}/status` | Admin |
| DELETE | `/api/v1/orders/{id}` | Authenticated |

### Dashboard
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/dashboard/` | HTML Dashboard |
| GET | `/api/v1/dashboard/health` | Health check |
| GET | `/api/v1/dashboard/metrics` | Metrics |
| GET | `/api/v1/dashboard/logs` | Logs |
