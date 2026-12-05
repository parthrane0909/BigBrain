"""Health, error handling, provider-not-configured, source cleanup."""
from __future__ import annotations


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    d = r.json()
    assert d["database"]["connected"] is True
    assert d["database"]["pgvector"] is True
    assert d["embedding_dim"] == 384
    assert d["embedding_model"] == "sentence-transformers/all-MiniLM-L6-v2"
    assert d["llm"]["provider"] == "groq"


def test_error_shape(client):
    r = client.get("/api/notebooks/00000000-0000-0000-0000-000000000000")
    assert r.status_code == 404
    assert "error" in r.json() and "code" in r.json()["error"] and "message" in r.json()["error"]
    # no stack trace
    assert "Traceback" not in r.text


def test_web_search_not_configured(client):
    nb = client.post("/api/notebooks", json={"name": "W"}).json()
    r = client.post(f"/api/notebooks/{nb['id']}/sources/search", json={"query": "test"})
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "provider_not_configured"
    assert "not configured" in r.json()["error"]["message"].lower()


def test_invalid_url_source(client):
    nb = client.post("/api/notebooks", json={"name": "U"}).json()
    r = client.post(f"/api/notebooks/{nb['id']}/sources/url", json={"url": "ftp://x"})
    assert r.status_code == 422


def test_unknown_route_error_shape(client):
    r = client.get("/api/nope")
    assert r.status_code == 404
