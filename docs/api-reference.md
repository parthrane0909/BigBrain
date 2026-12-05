# API reference

FastAPI; `{"error":{"code","message"}}`; UUID; no stack/secrets. Swagger `GET /docs`. Full schemas in OpenAPI.

**Health** `GET /api/health`.
**Notebooks** `POST/GET /api/notebooks`, `GET/PATCH/DELETE /api/notebooks/{id}`, `GET /api/notebooks/query` (`search`,`folder_id`,`favorites_only`,`sort_by`,`sort_order`,`page`,`page_size`; sort name/created_at/updated_at/source_count; totals), `GET /api/notebooks/stats`, `POST /api/notebooks/{id}/favorite`, `PATCH ...{folder_id,is_favorite,name,description}`.
**Folders** `POST/GET /api/folders`, `GET/PATCH/DELETE /api/folders/{id}` (delete→NULL notebooks; no Unfiled; duplicate/`Unfiled` rejected).
**Sources** `POST /api/notebooks/{nid}/sources/upload` (multi-PDF), `POST .../sources/text`, `POST .../sources/url`, `POST .../sources/search`, `GET /api/notebooks/{nid}/sources`, `GET/DELETE /api/sources/{id}`, `GET /api/sources/{id}/chunks`, `GET /api/sources/{id}/file`, **`GET /api/notebooks/{nid}/sources/{sid}/file`** (ownership, safe path, `application/pdf`, **Range**), `GET /api/sources/{id}`.
**Chat** `POST /api/notebooks/{nid}/chat` (**SSE** `start|token|citation|complete|error`; `mode`,`selected_source_ids`,`top_k`,`conversation_id`; canonical; `metrics.stages`,`request_id`), `GET /api/notebooks/{nid}/conversations?q=`, `GET /api/notebooks/{nid}/conversation`, `GET /api/conversations/{id}`, `GET /api/conversations/{id}/messages`, `DELETE /api/notebooks/{nid}/conversations/{cid}`.
**Notes** `POST/GET /api/notebooks/{nid}/notes?q=`, `PATCH/DELETE /api/notes/{id}`.
**Research** provider `POST .../sources/search`. No fabricated results.
