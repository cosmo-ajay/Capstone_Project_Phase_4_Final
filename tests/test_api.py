import os

os.environ["NETPULSE_DATABASE_URL"] = "sqlite:///:memory:"
os.environ.setdefault("NETPULSE_JWT_SECRET", "test-secret-that-is-at-least-32-characters-long")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app import database  # noqa: E402
from app.database import UserRow  # noqa: E402
from app.main import app  # noqa: E402
from app.security import hash_password  # noqa: E402
from scripts.seed_devices import seed  # noqa: E402

engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
database.engine = engine
database.SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture()
def client():
    database.Base.metadata.drop_all(engine)
    database.init_db()
    seed()
    with database.session_scope() as s:
        s.add(UserRow(username="admin", role="admin", password_hash=hash_password("admin-pass-123")))
        s.add(UserRow(username="viewer", role="viewer", password_hash=hash_password("viewer-pass-123")))
    with TestClient(app) as c:
        yield c


def token(client, username, password):
    r = client.post("/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def test_seed_is_idempotent(client):
    assert seed() == (0, 15)


def test_devices_require_auth(client):
    assert client.get("/devices").status_code == 401


def test_devices_filter_and_paginate(client):
    h = {"Authorization": f"Bearer {token(client, 'viewer', 'viewer-pass-123')}"}
    assert len(client.get("/devices", headers=h).json()) == 15
    assert len(client.get("/devices?status=offline", headers=h).json()) == 4
    assert len(client.get("/devices?device_type=switch", headers=h).json()) == 5
    page = client.get("/devices?limit=2&offset=0", headers=h).json()
    assert [d["device_id"] for d in page] == ["RTR-001", "RTR-002"]
    assert client.get("/devices?limit=0", headers=h).status_code == 422
    assert client.get("/devices?offset=-1", headers=h).status_code == 422


def test_viewer_cannot_create_admin_can(client):
    body = {"device_id": "RTR-900", "device_name": "New", "device_type": "router", "ip_address": "10.0.0.9"}
    viewer = {"Authorization": f"Bearer {token(client, 'viewer', 'viewer-pass-123')}"}
    admin = {"Authorization": f"Bearer {token(client, 'admin', 'admin-pass-123')}"}
    assert client.post("/devices", json=body, headers=viewer).status_code == 403
    assert client.post("/devices", json=body, headers=admin).status_code == 201
    assert client.post("/devices", json=body, headers=admin).status_code == 409


def test_login_rejects_bad_password_and_bad_token(client):
    assert client.post("/auth/login", json={"username": "admin", "password": "wrong"}).status_code == 401
    r = client.get("/auth/me", headers={"Authorization": "Bearer not-a-token"})
    assert r.status_code == 401
    assert r.headers["WWW-Authenticate"] == "Bearer"


def test_analytics_counts(client):
    h = {"Authorization": f"Bearer {token(client, 'viewer', 'viewer-pass-123')}"}
    data = client.get("/analytics/devices", headers=h).json()
    assert {"device_type": "router", "count": 5} in data["by_type"]
    assert {"status": "offline", "count": 4} in data["by_status"]
    assert len(data["devices_with_alerts"]) == 4


def test_request_id_is_echoed(client):
    r = client.get("/auth/me", headers={"X-Request-ID": "abc-123"})
    assert r.headers["X-Request-ID"] == "abc-123"
