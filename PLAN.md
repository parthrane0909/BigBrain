# BigBrain — Implementation Plan

Companion to `REQUIREMENTS.md`. **Incremental; nothing rebuilt; no data destroyed.**

## 1. Architecture
Modular monolith. Vue3 SPA → typed fetch + SSE → FastAPI routes → services (ingestion, embeddings, retrieval, rag, llm/groq, citations, documents, research) → SQLAlchemy → PostgreSQL16+pgvector. Originals local FS. No extra infra. `main.py` thin. See `docs/architecture.md`.

## 2. Structure
`frontend/` (src components/views/layouts/router/stores/services/composables/styles/types; tests; package-lock), `backend/app/{api,core,db,models,schemas,services,repositories}`, `backend/alembic`, `backend/tests`, `backend/requirements.txt`, `storage/uploads`, `docs`, `docker-compose.yml`, env examples, `REQUIREMENTS.md`, `PLAN.md`, `README.md`, `.gitignore`. Internal names unchanged.

## 3. Frontend plan
Vue3 Composition `<script setup>`, TS strict, Pinia, Router (`/`, `/notebooks/:id`, `/notebooks/:id/source/:sourceId`, `/folders/:id`). Library dashboard (table+stats+sidebar+folders/favorites+sort+pagination+search, no Unfiled, no per-row dropdown, aligned actions, hero only All). Workspace (Sources|Chat|Notes/Studio; folder assignment). Chat (one continuous + prompt navigator + streaming + citations + save-as-note + regenerate; no multi-chat/New-Chat; service-unavailable). PDF reader. Folder page + picker. Warm editorial design + organic bg + dynamic buttons + reduced-motion + responsive. Typed API + SSE. No secrets.

## 4. Backend plan
FastAPI factory; pydantic-settings; CORS; structured errors; health; routes. `EmbeddingService` singleton + **startup warmup** + 384-verify. `LLMService` singleton + **cached Groq client** + base-URL normalize + timeout + error mapping + key redaction. Ingestion. Retrieval (cosine top-k notebook+COMPLETED+selected). RAG + citations + SSE + persistence + canonical conversation + timing. Folders/favorites. No stack/secret leak.

## 5. Database plan
Alembic `0001`, `0002` (+folders/favorites); `vector(384)`; `CREATE EXTENSION vector`; FKs+indexes+CHECK; cascade; `SET NULL`; no drop; `alembic check`. See `docs/database-schema.md`. Backup `docs/BACKUP.md`.

## 6. Document ingestion plan
validate→safe store→PROCESSING→Docling→normalize→chunk 800/120 page-preserving→embed→verify 384→transactional insert→COMPLETED; FAILED+cleanup+bounded retry; only COMPLETED; original unmodified; safe delete.

## 7. Embedding plan
all-MiniLM-L6-v2 384; normalized; same docs+query; verify; singleton; warmup; no mixed models; env model (changing invalidates → re-ingest).

## 8. RAG plan
Question→notebook+mode→embed→pgvector cosine filtered→top-5→numbered context+metadata+page→Groq grounding→stream→citation map→persist. Insufficient evidence. No fabrication. Bounded history. See `docs/rag-pipeline.md`.

## 9. Citation plan
Only retrieved; source_id/filename/chunk_id/page/cited_text/original location; page null if unknown; persisted; SSE `citation`; clickable→reader page; no fabricated page.

## 10. Streaming plan
SSE; `start|token|citation|complete|error`; `text/event-stream`; no-cache; progressive; persist on complete; error event; cleanup; no fake streaming; reload stable ids.

## 11. UI/UX plan
§3 + palette/fonts/motion/buttons/responsive/states; reduced-motion; a11y.

## 12. Testing strategy
pytest real test PG+pgvector, Groq mocked, Docling real, real 384 embeddings, integration, RAG-quality, Groq URL/auth/model/timeout, PDF-reader security, favorites/folders/sort/pagination, conversation, prompt-nav(frontend), perf; Vitest+jsdom+@vue/test-utils API-mocked; not weaken; no live paid calls; live Groq separate. See `docs/testing.md`.

## 13. Security strategy
§13 REQUIREMENTS; env-only secrets; `.env` ignored; `.env.example`; `.gitignore`; scan; no commit runtime data; safe paths; no exec; CORS; param SQL; no stack; backup; **no force-push/no history rewrite/no destructive git**; no destroy DB.

## 14. Milestones
M0 docs · M1 foundation · M2 notebooks · M3 sources · M4 ingestion · M5 RAG · M6 chat+prompt-nav · M7 notes+URL+web-search · M8 design · M9 testing · +favorites/folders/sort/pagination · +BigBrain + latency · **Final: cleanup+docs+git+verify+commit+push.**

## 15. Dependencies
backend pinned requirements; frontend package-lock; PG16+pgvector; Alembic; no new deps; no animation lib; typed fetch (no axios).

## 16. Acceptance per milestone
Mapped in REQUIREMENTS §14 + `docs/testing.md` + final reports. **Final task: no new features; verify; document; secret-scan; commit `initial commit`; push safe; no destructive ops.**

## 17. Final cleanup + Git plan
Remove caches/`__pycache__`/`dist`; keep source/tests/migrations/lockfiles/docs/assets; exclude `.env`,`*.env`, runtime uploads, node_modules, dist, caches, logs, local DB; `.env.example` kept; storage `.gitkeep`; preserve `vector-brain-db` + data; inspect `git status`; don't overwrite user changes; remote `origin`; branch `master` (not assume main); no existing remote commits; stage intended; `git diff --cached --check`; secret scan; `git commit -m "initial commit"`; `git push -u origin master`; verify `git status`/`git log -1`. No force.
