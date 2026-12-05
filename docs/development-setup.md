# Development setup

**Prereqs:** Python 3.12, Node 20+ + npm, Docker, PostgreSQL 16 + pgvector (or Docker `pgvector/pgvector:pg16`), Groq key for live AI. **Never commit `.env`.**

**Fresh:**
```bash
git clone <repo> && cd <repo>
docker compose up -d db                         # :5433 pgvector/pgvector:pg16 vb/vb/vectorbrain (fresh only)
cd backend && python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                            # set GROQ_API_KEY + DATABASE_URL
alembic upgrade head                            # `alembic check`
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload      # :8000/api/health :8000/docs
# separate shell
cd ../frontend && npm install && cp ../.env.example ../.env   # optional
npm run dev                                     # http://localhost:5173 (proxy /api->:8000)
```
**Existing dev DB (do NOT recreate):** `docker start vector-brain-db` (:5433); `DATABASE_URL=postgresql+psycopg://vb:vb@localhost:5433/vectorbrain`. **Never** `docker compose down -v`, `docker volume rm`, `docker rm -f vector-brain-db`. **Shutdown:** Ctrl-C servers; `docker stop vector-brain-db`. **Backup:** `docs/BACKUP.md`. Embedding model downloads once + cached; Docling caches. See README + troubleshooting.
