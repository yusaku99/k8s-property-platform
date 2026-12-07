from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_healthz():
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_create_listing_validation():
    r = client.post("/listings", json={"title": "", "city": "Bangkok", "price": -5})
    assert r.status_code == 422


def test_readyz_without_db_returns_503(monkeypatch):
    monkeypatch.setenv("DB_HOST", "127.0.0.1")
    monkeypatch.setenv("DB_PORT", "1")
    r = client.get("/readyz")
    assert r.status_code == 503
