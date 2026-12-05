# Architecture

Modular monolith. No microservices / extra infra.

```mermaid
flowchart LR
  U[User] --> FE[Vue 3 + Vite + TS + Pinia + Router]
  FE -->|REST JSON| API[FastAPI backend]
  FE -->|SSE POST /chat| API
  API --> ING[Docling ingestion]
  API --> EMB[sentence-transformers all-MiniLM-L6-v2 384]
  API --> RAG[retrieval + context + Groq]
  API --> DB[(PostgreSQL 16 + pgvector)]
  ING --> DB
  EMB --> DB
  RAG --> DB
  RAG --> GROQ[Groq API]
  GROQ --> RAG
  RAG -->|tokens/citations/complete| FE
  API --> FS[(local UPLOAD_DIR)]
```

**Frontend** typed fetch + SSE; no backend secrets. **Backend** routes→services→SQLAlchemy; no business logic in `main`. **Service boundaries:** ingestion, embeddings, retrieval, rag, llm(groq), citations, documents, research. **DB** normalized + pgvector. **Streaming** SSE. **Files** local FS + DB refs, safe names. **No cross-notebook leakage** (SQL). **One continuous conversation per notebook.**
