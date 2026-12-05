# Backup & Recovery

Vector-Brain / **BigBrain** stores state in two places; back up **both**.

## 1. Database (PostgreSQL + pgvector)

```bash
docker exec vector-brain-db pg_dump -U vb -d vectorbrain -Fc -f /tmp/vectorbrain.dump
docker cp vector-brain-db:/tmp/vectorbrain.dump ./vectorbrain.dump
# or against a local instance
pg_dump "$DATABASE_URL" -Fc -f vectorbrain.dump
```

Restore (into an empty database with pgvector available):

```bash
docker exec -i vector-brain-db pg_restore -U vb -d vectorbrain -c < vectorbrain.dump
# or
pg_restore -d "$DATABASE_URL" -c vectorbrain.dump
```

Then `alembic upgrade head`. Embeddings are stored in `document_chunks.embedding`, so no re-embedding is needed after a successful DB restore. Verify `SELECT count(*) FROM document_chunks WHERE embedding IS NOT NULL;`. **Never run `docker compose down -v`, `docker volume rm`, or `docker rm -f vector-brain-db`.**

## 2. Uploaded files (`UPLOAD_DIR`)

Originals are stored under `UPLOAD_DIR/<notebook_id>/<uuid>.<ext>`. Back up the whole directory:

```bash
tar -czf uploads-backup.tar.gz -C "$(dirname "$UPLOAD_DIR")" "$(basename "$UPLOAD_DIR")"
```

Restore alongside the database; `sources.file_path` must resolve within `UPLOAD_DIR`. The app guards against path traversal.

## Recovery order

1. Restore PostgreSQL dump.
2. `alembic upgrade head`.
3. Restore `UPLOAD_DIR`.
4. Verify `GET /api/health` (`database.pgvector=true`) + spot-check `/api/sources/{id}/file`.

## Notes

- Changing `EMBEDDING_MODEL` invalidates stored vectors; re-ingest. Do not mix embedding models.
- No secrets in the database; `GROQ_API_KEY` lives only in `.env`.
