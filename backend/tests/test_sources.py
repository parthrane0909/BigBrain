"""Source management + multi-PDF + validation + status + deletion cleanup."""
from __future__ import annotations

from sqlalchemy import func, select

from app.models.document_chunk import DocumentChunk
from app.models.source import Source


def _notebook(client):
    return client.post("/api/notebooks", json={"name": "S"}).json()


def test_multiple_pdf_upload(client, pdf_bytes, pdf_bytes_b):
    nb = _notebook(client)
    r = client.post(
        f"/api/notebooks/{nb['id']}/sources/upload",
        files=[
            ("files", ("a.pdf", pdf_bytes, "application/pdf")),
            ("files", ("b.pdf", pdf_bytes_b, "application/pdf")),
        ],
    )
    assert r.status_code == 201, r.text
    sources = r.json()
    assert len(sources) == 2
    assert all(s["status"] == "COMPLETED" for s in sources)
    assert all(s["chunk_count"] >= 1 for s in sources)
    listed = client.get(f"/api/notebooks/{nb['id']}/sources").json()
    assert len(listed) == 2


def test_invalid_file_rejection(client):
    nb = _notebook(client)
    # not a pdf magic
    r = client.post(
        f"/api/notebooks/{nb['id']}/sources/upload",
        files=[("files", ("evil.pdf", b"this is not a pdf at all", "application/pdf"))],
    )
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "invalid_pdf"
    # no source recorded
    assert client.get(f"/api/notebooks/{nb['id']}/sources").json() == []


def test_wrong_extension_rejected(client, pdf_bytes):
    nb = _notebook(client)
    r = client.post(
        f"/api/notebooks/{nb['id']}/sources/upload",
        files=[("files", ("doc.txt", pdf_bytes, "application/pdf"))],
    )
    assert r.status_code == 422


def test_empty_file_rejected(client):
    nb = _notebook(client)
    r = client.post(
        f"/api/notebooks/{nb['id']}/sources/upload",
        files=[("files", ("empty.pdf", b"", "application/pdf"))],
    )
    assert r.status_code == 422


def test_path_traversal_filename_rejected(client, pdf_bytes):
    nb = _notebook(client)
    r = client.post(
        f"/api/notebooks/{nb['id']}/sources/upload",
        files=[("files", ("../escape.pdf", pdf_bytes, "application/pdf"))],
    )
    assert r.status_code == 422


def test_processing_status_completed(client, pdf_bytes):
    nb = _notebook(client)
    s = client.post(f"/api/notebooks/{nb['id']}/sources/upload", files=[("files", ("a.pdf", pdf_bytes, "application/pdf"))]).json()[0]
    assert s["status"] == "COMPLETED"
    assert s["page_count"] == 2


def test_paste_text_source(client):
    nb = _notebook(client)
    r = client.post(f"/api/notebooks/{nb['id']}/sources/text", json={"title": "My note text", "content": "The sky is blue. Water is wet.", "source_type": "TEXT"})
    assert r.status_code == 201
    s = r.json()
    assert s["status"] == "COMPLETED" and s["chunk_count"] >= 1
    assert s["source_type"] == "TEXT"


def test_create_note_source(client):
    nb = _notebook(client)
    r = client.post(f"/api/notebooks/{nb['id']}/sources/text", json={"title": "n", "content": "note body here", "source_type": "NOTE"})
    assert r.status_code == 201 and r.json()["source_type"] == "NOTE"


def test_source_deletion_cleanup(client, pdf_bytes, db):
    nb = _notebook(client)
    s = client.post(f"/api/notebooks/{nb['id']}/sources/upload", files=[("files", ("a.pdf", pdf_bytes, "application/pdf"))]).json()[0]
    sid = s["id"]
    # chunks exist
    cnt = db.execute(select(func.count(DocumentChunk.id)).where(DocumentChunk.source_id == sid)).scalar_one()
    assert cnt >= 1
    r = client.delete(f"/api/sources/{sid}")
    assert r.status_code == 204
    # no orphaned chunks
    cnt = db.execute(select(func.count(DocumentChunk.id)).where(DocumentChunk.source_id == sid)).scalar_one()
    assert cnt == 0
    assert db.execute(select(func.count(Source.id)).where(Source.id == sid)).scalar_one() == 0


def test_notebook_deletion_removes_sources(client, pdf_bytes, db):
    nb = _notebook(client)
    client.post(f"/api/notebooks/{nb['id']}/sources/upload", files=[("files", ("a.pdf", pdf_bytes, "application/pdf"))])
    client.delete(f"/api/notebooks/{nb['id']}")
    assert db.execute(select(func.count(Source.id))).scalar_one() == 0
    assert db.execute(select(func.count(DocumentChunk.id))).scalar_one() == 0
