# Testing

**Backend (real test PG+pgvector `TEST_DATABASE_URL`, Groq **mocked**, real Docling + 384 embeddings, no paid calls):**
```bash
cd backend && source .venv/bin/activate
pytest tests -v
ruff check app tests
mypy app
alembic check
```
Coverage: notebook CRUD; multi-PDF; invalid; status; Docling; chunking; 384-dim; vector persistence; isolation; collection-wide; selected; top-5; citations; RAG context; mocked Groq; SSE; notes; errors; deletion; integration; RAG-quality; **Groq URL no-dup `/openai/v1`, auth, model, non-stream+stream, timeout, provider**; **PDF reader security + range**; **favorites/folders/sort/pagination/stats**; **one-conversation + ordering + no-dup**; perf (model once); health.
**Frontend (Vitest+jsdom+@vue/test-utils, API mocked):** `npm test`,`npm run lint`,`npm run typecheck`,`npm run build`. Coverage: BigBrain; library table/stats/search/sort/pagination/favorite/folder; hero; actions; **prompt navigator**; folder auto-create; chat streaming/citations/error; notes; PDF reader; responsive. Not weakened.
**Unit vs integration vs live:** automated = unit+integration w/ mocks; **live Groq** separate + env-gated, not required, no paid calls in CI; **manual browser** separate. **Prereqs:** test DB; no Groq key needed for tests.
