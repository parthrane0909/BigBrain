# Troubleshooting (verified)

- **PG connect fail** → `docker start vector-brain-db`; check `DATABASE_URL` :5433; `curl :8000/api/health`.
- **pgvector missing** `CREATE EXTENSION vector` fails → `pgvector/pgvector:pg16` image or `apt install postgresql-16-pgvector`; DB user create-extension.
- **migration** → `alembic upgrade head`; `alembic check`. No destructive reset.
- **port 8000 in use** → free it; **ECONNREFUSED proxy** → start backend FIRST on :8000; `curl :8000/api/health` then `curl :5173/api/health`.
- **missing Groq key** `llm_not_configured` → set `GROQ_API_KEY` in `backend/.env`; key backend-only.
- **Groq 404 `/openai/v1/openai/v1`** → `GROQ_BASE_URL=https://api.groq.com` (SDK appends `/openai/v1`); normalized. **Groq model invalid** → valid `GROQ_MODEL`. **Groq 401** → check key. **timeout/unavailable** → check network/`GROQ_TIMEOUT`. Key never printed.
- **PDF no text** → scanned/image PDF; OCR off; use text-based PDF. **invalid PDF** → real `%PDF`, size, `.pdf`.
- **embedding download** → network once; `HF_TOKEN` optional; 384-dim; don't mix models.
- **Vue parser** → no duplicate imports; `npm run typecheck`.
- **no Unfiled** → notebooks with `folder_id=NULL` in All; can't create `Unfiled`.
