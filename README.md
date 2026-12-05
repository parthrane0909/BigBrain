# BigBrain

**Your knowledge, connected and understood.**

BigBrain is a personal **AI-powered knowledge and research workspace**: organize notebooks, upload documents, search across sources, and receive **grounded AI answers with citations**. A digital library + research assistant + intelligent notebook + document reader + personal knowledge management system. (Formerly Vector-Brain; internal identifiers unchanged.)

---

## Project overview
BigBrain solves fragmented research: your notes, PDFs, and web pages live in isolated notebooks; you ask natural-language questions across them; a RAG pipeline retrieves evidence from **your** sources and Groq streams a **grounded** answer with verifiable **citations** (source + page). Nothing is fabricated; unsupported questions say insufficient evidence. Notes + favorites + folders keep knowledge organized.

## Core features (implemented)
**Notebooks** create/rename/delete(confirm)/search/persist/isolated · **recently accessed + modified + activity** · **favorites** · **folders** (create/rename/delete/move; ≤1; delete→NULL; **no Unfiled**) · **sorting** (name/created/modified/doc-count asc/desc; deterministic; default modified desc) · **pagination** (10/20/50; backend; no N+1; reset; no invalid page) · table library + real **stats** (total notebooks/documents/favorites/folders) · hero(only All) · no per-row dropdown · aligned actions.
**Sources** multi-PDF + drag-drop · real `%PDF`+type+size validation · safe storage · states UPLOADED/PROCESSING/COMPLETED/FAILED · errors · page count/size · remove · open original · search · select/deselect · `ALL`|`SELECTED` · paste-text · create-note · **website URL** · web-search provider abstraction (no fabricated results; no auto-import) · only COMPLETED retrieved · **original PDF reader** (`GET …/sources/{sid}/file`, ownership, safe path, `application/pdf`, **Range**, page nav, close, extracted passages secondary; RAG independent).
**Document processing** **Docling** · normalize (original untouched) · **chunk 800/120 page-preserving** · **sentence-transformers/all-MiniLM-L6-v2 384-dim** · pgvector **cosine `<=>` top-5** · notebook+COMPLETED+selected filters · no cross-notebook · no fabricated cite/page · insufficient-evidence · grounding · bounded history.
**Chat** **one continuous conversation per notebook** (no multi-chat, no New Chat) · **prompt navigator** (user prompts, search actual text, smooth jump+highlight, active tracking, collapsible, no API on click) · **SSE** `start/token/citation/complete/error` · streaming · **citations clickable→source/page** · persisted user+assistant+citations · copy · **save-as-note** · regenerate · suggested · source controls · states · service-unavailable · **Groq** real.
**Notes** CRUD/rename/delete/**autosave**/search · separate · not auto-indexed · save answer + source refs · note-from-passage.
**Studio** extensible; unavailable clearly marked; no fake.
**Design** warm off-white; **Cormorant Garamond + DM Sans**; palette; organic animated bg; dynamic buttons; reduced-motion; responsive; empty/loading/error.
**Quality** embedding model loaded once + startup warmup; cached Groq client; pool; no N+1; timing instrumentation; **no secrets committed**.

## Screenshots
No screenshots are bundled. To add later, place safe (no private data) images in `docs/screenshots/` and link relative paths, e.g. `![Library](docs/screenshots/library.png)`. The screenshot section is intentionally a placeholder.

## Architecture
Modular monolith. See [`docs/architecture.md`](docs/architecture.md).

```mermaid
flowchart LR
  U[User] --> FE[Vue 3 + Vite + TS + Pinia + Router]
  FE -->|REST| API[FastAPI + Pydantic + SQLAlchemy]
  FE -->|SSE| API
  API --> DOC[Docling] & EMB[all-MiniLM-L6-v2 384] & RAG[retrieval+context]
  API --> DB[(PostgreSQL 16 + pgvector)]
  RAG --> GROQ[Groq API]
  RAG -->|stream + citations| FE
  API --> FS[(local storage)]
```
**Frontend:** Vue3, Composition API, Vite, TypeScript, Pinia, Vue Router, typed fetch+SSE, CSS vars. **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2. **DB:** PostgreSQL16 + pgvector `vector(384)`, cosine, exact, Alembic. **Doc processing:** Docling. **Embeddings:** sentence-transformers/all-MiniLM-L6-v2 384. **LLM:** Groq (env model; SSE; no key in Vue). **Comm:** REST + **SSE**. **Files:** local `UPLOAD_DIR`, safe names, path-traversal guard, no execution.

### RAG workflow
1 user uploads PDF · 2 backend validates · 3 original stored · 4 **Docling** extract · 5 normalize · 6 chunk 800/120 page-preserving · 7 **384-dim** embeddings · 8 stored in **pgvector** · 9 question → query embedding · 10 cosine top-5 filtered notebook+COMPLETED+selected · 11 context→Groq · 12 **stream** · 13 citations→original source/page · 14 conversation+citations persisted. Insufficient evidence when unsupported; **notebook isolation**; not auto-indexed notes. See [`docs/rag-pipeline.md`](docs/rag-pipeline.md).

## Technology stack
| Tech | Purpose | Version |
|---|---|---|
| Vue 3 / Vite / TypeScript / Pinia / Vue Router | frontend | see `frontend/package.json` + lockfile |
| Python | backend | 3.12 |
| FastAPI / Pydantic v2 / SQLAlchemy 2 | API | `backend/requirements.txt` |
| PostgreSQL | persistence | 16 |
| pgvector | `vector(384)` cosine | `pgvector/pgvector:pg16` |
| Docling | PDF extraction | `backend/requirements.txt` |
| sentence-transformers `all-MiniLM-L6-v2` | 384-dim embeddings | `backend/requirements.txt` |
| Groq API | LLM streaming | env `GROQ_MODEL` |
| SSE | streaming | FastAPI StreamingResponse |
| Alembic | migrations | `backend/alembic` |
| Local FS | originals | `UPLOAD_DIR` |
Versions not invented; check manifests.

## Project directory structure
```
backend/app/{api/routes,core,db,models,schemas,services/{ingestion,embeddings,retrieval,rag,llm,citations,documents,research},repositories}
backend/alembic/versions   backend/tests   backend/requirements.txt   backend/.env.example
frontend/src/{components,views,layouts,router,stores,services,composables,styles,types,assets,public}
frontend/tests   frontend/package.json   frontend/package-lock.json   vite/tsconfig/eslint
storage/uploads/(.gitkeep)   docs/   REQUIREMENTS.md   PLAN.md   README.md   .gitignore   docker-compose.yml   .env.example
```
Full tree in `docs/architecture.md`. Internal names not renamed.

## Prerequisites
Python 3.12 · Node 20+ + npm · Docker · PostgreSQL16+pgvector (or compose image) · network once for embedding + Docling models · **Groq API key for live AI answers** (not needed for ingestion/tests; never invented).

## Installation & setup
**Fresh:**
```bash
git clone <repo> BigBrain && cd BigBrain
docker compose up -d db                       # PostgreSQL16+pgvector :5433 vb/vb/vectorbrain (fresh ONLY)
cd backend && python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                          # set DATABASE_URL + GROQ_API_KEY
alembic upgrade head                          # `alembic check`
cd ../frontend && npm install
```
**Existing dev DB (do NOT recreate):** `docker start vector-brain-db`; `DATABASE_URL=postgresql+psycopg://vb:vb@localhost:5433/vectorbrain`. **Never** `docker compose down -v`, `docker volume rm`, `docker rm -f vector-brain-db`. Full: [`docs/development-setup.md`](docs/development-setup.md).

## Environment variables
`.env.example` + `backend/.env.example` (no real secrets; `.env` gitignored; key backend-only).
| Var | Purpose | Required | Default |
|---|---|---|---|
| DATABASE_URL | PG+pgvector | yes | `postgresql+psycopg://vb:vb@localhost:5433/vectorbrain` |
| GROQ_API_KEY | Groq key (server only) | yes for AI answers | — |
| GROQ_MODEL | model id | no | `llama-3.1-8b-instant` (project `.env` may set `openai/gpt-oss-120b`) |
| GROQ_BASE_URL | Groq base | no | `https://api.groq.com` (**no `/openai/v1`; SDK appends; no duplicate**) |
| EMBEDDING_MODEL | embeddings | no | `sentence-transformers/all-MiniLM-L6-v2` (changing invalidates → re-ingest) |
| EMBEDDING_DIM | dim | no | `384` |
| UPLOAD_DIR | originals | no | `storage/uploads` |
| MAX_UPLOAD_SIZE | bytes | no | `52428800` |
| FRONTEND_ORIGIN | CORS | no | `http://localhost:5173` |
| BACKEND_HOST / BACKEND_PORT | bind | no | `0.0.0.0`/`8000` |
| RETRIEVAL_TOP_K | chunks | no | `5` |
| CHUNK_SIZE_TOKENS / CHUNK_OVERLAP_TOKENS | chunking | no | `800`/`120` |
| LLM_TEMPERATURE / LLM_MAX_TOKENS / MAX_HISTORY_MESSAGES / LLM_TIMEOUT | LLM | no | `0.2`/`1024`/`8`/`30` |
| WEB_SEARCH_PROVIDER / WEB_SEARCH_API_KEY / WEB_SEARCH_BASE_URL | web research | no | unset → clear msg |
| VITE_API_BASE | FE base | no | same-origin + Vite proxy |

## Running the application
```bash
# backend
cd backend && source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload      # :8000
# frontend (separate shell)
cd frontend && npm run dev                                     # http://localhost:5173 (proxy /api->:8000)
```
**App:** `http://localhost:5173` · **API docs (Swagger):** `http://localhost:8000/docs` · **Health:** `GET http://localhost:8000/api/health` · **Frontend proxy health:** `curl http://localhost:5173/api/health`. **Start backend first** to avoid proxy `ECONNREFUSED`. No secrets to frontend.

## Database & migrations
PostgreSQL16 + pgvector; `CREATE EXTENSION IF NOT EXISTS vector`; `vector(384)`; cosine `<=>`; exact; `alembic upgrade head`; `alembic check`; **no destructive reset**; backup `docs/BACKUP.md`. Schema `docs/database-schema.md`.

## API documentation
`docs/api-reference.md` + Swagger `/docs`. Health, notebooks(+query/stats/favorite), folders, sources(+secure original-PDF range), chat SSE + conversations/messages canonical, notes. `{"error":{"code","message"}}`.

## Testing
```bash
cd backend && source .venv/bin/activate
pytest tests -v && ruff check app tests && mypy app && alembic check
cd ../frontend && npm test && npm run lint && npm run typecheck && npm run build
```
Automated (unit+integration; **Groq mocked**; real Docling + 384 embeddings; test PG+pgvector; **no paid calls**) vs **live Groq** (separate; not claimed unless actually run) vs **manual browser** (separate). `docs/testing.md`. **Verified results in final report; not weakened.**

## Known limitations
Single-user (no auth); PDF-only ingestion in this build (+paste-text/note/URL; DOCX/TXT/MD deferred); **scanned-PDF OCR off**; CPU-only embedding ok; exact search (no HNSW); web-search provider abstraction but no bundled provider; minimal Studio (no fake); canonical conversation + legacy preserved; no DB constraint for folder-name uniqueness (app-level); not visually inspected in a browser here. See `docs/troubleshooting.md`.

## Future improvements
Deferred (no fake UI): advanced Studio/audio, Deep Research, cross-notebook UI, DOCX/TXT/MD, YouTube/audio, auth/multi-user, HNSW, OCR, sophisticated annotation, mobile app. See `REQUIREMENTS.md` §18.

## Troubleshooting
`docs/troubleshooting.md`. **Backup/recovery:** `docs/BACKUP.md`. **No secrets in repo; no destructive git/docker.**

## License
No license has been specified. The decision is left to the project owner. (Not assumed open-source under any specific license.)
