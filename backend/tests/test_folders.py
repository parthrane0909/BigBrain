"""Favorites + folders + library query (sort/pagination/search/filters) + stats."""
from __future__ import annotations


def _nb(client, name="N", desc=None):
    return client.post("/api/notebooks", json={"name": name, "description": desc}).json()


def test_favorite_persist_and_count(client):
    nb = _nb(client, "Fav")
    r = client.post(f"/api/notebooks/{nb['id']}/favorite").json()
    assert r["is_favorite"] is True
    assert client.get(f"/api/notebooks/{nb['id']}").json()["is_favorite"] is True
    stats = client.get("/api/notebooks/stats").json()
    assert stats["total_favorites"] == 1
    # unfavorite
    assert client.post(f"/api/notebooks/{nb['id']}/favorite").json()["is_favorite"] is False
    assert client.get("/api/notebooks/stats").json()["total_favorites"] == 0


def test_favorite_filter(client):
    a = _nb(client, "A"); b = _nb(client, "B")
    client.post(f"/api/notebooks/{a['id']}/favorite")
    res = client.get("/api/notebooks/query", params={"favorites_only": True}).json()
    ids = [i["id"] for i in res["items"]]
    assert a["id"] in ids and b["id"] not in ids


def test_folder_crud(client):
    f = client.post("/api/folders", json={"name": "Research"}).json()
    assert f["name"] == "Research" and f["notebook_count"] == 0
    assert any(x["id"] == f["id"] for x in client.get("/api/folders").json())
    assert client.patch(f"/api/folders/{f['id']}", json={"name": "Study"}).json()["name"] == "Study"
    assert client.get("/api/notebooks/stats").json()["total_folders"] == 1
    assert client.delete(f"/api/folders/{f['id']}").status_code == 204


def test_move_notebook_into_folder_and_out(client):
    nb = _nb(client, "Move")
    f = client.post("/api/folders", json={"name": "F"}).json()
    r = client.patch(f"/api/notebooks/{nb['id']}", json={"folder_id": f["id"]}).json()
    assert r["folder_id"] == f["id"]
    assert client.get("/api/folders").json()[0]["notebook_count"] == 1
    # move out (unfiled)
    r = client.patch(f"/api/notebooks/{nb['id']}", json={"folder_id": None}).json()
    assert r["folder_id"] is None
    # filter by folder + unfiled
    in_folder = client.get("/api/notebooks/query", params={"folder_id": f["id"]}).json()
    assert in_folder["total"] == 0
    unfiled = client.get("/api/notebooks/query", params={"unfiled": True}).json()
    assert any(i["id"] == nb["id"] for i in unfiled["items"])


def test_folder_delete_does_not_delete_notebooks(client):
    nb = _nb(client, "Keep")
    f = client.post("/api/folders", json={"name": "F"}).json()
    client.patch(f"/api/notebooks/{nb['id']}", json={"folder_id": f["id"]})
    client.delete(f"/api/folders/{f['id']}")
    got = client.get(f"/api/notebooks/{nb['id']}")
    assert got.status_code == 200
    assert got.json()["folder_id"] is None  # moved to Unfiled, not deleted


def test_invalid_folder_rejected(client):
    nb = _nb(client)
    r = client.patch(f"/api/notebooks/{nb['id']}", json={"folder_id": "00000000-0000-0000-0000-000000000000"})
    assert r.status_code == 404


def test_stats(client, pdf_bytes):
    nb = _nb(client, "S")
    client.post(f"/api/notebooks/{nb['id']}/sources/upload", files=[("files", ("a.pdf", pdf_bytes, "application/pdf"))])
    client.post("/api/folders", json={"name": "F"})
    s = client.get("/api/notebooks/stats").json()
    assert s["total_notebooks"] == 1 and s["total_documents"] == 1 and s["total_folders"] == 1


def test_sorting_deterministic(client):
    for n in ["banana", "Apple", "cherry", "date"]:
        _nb(client, n)
    asc = client.get("/api/notebooks/query", params={"sort_by": "name", "sort_order": "asc", "page_size": 50}).json()["items"]
    names = [i["name"] for i in asc]
    assert names == sorted(names, key=str.lower)
    desc = client.get("/api/notebooks/query", params={"sort_by": "name", "sort_order": "desc", "page_size": 50}).json()["items"]
    assert [i["name"] for i in desc] == list(reversed(names))


def test_sort_by_document_count(client, pdf_bytes):
    a = _nb(client, "A"); _nb(client, "B")
    client.post(f"/api/notebooks/{a['id']}/sources/upload", files=[("files", ("a.pdf", pdf_bytes, "application/pdf"))])
    items = client.get("/api/notebooks/query", params={"sort_by": "source_count", "sort_order": "desc", "page_size": 50}).json()["items"]
    assert items[0]["name"] == "A"


def test_search_title_and_description(client):
    _nb(client, "Quantum", "physics notes"); _nb(client, "Cooking", "recipes")
    assert client.get("/api/notebooks/query", params={"search": "quantum"}).json()["total"] == 1
    assert client.get("/api/notebooks/query", params={"search": "recipes"}).json()["total"] == 1
    assert client.get("/api/notebooks/query", params={"search": "zzz"}).json()["total"] == 0


def test_pagination(client):
    for i in range(12):
        _nb(client, f"NB{i:02d}")
    p1 = client.get("/api/notebooks/query", params={"page": 1, "page_size": 10, "sort_by": "name", "sort_order": "asc"}).json()
    assert p1["total"] == 12 and p1["total_pages"] == 2 and len(p1["items"]) == 10
    p2 = client.get("/api/notebooks/query", params={"page": 2, "page_size": 10}).json()
    assert len(p2["items"]) == 2
    # empty page
    p3 = client.get("/api/notebooks/query", params={"page": 99, "page_size": 10}).json()
    assert p3["items"] == []


def test_invalid_sort_rejected(client):
    assert client.get("/api/notebooks/query", params={"sort_by": "DROP TABLE"}).status_code == 422

def test_cannot_create_unfiled_folder(client):
    r = client.post("/api/folders", json={"name": "Unfiled"})
    assert r.status_code == 422
    assert client.get("/api/notebooks/stats").json()["total_folders"] == 0

def test_duplicate_folder_rejected(client):
    assert client.post("/api/folders", json={"name": "Research"}).status_code == 201
    r = client.post("/api/folders", json={"name": "research"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "duplicate_folder"
