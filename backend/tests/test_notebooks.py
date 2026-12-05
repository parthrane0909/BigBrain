"""Notebook CRUD + persistence + isolation."""
from __future__ import annotations


def test_create_notebook(client):
    r = client.post("/api/notebooks", json={"name": "Machine Learning", "description": "ML notes"})
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "Machine Learning"
    assert data["description"] == "ML notes"
    assert data["source_count"] == 0
    assert data["id"]
    assert data["created_at"] and data["updated_at"]


def test_create_requires_name(client):
    r = client.post("/api/notebooks", json={"name": ""})
    assert r.status_code == 422


def test_list_notebooks(client):
    client.post("/api/notebooks", json={"name": "A"})
    client.post("/api/notebooks", json={"name": "B"})
    r = client.get("/api/notebooks")
    assert r.status_code == 200
    names = [n["name"] for n in r.json()]
    assert names == ["B", "A"] or set(names) == {"A", "B"}


def test_get_notebook(client):
    nb = client.post("/api/notebooks", json={"name": "X"}).json()
    r = client.get(f"/api/notebooks/{nb['id']}")
    assert r.status_code == 200 and r.json()["name"] == "X"


def test_get_missing_notebook_404(client):
    r = client.get("/api/notebooks/00000000-0000-0000-0000-000000000000")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "notebook_not_found"


def test_invalid_uuid_422(client):
    r = client.get("/api/notebooks/not-a-uuid")
    assert r.status_code == 422


def test_update_notebook(client):
    nb = client.post("/api/notebooks", json={"name": "Old"}).json()
    r = client.patch(f"/api/notebooks/{nb['id']}", json={"name": "New", "description": "d"})
    assert r.status_code == 200
    assert r.json()["name"] == "New" and r.json()["description"] == "d"
    # persisted
    assert client.get(f"/api/notebooks/{nb['id']}").json()["name"] == "New"


def test_delete_notebook(client):
    nb = client.post("/api/notebooks", json={"name": "Del"}).json()
    r = client.delete(f"/api/notebooks/{nb['id']}")
    assert r.status_code == 204
    assert client.get(f"/api/notebooks/{nb['id']}").status_code == 404


def test_persistence_across_requests(client):
    nb = client.post("/api/notebooks", json={"name": "Persist"}).json()
    # "refresh" == new request
    assert client.get(f"/api/notebooks/{nb['id']}").json()["name"] == "Persist"
