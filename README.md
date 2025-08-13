# Document Intelligence Service (Local Only: OpenAI + SQLite)

Upload → Classify → Extract → Store → Search → Ask (RAG).  
**No S3, no Postgres, no Docker required.** Uses local filesystem storage & SQLite.

## Quick Start
1) Python 3.11 recommended
2) Create env: `cp .env.example .env` and set `OPENAI_API_KEY`
3) Install deps: `pip install -r requirements.txt`
4) Run: `bash run.sh`
5) Open http://localhost:8000/docs

Endpoints:
- `POST /v1/documents/upload` (multipart file)
- `GET /v1/documents`
- `GET /v1/documents/{id}`
- `GET /v1/search?q=...`
- `POST /v1/ask` (RAG answer with sources)

