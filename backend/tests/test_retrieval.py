"""Retrieval: cosine, top-5, notebook isolation, selected-source, only COMPLETED."""
from __future__ import annotations

from sqlalchemy import select

from app.models.source import Source
from app.services.retrieval.retrieval_service import retrieve


def _mk_notebook(client, name="N"):
    return client.post("/api/notebooks", json={"name": name}).json()


def _upload(client, nid, data, fname="a.pdf"):
    return client.post(f"/api/notebooks/{nid}/sources/upload", files=[("files", (fname, data, "application/pdf"))]).json()[0]


def test_notebook_isolation(client, pdf_bytes, pdf_bytes_b, db):
    nb1 = _mk_notebook(client, "One")
    nb2 = _mk_notebook(client, "Two")
    _upload(client, nb1["id"], pdf_bytes, "ml.pdf")
    _upload(client, nb2["id"], pdf_bytes_b, "history.pdf")

    # query nb1 about nb2's content should not return nb2 chunks
    res = retrieve(db, notebook_id=nb1["id"], query="French Revolution Bastille 1789")
    assert all(str(c.source_id) in {str(s.id) for s in db.execute(select(Source).where(Source.notebook_id == nb1["id"])).scalars()} for c in res.chunks)
    # nb1 source filenames only
    names = {c.filename for c in res.chunks}
    assert names <= {"ml.pdf"}


def test_collection_wide_retrieval_both_docs(client, pdf_bytes, pdf_bytes_b, db):
    nb = _mk_notebook(client)
    _upload(client, nb["id"], pdf_bytes, "cell.pdf")
    _upload(client, nb["id"], pdf_bytes_b, "history.pdf")
    # broad query across collection
    res = retrieve(db, notebook_id=nb["id"], query="science and history facts", top_k=5)
    assert len(res.chunks) >= 2


def test_selected_source_filtering(client, pdf_bytes, pdf_bytes_b, db):
    nb = _mk_notebook(client)
    s1 = _upload(client, nb["id"], pdf_bytes, "cell.pdf")
    _upload(client, nb["id"], pdf_bytes_b, "history.pdf")
    res = retrieve(db, notebook_id=nb["id"], query="anything", mode="SELECTED", selected_source_ids=[s1["id"]], top_k=5)
    assert res.chunks
    assert all(str(c.source_id) == s1["id"] for c in res.chunks)


def test_selected_mode_empty_returns_nothing(client, pdf_bytes, db):
    nb = _mk_notebook(client)
    _upload(client, nb["id"], pdf_bytes)
    res = retrieve(db, notebook_id=nb["id"], query="x", mode="SELECTED", selected_source_ids=[])
    assert res.chunks == []


def test_top_k_default_and_limit(client, pdf_bytes, db):
    nb = _mk_notebook(client)
    _upload(client, nb["id"], pdf_bytes)
    res = retrieve(db, notebook_id=nb["id"], query="the", top_k=1)
    assert len(res.chunks) <= 1
    # default top_k = 5
    res5 = retrieve(db, notebook_id=nb["id"], query="the")
    assert len(res5.chunks) <= 5


def test_only_completed_sources_retrieved(client, pdf_bytes, db):
    nb = _mk_notebook(client)
    s = _upload(client, nb["id"], pdf_bytes)
    # mark source FAILED
    src = db.execute(select(Source).where(Source.id == s["id"])).scalar_one()
    src.status = "FAILED"; db.commit()
    res = retrieve(db, notebook_id=nb["id"], query="mitochondria")
    assert res.chunks == []


def test_cosine_distance_ordering(client, pdf_bytes, db):
    nb = _mk_notebook(client)
    _upload(client, nb["id"], pdf_bytes)
    res = retrieve(db, notebook_id=nb["id"], query="mitochondria powerhouse cell")
    assert res.chunks
    # distances sorted ascending
    dists = [c.distance for c in res.chunks]
    assert dists == sorted(dists)
