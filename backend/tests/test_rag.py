"""RAG context construction, citation mapping, mocked Groq, SSE structure, persistence, insufficient evidence."""
from __future__ import annotations

import json
import uuid

from app.services.citations.citation_mapper import map_citations
from app.services.rag.prompts import CONTEXT_TEMPLATE, SYSTEM_PROMPT
from app.services.retrieval.context_builder import build_context
from app.services.retrieval.retrieval_service import RetrievedChunk


def _chunk(name="a.pdf", page=1, text="hello world"):
    return RetrievedChunk(
        chunk_id=uuid.uuid4(), source_id=uuid.uuid4(), filename=name, page_number=page,
        content=text, distance=0.1, original_url=None, file_path=None, source_type="PDF",
    )


def test_context_construction():
    chunks = [_chunk(text="fact one"), _chunk(name="b.pdf", page=2, text="fact two")]
    ctx = build_context(chunks)
    assert "[S1]" in ctx and "[S2]" in ctx
    assert "fact one" in ctx and "fact two" in ctx
    assert "page 2" in ctx
    assert "a.pdf" in ctx


def test_empty_context():
    assert "no sources retrieved" in build_context([])


def test_citation_mapping():
    c = _chunk(name="src.pdf", page=4, text="evidence")
    cits = map_citations([c])
    assert len(cits) == 1
    cit = cits[0]
    assert cit.source_filename == "src.pdf"
    assert cit.page_number == 4
    assert cit.cited_text == "evidence"
    assert cit.source_id == c.source_id and cit.chunk_id == c.chunk_id
    assert "page=4" in (cit.original_source_location or "")


def test_citation_no_fabricated_page():
    c = _chunk(page=None)
    cit = map_citations([c])[0]
    assert cit.page_number is None


def test_grounding_prompt_rules():
    p = SYSTEM_PROMPT.lower()
    assert "do not fabricate" in p
    assert "insufficient" in p or "not contain enough" in p
    assert "[s1]" in p
    rendered = CONTEXT_TEMPLATE.format(context="X", question="Q?")
    assert "Q?" in rendered


def test_groq_integration_mocked(client, pdf_bytes, monkeypatch):
    """Full chat flow with mocked Groq; verify SSE + persistence + citations."""
    from app.services.llm.llm_service import LLMService

    def fake_stream(self, messages, *, temperature=None, max_tokens=None):
        # grounding: assert context passed
        joined = "\n".join(m["content"] for m in messages)
        assert "mitochondria" in joined.lower() or "powerhouse" in joined.lower() or "[S1]" in joined
        yield "The "
        yield "mitochondria "
        yield "is the powerhouse [S1]."

    monkeypatch.setattr(LLMService, "ensure_configured", lambda self: None)
    monkeypatch.setattr(LLMService, "stream_chat", fake_stream)

    nb = client.post("/api/notebooks", json={"name": "RAG"}).json()
    client.post(f"/api/notebooks/{nb['id']}/sources/upload", files=[("files", ("a.pdf", pdf_bytes, "application/pdf"))])

    with client.stream("POST", f"/api/notebooks/{nb['id']}/chat", json={"question": "What is the powerhouse of the cell?"}) as r:
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/event-stream")
        body = "".join(r.iter_text())

    events = _parse_sse(body)
    kinds = [e[0] for e in events]
    assert "start" in kinds
    assert "token" in kinds
    assert "citation" in kinds
    assert "complete" in kinds
    assert kinds[-1] == "complete"
    # tokens reconstruct answer
    text = "".join(json.loads(d)["delta"] for k, d in events if k == "token")
    assert "powerhouse" in text
    # complete carries citations
    complete = [json.loads(d) for k, d in events if k == "complete"][0]
    assert complete["citations"]
    assert complete["metrics"]["vector_retrieval_ms"] is not None
    cit = complete["citations"][0]
    assert cit["source_filename"] == "a.pdf" and cit["chunk_id"]

    # persisted messages + citations
    convs = client.get(f"/api/notebooks/{nb['id']}/conversations").json()
    assert convs
    msgs = client.get(f"/api/conversations/{convs[0]['id']}/messages").json()
    roles = [m["role"] for m in msgs]
    assert "user" in roles and "assistant" in roles
    assistant = [m for m in msgs if m["role"] == "assistant"][0]
    assert assistant["citations"]


def test_llm_not_configured_clear_error(client, pdf_bytes, monkeypatch):
    """Without Groq key, clear error event; no fake answer; nothing persisted as success."""
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    from app.core.config import settings
    monkeypatch.setattr(settings, "groq_api_key", None, raising=False)

    nb = client.post("/api/notebooks", json={"name": "NoKey"}).json()
    client.post(f"/api/notebooks/{nb['id']}/sources/upload", files=[("files", ("a.pdf", pdf_bytes, "application/pdf"))])
    with client.stream("POST", f"/api/notebooks/{nb['id']}/chat", json={"question": "hi"}) as r:
        body = "".join(r.iter_text())
    events = _parse_sse(body)
    kinds = [e[0] for e in events]
    assert "error" in kinds
    err = [json.loads(d) for k, d in events if k == "error"][0]
    assert err["code"] == "llm_not_configured"
    assert "GROQ_API_KEY" in err["message"]
    assert "token" not in kinds  # no fabricated streaming


def test_selected_source_retrieval_via_chat(client, pdf_bytes, pdf_bytes_b, monkeypatch):
    from app.services.llm.llm_service import LLMService
    monkeypatch.setattr(LLMService, "ensure_configured", lambda self: None)
    monkeypatch.setattr(LLMService, "stream_chat", lambda self, m, **k: iter(["ok"]))
    nb = client.post("/api/notebooks", json={"name": "Sel"}).json()
    s1 = client.post(f"/api/notebooks/{nb['id']}/sources/upload", files=[("files", ("cell.pdf", pdf_bytes, "application/pdf"))]).json()[0]
    client.post(f"/api/notebooks/{nb['id']}/sources/upload", files=[("files", ("hist.pdf", pdf_bytes_b, "application/pdf"))])
    with client.stream("POST", f"/api/notebooks/{nb['id']}/chat", json={"question": "French Revolution", "mode": "SELECTED", "selected_source_ids": [s1["id"]]}) as r:
        body = "".join(r.iter_text())
    events = _parse_sse(body)
    cits = [json.loads(d) for k, d in events if k == "citation"]
    assert all(c["source_filename"] == "cell.pdf" for c in cits)


def _parse_sse(body: str):
    events = []
    for block in body.strip().split("\n\n"):
        if not block.strip():
            continue
        event = "message"; data_lines = []
        for line in block.split("\n"):
            if line.startswith("event:"): event = line[6:].strip()
            elif line.startswith("data:"): data_lines.append(line[5:].strip())
        if data_lines:
            events.append((event, "\n".join(data_lines)))
    return events
