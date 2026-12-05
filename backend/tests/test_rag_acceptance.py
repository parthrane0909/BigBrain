"""RAG acceptance criteria (REQUIREMENTS Phase 1): two PDFs, cross-doc, selection, unsupported, persistence."""
from __future__ import annotations

import io
import json

from fpdf import FPDF

from app.services.llm.llm_service import LLMService


def _pdf(text):
    pdf = FPDF(); pdf.add_page(); pdf.set_font("Helvetica", size=12); pdf.multi_cell(0, 8, text)
    buf = io.BytesIO(); pdf.output(buf); return buf.getvalue()


def _parse(body):
    ev = []
    for block in body.strip().split("\n\n"):
        if not block.strip(): continue
        event = "message"; dl = []
        for line in block.split("\n"):
            if line.startswith("event:"): event = line[6:].strip()
            elif line.startswith("data:"): dl.append(line[5:].strip())
        if dl: ev.append((event, json.loads("\n".join(dl))))
    return ev


def _mock_groq(monkeypatch):
    monkeypatch.setattr(LLMService, "ensure_configured", lambda self: None)
    # echo a grounded marker; rely on real retrieval for evidence
    def fake(self, messages, **kw):
        joined = "\n".join(m["content"] for m in messages)
        yield "Answer grounded in sources." if "[S1]" in joined else "The provided sources do not contain enough information to answer this."
    monkeypatch.setattr(LLMService, "stream_chat", fake)


def _setup_two(client):
    nb = client.post("/api/notebooks", json={"name": "Two"}).json()
    a = client.post(f"/api/notebooks/{nb['id']}/sources/upload", files=[("files", ("A.pdf", _pdf("Alpha fact: photosynthesis converts sunlight into chemical energy in plants."), "application/pdf"))]).json()[0]
    b = client.post(f"/api/notebooks/{nb['id']}/sources/upload", files=[("files", ("B.pdf", _pdf("Beta fact: the storming of the Bastille occurred on 14 July 1789."), "application/pdf"))]).json()[0]
    return nb, a, b


def test_two_pdfs_both_completed(client, monkeypatch):
    _mock_groq(monkeypatch)
    nb, a, b = _setup_two(client)
    assert a["status"] == "COMPLETED" and b["status"] == "COMPLETED"
    assert len(client.get(f"/api/notebooks/{nb['id']}/sources").json()) == 2


def test_question_in_A_cites_A(client, monkeypatch):
    _mock_groq(monkeypatch); nb, a, b = _setup_two(client)
    with client.stream("POST", f"/api/notebooks/{nb['id']}/chat", json={"question": "What converts sunlight into chemical energy in plants?"}) as r:
        body = "".join(r.iter_text())
    cits = [d for k, d in _parse(body) if k == "citation"]
    assert cits and all(c["source_filename"] == "A.pdf" for c in cits[:1]) or any(c["source_filename"]=="A.pdf" for c in cits)
    assert cits[0]["source_filename"] == "A.pdf"


def test_question_in_B_cites_B(client, monkeypatch):
    _mock_groq(monkeypatch); nb, a, b = _setup_two(client)
    with client.stream("POST", f"/api/notebooks/{nb['id']}/chat", json={"question": "When was the storming of the Bastille?"}) as r:
        body = "".join(r.iter_text())
    cits = [d for k, d in _parse(body) if k == "citation"]
    assert cits and cits[0]["source_filename"] == "B.pdf"


def test_cross_document_retrieval(client, monkeypatch):
    _mock_groq(monkeypatch); nb, a, b = _setup_two(client)
    with client.stream("POST", f"/api/notebooks/{nb['id']}/chat", json={"question": "science and history facts", "top_k": 5}) as r:
        body = "".join(r.iter_text())
    names = {c["source_filename"] for k, c in _parse(body) if k == "citation"}
    assert names == {"A.pdf", "B.pdf"}


def test_selected_source_excludes_other(client, monkeypatch):
    _mock_groq(monkeypatch); nb, a, b = _setup_two(client)
    # select only A, ask about B
    with client.stream("POST", f"/api/notebooks/{nb['id']}/chat", json={"question": "When was the Bastille stormed?", "mode": "SELECTED", "selected_source_ids": [a["id"]]}) as r:
        body = "".join(r.iter_text())
    cits = [c for k, c in _parse(body) if k == "citation"]
    assert all(c["source_filename"] != "B.pdf" for c in cits)
    assert all(c["source_id"] == a["id"] for c in cits)


def test_unsupported_question_insufficient(client, monkeypatch):
    nb, a, b = _setup_two(client)
    monkeypatch.setattr(LLMService, "ensure_configured", lambda self: None)
    monkeypatch.setattr(LLMService, "stream_chat", lambda self, m, **k: iter(["The provided sources do not contain enough information to answer this."]))
    with client.stream("POST", f"/api/notebooks/{nb['id']}/chat", json={"question": "What is the recipe for quantum soup on Mars?"}) as r:
        body = "".join(r.iter_text())
    text = "".join(d["delta"] for k, d in _parse(body) if k == "token")
    assert "do not contain enough information" in text or "insufficient" in text.lower()


def test_no_sources_insufficient_without_groq(client, monkeypatch):
    nb = client.post("/api/notebooks", json={"name": "Empty"}).json()
    # no LLM call should be needed when no chunks
    with client.stream("POST", f"/api/notebooks/{nb['id']}/chat", json={"question": "anything"}) as r:
        body = "".join(r.iter_text())
    kinds = [k for k, _ in _parse(body)]
    assert "complete" in kinds
    text = "".join(d["delta"] for k, d in _parse(body) if k == "token")
    assert "not contain enough information" in text


def test_conversation_persistence_and_refresh(client, monkeypatch):
    _mock_groq(monkeypatch); nb, a, b = _setup_two(client)
    with client.stream("POST", f"/api/notebooks/{nb['id']}/chat", json={"question": "photosynthesis?"}) as r:
        body = "".join(r.iter_text())
    conv = [d for k, d in _parse(body) if k == "complete"][0]["conversation_id"]
    # "refresh" == re-fetch
    convs = client.get(f"/api/notebooks/{nb['id']}/conversations").json()
    assert any(c["id"] == conv for c in convs)
    msgs = client.get(f"/api/conversations/{conv}/messages").json()
    roles = [m["role"] for m in msgs]
    assert roles.count("user") == 1 and roles.count("assistant") == 1
    assert msgs[-1]["citations"]


def test_conversation_search_title_and_question(client, monkeypatch):
    _mock_groq(monkeypatch); nb, a, b = _setup_two(client)
    with client.stream("POST", f"/api/notebooks/{nb['id']}/chat", json={"question": "When was the Bastille stormed?"}) as r:
        body = "".join(r.iter_text())
    conv = [d for k, d in _parse(body) if k == "complete"][0]["conversation_id"]
    # search by a word from the user question
    res = client.get(f"/api/notebooks/{nb['id']}/conversations", params={"q": "Bastille"}).json()
    assert any(c["id"] == conv for c in res)
    # search no match
    assert client.get(f"/api/notebooks/{nb['id']}/conversations", params={"q": "zzzznotfound"}).json() == []
    # notebook-scoped: other notebook search doesn't see it
    other = client.post("/api/notebooks", json={"name": "Other"}).json()
    assert client.get(f"/api/notebooks/{other['id']}/conversations", params={"q": "Bastille"}).json() == []
    # new conversation doesn't delete previous
    convs_before = len(client.get(f"/api/notebooks/{nb['id']}/conversations").json())
    with client.stream("POST", f"/api/notebooks/{nb['id']}/chat", json={"question": "photosynthesis?"}) as r:
        "".join(r.iter_text())
    assert len(client.get(f"/api/notebooks/{nb['id']}/conversations").json()) >= convs_before


def test_one_continuous_conversation_per_notebook(client, monkeypatch):
    _mock_groq(monkeypatch); nb, a, b = _setup_two(client)
    ids = []
    for q in ["first question", "second question", "third question"]:
        with client.stream("POST", f"/api/notebooks/{nb['id']}/chat", json={"question": q}) as r:
            body = "".join(r.iter_text())
        ids.append([d for k, d in _parse(body) if k == "complete"][0]["conversation_id"])
    assert len(set(ids)) == 1  # same canonical conversation every time
    convs = client.get(f"/api/notebooks/{nb['id']}/conversations").json()
    # no duplicate user messages
    msgs = client.get(f"/api/conversations/{ids[0]}/messages").json()
    users = [m["content"] for m in msgs if m["role"] == "user"]
    assert users == ["first question", "second question", "third question"]
    assert len(users) == len(set(users))
    # primary conversation endpoint
    primary = client.get(f"/api/notebooks/{nb['id']}/conversation").json()
    assert primary["id"] == ids[0]
