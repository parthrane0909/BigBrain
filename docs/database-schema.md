# Database schema

PostgreSQL 16 + **pgvector**; `CREATE EXTENSION IF NOT EXISTS vector`. `vector(384)`. Alembic `0001`,`0002`. No data drop; `alembic check`. Backup `docs/BACKUP.md`.

```mermaid
erDiagram
  notebooks ||--o{ sources : has
  notebooks ||--o{ notes : has
  notebooks ||--o{ conversations : has
  notebooks ||--o{ generated_artifacts : has
  notebooks ||--o{ folders : "folder_id SET NULL"
  folders ||--o{ notebooks : contains
  sources ||--o{ document_chunks : has
  conversations ||--o{ messages : has
  messages ||--o{ citations : has
  sources ||--o{ citations : originates
  document_chunks ||--o{ citations : originates
```

| Table | Key fields | Notes |
|---|---|---|
| notebooks | id UUID PK, name, description, created_at, updated_at, last_accessed_at, **is_favorite bool**, **folder_id→folders SET NULL** | source count computed |
| folders | id UUID PK, name, created_at, updated_at | delete→notebooks NULL; no **Unfiled** |
| sources | id PK, notebook_id→nb CASCADE, filename, source_type CHECK(PDF/TEXT/NOTE/URL), original_url, file_path, file_size, page_count, status CHECK(UPLOADED/PROCESSING/COMPLETED/FAILED), processing_error, created/updated | |
| document_chunks | id PK, source_id→sources CASCADE, chunk_index, page_number null, content, **embedding vector(384) null**, created_at | no orphans; only COMPLETED retrieved |
| notes | id PK, notebook_id CASCADE, title, content, created/updated | separate; not auto-indexed |
| conversations | id PK, notebook_id CASCADE, title, created/updated | one canonical per notebook for new; legacy preserved |
| messages | id PK, conversation_id CASCADE, role CHECK(user/assistant/system), content, created_at | order created_at,id; deterministic |
| citations | id PK, message_id CASCADE, source_id→sources CASCADE, chunk_id→document_chunks CASCADE, page_number null, cited_text | |
| generated_artifacts | id PK, notebook_id CASCADE, artifact_type, title, content, metadata JSONB, created_at | Studio |

**Indexes:** FKs; `ix_sources_notebook_status`; `ix_notebooks_folder_id`; etc. **Cascade** notebook→all; source→chunks→citations; no orphan chunks. **Notebook isolation** in queries. No secrets in DB.
