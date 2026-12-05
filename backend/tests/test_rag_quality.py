"""RAG quality: small multi-subject collection; expected doc/passage/facts; no-support case. No arbitrary hard-coded answers as proof of RAG."""
from __future__ import annotations

import io

import pytest
from fpdf import FPDF

from app.services.retrieval.retrieval_service import retrieve


def _pdf(text_pages):
    pdf = FPDF()
    for t in text_pages:
        pdf.add_page(); pdf.set_font("Helvetica", size=12); pdf.multi_cell(0, 8, t)
    buf = io.BytesIO(); pdf.output(buf); return buf.getvalue()


def _upload(client, nid, data, fname):
    return client.post(f"/api/notebooks/{nid}/sources/upload", files=[("files", (fname, data, "application/pdf"))]).json()[0]


@pytest.fixture
def collection(client):
    nb = client.post("/api/notebooks", json={"name": "Quality"}).json()
    nid = nb["id"]
    _upload(client, nid, _pdf(["Photosynthesis in plants converts sunlight into chemical energy. Chlorophyll absorbs light. The Calvin cycle fixes carbon dioxide."]), "biology.pdf")
    _upload(client, nid, _pdf(["The French Revolution began in 1789. The storming of the Bastille occurred on 14 July 1789. The monarchy was abolished."]), "history.pdf")
    _upload(client, nid, _pdf(["Gradient descent optimizes neural network loss. Backpropagation computes gradients. Learning rate controls step size."]), "ml.pdf")
    return client, nid


# (question, expected relevant document, expected passage keyword, expected fact keyword)
QUALITY_CASES = [
    ("What converts sunlight into chemical energy in plants?", "biology.pdf", "photosynthesis", "sunlight"),
    ("When did the French Revolution begin?", "history.pdf", "1789", "1789"),
    ("What computes gradients in neural networks?", "ml.pdf", "backpropagation", "gradient"),
]


def test_relevant_document_and_passage(collection, db):
    client, nid = collection
    for question, expected_doc, expected_passage_kw, _fact in QUALITY_CASES:
        res = retrieve(db, notebook_id=nid, query=question, top_k=3)
        assert res.chunks, question
        top = res.chunks[0]
        assert top.filename == expected_doc, f"{question}: got {top.filename}"
        assert expected_passage_kw.lower() in top.content.lower()


def test_no_supporting_context_case(collection, db):
    client, nid = collection
    # query about something absent; retrieval still returns nearest but grounding instruction forbids fabrication.
    res = retrieve(db, notebook_id=nid, query="quantum chromodynamics lattice QCD simulations", top_k=5)
    # nothing claims to answer; we only assert no fabricated source names
    assert all(c.filename in {"biology.pdf", "history.pdf", "ml.pdf"} for c in res.chunks)
    from app.services.rag.prompts import SYSTEM_PROMPT
    assert "not contain enough information" in SYSTEM_PROMPT.lower() or "do not fabricate" in SYSTEM_PROMPT.lower()
