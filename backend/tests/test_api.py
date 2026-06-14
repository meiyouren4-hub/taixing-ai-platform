"""Tests for API endpoints."""
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    with patch("app.main.init_db"), patch("app.main.init_neo4j"), patch("app.main.ensure_state"), \
         patch("app.main.neo4j_driver"), patch("app.main.engine"):
        from app.main import app
        return TestClient(app)


@pytest.fixture
def admin_token(client):
    resp = client.post("/auth/login", json={"username": "admin", "password": "admin123"})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


@pytest.fixture
def auth_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


class TestHealth:
    def test_health(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_metrics(self, client):
        resp = client.get("/metrics")
        assert resp.status_code == 200
        d = resp.json()
        assert "application" in d

    def test_auth_login(self, client):
        resp = client.post("/auth/login", json={"username": "admin", "password": "admin123"})
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    def test_auth_login_wrong_password(self, client):
        resp = client.post("/auth/login", json={"username": "admin", "password": "wrong"})
        assert resp.status_code == 401

    def test_auth_me(self, client, admin_token):
        resp = client.get("/auth/me", headers={"Authorization": f"Bearer {admin_token}"})
        assert resp.status_code == 200
        assert "role" in resp.json()


class TestPublicEndpoints:
    def test_list_starter_worlds(self, client):
        resp = client.get("/onboarding/starter-worlds")
        assert resp.status_code == 200

    def test_get_plans(self, client):
        resp = client.get("/plans")
        assert resp.status_code == 200

    def test_analytics_overview(self, client):
        resp = client.get("/analytics/overview")
        assert resp.status_code == 200

