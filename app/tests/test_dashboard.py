"""
app/tests/test_dashboard.py
─────────────────────────────────────────────────────────────────────────────
Tests for the monitoring dashboard endpoints.
─────────────────────────────────────────────────────────────────────────────
"""

import pytest
from unittest.mock import patch

DASHBOARD_URL = "/api/v1/dashboard"


class TestDashboard:
    def test_health_requires_admin(self, client, customer_headers):
        resp = client.get(f"{DASHBOARD_URL}/health", headers=customer_headers)
        assert resp.status_code == 403

    def test_health_unauthenticated_returns_401(self, client):
        resp = client.get(f"{DASHBOARD_URL}/health")
        assert resp.status_code == 401

    def test_health_check_admin(self, client, admin_headers):
        with patch("app.services.cache.check_redis_health", return_value={"status": "healthy"}):
            resp = client.get(f"{DASHBOARD_URL}/health", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "overall" in data
        assert "services" in data
        assert "api" in data["services"]
        assert "database" in data["services"]
        assert "redis" in data["services"]

    def test_metrics_requires_admin(self, client, customer_headers):
        resp = client.get(f"{DASHBOARD_URL}/metrics", headers=customer_headers)
        assert resp.status_code == 403

    def test_metrics_returns_summary(self, client, admin_headers):
        resp = client.get(f"{DASHBOARD_URL}/metrics", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "summary" in data
        assert "total_requests" in data["summary"]
        assert "error_rate_percent" in data["summary"]

    def test_logs_requires_admin(self, client, customer_headers):
        resp = client.get(f"{DASHBOARD_URL}/logs", headers=customer_headers)
        assert resp.status_code == 403

    def test_logs_returns_list(self, client, admin_headers):
        resp = client.get(f"{DASHBOARD_URL}/logs", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "logs" in data
        assert "total" in data

    def test_logs_level_filter(self, client, admin_headers):
        resp = client.get(f"{DASHBOARD_URL}/logs?level=ERROR", headers=admin_headers)
        assert resp.status_code == 200
        for log in resp.json()["logs"]:
            assert log["level"] == "ERROR"

    def test_dashboard_ui_accessible(self, client):
        resp = client.get(f"{DASHBOARD_URL}/")
        assert resp.status_code == 200
        assert "text/html" in resp.headers["content-type"]
