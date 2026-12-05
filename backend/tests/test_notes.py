"""Notes CRUD + autosave backend + search + separate from sources."""
from __future__ import annotations

from sqlalchemy import func, select

from app.models.document_chunk import DocumentChunk
from app.models.source import Source


def _notebook(client):
    return client.post("/api/notebooks", json={"name": "N"}).json()


def test_create_note(client):
    nb = _notebook(client)
    r = client.post(f"/api/notebooks/{nb['id']}/notes", json={"title": "Idea", "content": "body"})
    assert r.status_code == 201
    n = r.json(); assert n["title"] == "Idea" and n["content"] == "body"


def test_list_notes(client):
    nb = _notebook(client)
    client.post(f"/api/notebooks/{nb['id']}/notes", json={"title": "A", "content": "x"})
    client.post(f"/api/notebooks/{nb['id']}/notes", json={"title": "B", "content": "y"})
    assert len(client.get(f"/api/notebooks/{nb['id']}/notes").json()) == 2


def test_update_note_rename_edit(client):
    nb = _notebook(client)
    n = client.post(f"/api/notebooks/{nb['id']}/notes", json={"title": "A", "content": "x"}).json()
    r = client.patch(f"/api/notes/{n['id']}", json={"title": "Renamed", "content": "new body"})
    assert r.json()["title"] == "Renamed" and r.json()["content"] == "new body"


def test_delete_note(client):
    nb = _notebook(client)
    n = client.post(f"/api/notebooks/{nb['id']}/notes", json={"title": "A", "content": "x"}).json()
    assert client.delete(f"/api/notes/{n['id']}").status_code == 204
    assert client.get(f"/api/notebooks/{nb['id']}/notes").json() == []


def test_search_notes(client):
    nb = _notebook(client)
    client.post(f"/api/notebooks/{nb['id']}/notes", json={"title": "Apples", "content": "fruit"})
    client.post(f"/api/notebooks/{nb['id']}/notes", json={"title": "Cars", "content": "vehicle"})
    res = client.get(f"/api/notebooks/{nb['id']}/notes", params={"q": "apple"}).json()
    assert len(res) == 1 and res[0]["title"] == "Apples"


def test_notes_not_indexed(client, db):
    nb = _notebook(client)
    client.post(f"/api/notebooks/{nb['id']}/notes", json={"title": "Secret", "content": "unique secret phrase zzz"})
    # no source created, no chunks
    assert db.execute(select(func.count(Source.id))).scalar_one() == 0
    assert db.execute(select(func.count(DocumentChunk.id))).scalar_one() == 0
