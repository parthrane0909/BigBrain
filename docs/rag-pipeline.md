# RAG pipeline

**Ingestion:** validate `%PDF`+type+size+safe name → safe store (original unmodified) → `PROCESSING` → **Docling** extract text+page → normalize → **chunk 800 tokens / 120 overlap, page-preserving** → embed **all-MiniLM-L6-v2 384** (verify) → transactional insert `document_chunks` → `COMPLETED`. Failure → `FAILED`+error+cleanup+bounded retry. Only `COMPLETED` retrieved. NOTE/TEXT/URL sources indexed without Docling.

**Query:** user question → notebook + `ALL`|`SELECTED` + `selected_source_ids` → embed query (same model) → pgvector **cosine `<=>`** filtered `notebook_id`, `status='COMPLETED'`, `embedding IS NOT NULL`, optional source ids → **top-5** → numbered context `[S#]` + source id/filename/chunk/page → **Groq** grounding (no fabrication; insufficient-evidence; distinguish inference) → **SSE** `start→citation→token→complete` → map **citations** (only retrieved; page null if unknown) → persist user+assistant+citations. Bounded conversation history. Notebook boundaries never bypassed. Canonical conversation reused.

**Insufficient evidence:** no chunks → clear insufficient message (no LLM call); grounding instructs no fabricated citations/pages. **Quality preserved**; latency optimized by model warmup + singleton + cached Groq client + connection pool. See REQUIREMENTS R-001…R-015.
