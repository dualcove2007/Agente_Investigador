from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["app"] == "INVESTIGADOR IA"


def test_health_shape():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"status", "app", "database", "redis"}
