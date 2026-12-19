import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from unittest.mock import patch
from contextlib import asynccontextmanager

from app.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="session", autouse=True)
def seeded_db():
    """Create tables and seed admin once for the whole session."""
    Base.metadata.create_all(bind=test_engine)
    connection = test_engine.connect()
    session = TestSessionLocal(bind=connection)
    from app.services.auth import seed_admin_user
    seed_admin_user(session)
    session.commit()
    yield
    session.close()
    connection.close()
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture()
def db(seeded_db):
    connection = test_engine.connect()
    transaction = connection.begin()
    session = TestSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture()
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    @asynccontextmanager
    async def test_lifespan(app):
        yield

    app.dependency_overrides[get_db] = override_get_db

    # Patch cache functions where they are USED (imported names), not only
    # where they are defined, otherwise tests hit a real Redis connection.
    with patch("app.main.lifespan", test_lifespan), \
         patch("app.services.product.cache_get", return_value=None), \
         patch("app.services.product.cache_set", return_value=True), \
         patch("app.services.product.cache_delete", return_value=True), \
         patch("app.services.product.cache_delete_pattern", return_value=0), \
         patch("app.services.order.cache_delete_pattern", return_value=0):
        with TestClient(app, raise_server_exceptions=True) as c:
            yield c

    app.dependency_overrides.clear()


def _register_and_login(client, email, username, password="Test@1234"):
    client.post("/api/v1/auth/register", json={
        "username": username,
        "email": email,
        "password": password,
        "full_name": "Test User",
    })
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    return resp.json()["access_token"]


@pytest.fixture()
def customer_token(client):
    return _register_and_login(client, "customer@test.com", "testcustomer")


@pytest.fixture()
def customer_headers(customer_token):
    return {"Authorization": f"Bearer {customer_token}"}


@pytest.fixture()
def admin_headers(client):
    from app.config import settings
    resp = client.post("/api/v1/auth/login", json={
        "email": settings.first_admin_email,
        "password": settings.first_admin_password,
    })
    token = resp.json().get("access_token", "")
    return {"Authorization": f"Bearer {token}"}
