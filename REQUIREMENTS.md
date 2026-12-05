# BigBrain — Requirements

**Product name:** BigBrain (nickname **BigB**) · tagline *Your knowledge, connected and understood.*
**Category:** AI-powered personal knowledge management, research, and multi-document RAG application.

> Internal identifiers (Python modules, DB tables, API paths, `vector-brain-db`, `vectorbrain`) are intentionally unchanged; rename is **branding-only**.

---

## 1. Overview / Vision / Business objective
BigBrain is a single-user local research workspace + digital library + intelligent notebook + document reader + PKM. Create isolated notebooks; add sources; ask across them; get grounded answers with verifiable citations; keep notes; organize. Optimize **correctness, traceability, trust** over feature count. Nothing fabricated.

## 2. Target user assumptions
Single local user; no auth/multi-tenant in scope; English/UTF-8; Groq key optional (without it ingestion + retrieval work, AI answers return clear `llm_not_configured`); local PostgreSQL+pgvector; safe generated filenames.

## 3. Requirement categories
**DOCUMENTED** (original guide/prompt) · **APPROVED PRODUCT DIRECTION** · **RECOMMENDED IMPLEMENTATION** · **ASSUMPTION** · **OPEN QUESTION**.

---

## 4. Documented original requirements (preserve verbatim, not renumbered)
Source: *LITE IMPLEMENTATION GUIDE — Notebook LLM Lite*. Core objective: build a Second Brain; upload multiple PDFs; ask across all documents using RAG with PostgreSQL.

| ID | Requirement |
|----|-------------|
| R-001 | Personal Second Brain for studying. |
| R-002 | Upload multiple PDF documents. |
| R-003 | Manage multiple uploaded documents. |
| R-004 | Query across all uploaded documents. |
| R-005 | Retrieval-Augmented Generation. |
| R-006 | Display citations from relevant source documents. |
| R-007 | Vue.js 3 frontend. |
| R-008 | FastAPI backend. |
| R-009 | Groq API for AI answer generation. |
| R-010 | Docling document processing. |
| R-011 | PostgreSQL persistent storage. |
| R-012 | pgvector vector storage + similarity. |
| R-013 | 384-dimensional embeddings. |
| R-014 | Cosine similarity semantic retrieval. |
| R-015 | Retrieve five highest-ranked results (top-5). |
| R-016 | App-level document state (realized via Pinia stores). |
| R-017 | `DocumentManager.vue` uploads + lists documents. |
| R-018 | `ChatInterface.vue` questions across all documents. |
| R-019 | Stream AI responses + display citations. |
| R-020 | Original target answer latency below one second. |

**R-020 qualification:** sub-second target preserved; **measurement boundary unresolved**; do not claim complete streamed response always <1s; measure separately **query-embedding**, **vector-retrieval**, **time-to-first-token**, **complete-response**.

---

## 5. Approved extensions (unique IDs)
**Notebooks** R-NB-01…13 (create/name/desc, list, recent, search, open, rename, delete-confirm, timestamps, source count, persistence, isolation). **Sources** R-SRC-01…14 (panel, add, multi-PDF, list, name/type/date/status/size/pages, error, select, remove, open original, search, states UPLOADED/PROCESSING/COMPLETED/FAILED, only COMPLETED retrieved, `ALL`|`SELECTED`, paste-text/note). **Web** R-WEB-01…06 (URL ingestion, provider abstraction, explicit select-import, no auto-import, no fabrication, no-provider guidance, Fast/Deep extensible). **Chat** R-CHAT-01…14 (NL, multi-doc, citations page-level clickable, follow-ups, history, SSE, suggested, copy, save-as-note, regenerate, clear, source controls, states, notebook context, insufficient evidence). **Notes** R-NOTE-01…11 (CRUD, rename, delete, autosave, search, save answer, preserve refs, separate, not auto-indexed, note-from-passage, optional explicit index). **Reader** R-READ-01…07 (open original PDF, page nav, in-doc search, content, highlight/note-from-selection, citation jump, AI explain, page numbers). **Studio** R-STUDIO-01…04 (extensible, reuse retrieval, `generated_artifacts`, retain refs, unavailable marked, no fake). **Library** R-LIB-01…03 (all/recent/recently-modified + recent sources/notes, name search, cross-notebook extensible). **Favorites/folders** (persistent favorite; folder create/rename/delete/move; ≤1 folder; delete→NULL not notebook-delete; **no Unfiled**). **Conversation** (one continuous per notebook; no multi-chat; prompt navigator; no New Chat).

---

## 6. Functional invariants
Notebook CRUD persists; multi-PDF; validate real `%PDF`+type+size+safe name; full ingestion; failure `FAILED`+error+cleanup+bounded retry; only `COMPLETED`; RAG order; grounding; top-5; no fabrication; SSE; persist messages+citations; notes separate; no auto-index; **notebook isolation in SQL**.

## 7. Non-functional
R-020 + NFR: lightweight (no Redis/Celery/RabbitMQ/Elasticsearch/K8s/microservices/extra vector DB); persistent; accessible; reduced-motion; no secrets/stack-to-leak; structured logging; constraints; no orphans; no N+1. Warm editorial UI; Cormorant Garamond + DM Sans; palette (Old Paper #F5F0E6, Warm Ivory #FBF8F1, Soft Sand #E9E0D2, Espresso #332D27, Muted Sage #A9B7A0, Dusty Terracotta #C58C75, Soft Olive #858D68, Muted Gold #C4A66A); animated organic bg; dynamic buttons; responsive.

## 8. Technology constraints (not changed)
Vue3+Composition+Vite+TS+Router+Pinia+typed fetch; Python3.12+FastAPI+Pydantic v2+SQLAlchemy2; PostgreSQL16+pgvector `vector(384)`; Docling; sentence-transformers/all-MiniLM-L6-v2 384-dim cosine; **Groq** env `GROQ_API_KEY`/`GROQ_MODEL`, base `https://api.groq.com`, SDK appends `/openai/v1`, no duplicate, no hard-coded model, isolated; local FS; **SSE**; venv+pip+requirements.txt; npm; Docker Compose pgvector/pgvector:pg16; **Alembic**; env vars (DATABASE_URL, GROQ_API_KEY, GROQ_MODEL, GROQ_BASE_URL, EMBEDDING_MODEL, EMBEDDING_DIM, UPLOAD_DIR, MAX_UPLOAD_SIZE, FRONTEND_ORIGIN, BACKEND_HOST, BACKEND_PORT, RETRIEVAL_TOP_K, CHUNK_SIZE_TOKENS, CHUNK_OVERLAP_TOKENS, ...); no Groq key to Vue.

## 9. Database requirements
Normalized; UUID PKs; timestamps; `ON DELETE CASCADE`; no orphan chunks; `vector(384)`; cosine `<=>`; exact; top-5; `notebook_id`+`status='COMPLETED'`+optional source filter; backend isolation; `CREATE EXTENSION vector`; reversible migrations preserve data. Tables: notebooks, sources, document_chunks, notes, conversations, messages, citations, generated_artifacts, folders. `notebooks.is_favorite`, `notebooks.folder_id→folders ON DELETE SET NULL`. See `docs/database-schema.md`.

## 10. API requirements
REST + SSE; Pydantic; UUID; `{"error":{"code","message"}}`; no stack/secrets; see `docs/api-reference.md`. Health; notebooks (+query/stats/favorite); folders; sources (+secure original-PDF + range); chat SSE + conversations/messages + canonical; notes.

## 11. RAG requirements
Flow per §6; chunk 800/120 (config); page-preserving; per-chunk embeddings; verify 384; same model; context numbered + metadata; grounding; bounded history; insufficient-evidence; no fabricated cite/page; context limits; Groq model env; isolated LLM; timing instrumentation; model loaded once + warmup; Groq client reused.

## 12. UI/UX requirements
See §7 + prior detailed spec. **BigBrain/BigB.** Library table + stats + sidebar + hero(only All) + folders/favorites + sort + pagination + no Unfiled + no per-row dropdown + actions aligned. Chat one continuous + prompt navigator. Not dark mono.

## 13. Security requirements
PDF magic+type+size+safe names+traversal; no execution; env secrets; no committed creds; `.env` ignored + `.env.example`; backend validation; parameterized SQL; CORS; structured errors; processing failure; safe deletion; no orphans; conn mgmt; FS consistency; backup (`docs/BACKUP.md`); single-user; key backend-only; **secret scan before commit; no force-push; no history rewrite**.

## 14. Acceptance criteria
AC-001…AC-035 (library, notebook persist, multi-PDF, validation, Docling, chunks, page meta, 384-dim, pgvector, status, only-COMPLETED, cross-source, cosine, top-5, selected, isolation, Groq grounded, streaming, citations, click→page, notes, save-answer, warm editorial, fonts, animated bg, buttons, responsive, tests, README, commands, missing-creds guidance, no secrets, no destruction). Plus PDF-reader, favorites/folders, sorting/pagination, conversation, prompt-nav, latency criteria. **Verified in final reports; not claiming untested.**

## 15. Assumptions
A-01 empty→existing project (no rebuild); A-02 single-user; A-03 PG16+pgvector docker `:5433`, `vectorbrain`, `vb`; A-04 800/120; A-05 top-5; A-06 `GROQ_MODEL` env (not invented); key not assumed; A-07 embedding cached after once; A-08 Docling cached; A-09 exact search; A-10 no web provider; A-11 R-016/17/18 preserved; A-12 Studio minimal; A-13 notes separate. **No infra rename.**

## 16. Open questions
R-020 boundary; Groq model/rate-limits; web-search provider; cross-notebook scope; auth; advanced Studio; real-folder-named-Unfiled (verified none).

## 17. Traceability
Maps R-001…R-020 + extensions → backend/frontend/DB/tests (see PLAN.md + final reports).

## 18. Deferred / out of scope
Advanced Studio, audio overviews, Deep Research synthesis, cross-notebook UI, DOCX/TXT/MD, YouTube/audio, auth/multi-user, HNSW, OCR scanned PDF, sophisticated annotation, mobile app, collaborative editing. No fake UI. **No renaming DB/API/infra.**
