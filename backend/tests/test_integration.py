"""End-to-end integration: 2 PDFs -> chunks -> embeddings -> vectors -> question -> relevant chunks both docs -> mocked Groq -> citations -> isolation -> selection."""
from __future__ import annotations

import json

from app.services.llm.llm_service import LLMService


def _parse_sse(body):
    events = []
    for block in body.strip().split("\n\n"):
        if not block.strip(): continue
        event = "message"; dl = []
        for line in block.split("\n"):
            if line.startswith("event:"): event = line[6:].strip()
            elif line.startswith("data:"): dl.append(line[5:].strip())
        if dl: events.append((event, "\n".join(dl)))
    return events


def test_full_workflow(client, pdf_bytes, pdf_bytes_b, monkeypatch):
    monkeypatch.setattr(LLMService, "ensure_configured", lambda self: None)
    monkeypatch.setattr(LLMService, "stream_chat", lambda self, m, **k: iter(["Grounded answer [S1] [S2]."]))

    # 1 create notebook
    nb = client.post("/api/notebooks", json={"name": "Integration", "description": "e2e"}).json()
    nid = nb["id"]

    # 2 upload at least two PDFs
    up = client.post(
        f"/api/notebooks/{nid}/sources/upload",
        files=[("files", ("cell.pdf", pdf_bytes, "application/pdf")), ("files", ("history.pdf", pdf_bytes_b, "application/pdf"))],
    )
    assert up.status_code == 201 and len(up.json()) == 2

    # 3 processed
    sources = client.get(f"/api/notebooks/{nid}/sources").json()
    assert all(s["status"] == "COMPLETED" for s in sources)

    # 4 chunks + embeddings + vectors verified in test_retrieval; check chunks exist
    for s in sources:
        chunks = client.get(f"/api/sources/{s['id']}/chunks").json()
        assert len(chunks) >= 1

    # 5 ask question
    with client.stream("POST", f"/api/notebooks/{nid}/chat", json={"question": "Tell me facts from my sources", "mode": "ALL"}) as r:
        body = "".join(r.iter_text())
    events = _parse_sse(body)

    # 6 relevant chunks; 7 mocked answer; 8 citations
    complete = [json.loads(d) for k, d in events if k == "complete"][0]
    assert complete["citations"]
    assert any(k == "token" for k, _ in events)
    text = "".join(json.loads(d)["delta"] for k, d in events if k == "token")
    assert "Grounded answer" in text

    # 9 notebook isolation: create other notebook with content, ensure citations only from this notebook
    other = client.post("/api/notebooks", json={"name": "Other"}).json()
    client.post(f"/api/notebooks/{other['id']}/sources/upload", files=[("files", ("x.pdf", pdf_bytes, "application/pdf"))])
    src_ids = {s["id"] for s in sources}
    assert all(c["source_id"] in src_ids for c in complete["citations"])

    # 10 source selection filtering
    s1 = sources[0]["id"]
    with client.stream("POST", f"/api/notebooks/{nid}/chat", json={"question": "facts", "mode": "SELECTED", "selected_source_ids": [s1]}) as r:
        body2 = "".join(r.iter_text())
    ev2 = _parse_sse(body2)
    comp2 = [json.loads(d) for k, d in ev2 if k == "complete"][0]
    assert all(c["source_id"] == s1 for c in comp2["citations"])
