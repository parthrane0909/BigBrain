"""Docling extraction + chunking + embedding dims + vector persistence."""
from __future__ import annotations

from sqlalchemy import select

from app.core.exceptions import ValidationError
from app.models.document_chunk import DocumentChunk
from app.services.embeddings.embedding_service import get_embedding_service
from app.services.ingestion.chunker import PageText, chunk_pages
from app.services.ingestion.docling_adapter import extract_with_docling
from app.services.ingestion.validation import validate_pdf_upload


def test_docling_extraction(pdf_path):
    doc = extract_with_docling(pdf_path)
    assert doc.page_count == 2
    assert len(doc.pages) == 2
    assert doc.pages[0].page_number == 1
    assert "mitochondria" in doc.pages[0].text.lower()
    assert "neural networks" in doc.pages[1].text.lower()


def test_chunk_generation_preserves_page():
    pages = [PageText(text="Alpha beta gamma. " * 50, page_number=3)]
    chunks = chunk_pages(pages, chunk_size=20, chunk_overlap=4)
    assert len(chunks) >= 1
    assert all(c.page_number == 3 for c in chunks)
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))


def test_chunk_overlap_and_size():
    words = " ".join(f"w{i}" for i in range(200))
    chunks = chunk_pages([PageText(text=words, page_number=1)], chunk_size=50, chunk_overlap=10)
    assert len(chunks) >= 3
    assert all(c.content for c in chunks)


def test_embedding_dimensions():
    emb = get_embedding_service()
    v = emb.embed_query("dimension check")
    assert len(v) == 384
    docs = emb.embed_documents(["a", "b", "c"])
    assert len(docs) == 3 and all(len(x) == 384 for x in docs)


def test_embedding_dim_verification():
    emb = get_embedding_service()
    try:
        emb.verify_dim([0.0, 1.0])
        assert False, "should raise"
    except Exception:
        pass


def test_vector_persistence(client, pdf_bytes, db):
    nb = client.post("/api/notebooks", json={"name": "V"}).json()
    s = client.post(f"/api/notebooks/{nb['id']}/sources/upload", files=[("files", ("a.pdf", pdf_bytes, "application/pdf"))]).json()[0]
    rows = db.execute(select(DocumentChunk).where(DocumentChunk.source_id == s["id"])).scalars().all()
    assert rows
    for r in rows:
        assert r.embedding is not None
        assert len(r.embedding) == 384
        assert r.source_id is not None
        assert r.chunk_index >= 0


def test_pdf_validation_magic(pdf_bytes):
    name = validate_pdf_upload(filename="a.pdf", content_type="application/pdf", data=pdf_bytes)
    assert name.endswith(".pdf")


def test_pdf_validation_rejects_nonpdf():
    try:
        validate_pdf_upload(filename="a.pdf", content_type="application/pdf", data=b"nope")
        assert False
    except ValidationError:
        pass


def test_safe_filename():
    name = validate_pdf_upload(filename="My File (1).pdf", content_type="application/pdf", data=b"%PDF-1.4 xxxxxxxx")
    assert "/" not in name and "\\" not in name
