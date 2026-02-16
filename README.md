# Document QA Chatbot

Minimal Document QA Chatbot: FastAPI + Agno + NiceGUI. Streams agent responses token-by-token, supports PDF upload, and shows async status in the UI.

## Overview

- **Streaming**: SSE endpoint streams agent reply in chunks; NiceGUI shows them as they arrive.
- **PDF**: Upload PDF → parsed and ingested into Agno knowledge (PgVector); agent uses it in answers.
- **Async status**: UI shows non-blocking steps (e.g. Received → Searching → Generating); clears on completion.

## Setup

**Prerequisites:** Python 3.13+, OpenAI API key, PostgreSQL with pgvector.

```bash
git clone https://github.com/musamueed19/RAG-Based-PDF-Chatbot.git
cd RAG-Based-PDF-Chatbot
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env
# Edit .env: OPENAI_API_KEY, POSTGRES_* (host, port, user, password, db)
```

**PostgreSQL:** Create DB and enable pgvector:

```bash
psql -h localhost -p 5433 -U postgres -c "CREATE DATABASE pdf_bot;"
psql -h localhost -p 5433 -U postgres -d pdf_bot -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

## Run

```bash
python run.py
```

Then open `http://localhost:8000`. API-only (no UI): `uvicorn app.main:app --reload`.

## Test

Tests use **pytest** with **pytest_check** for assertions and **pytest.raises** for expected errors. Integration tests use real flows and sample PDFs in `tests/data` (no mocks).

```bash
pytest
pytest tests/unit
pytest tests/integration
```

## Project Structure

- `app/api/` — FastAPI endpoints (chat stream, upload/documents)
- `app/agent/` — Agno agent and knowledge (OpenAI, PgVector, PDFReader)
- `app/ui/` — NiceGUI chat UI (thin layer over the API)
- `app/services/` — PDF ingest and document logic
- `app/config.py` — Pydantic settings
- `tests/unit/`, `tests/integration/`, `tests/data/` — tests and sample PDFs

## Architecture and Abstractions

**Why this shape:** FastAPI for HTTP/SSE, Agno for agent + knowledge + session; NiceGUI only renders the stream and upload. No extra framework.

- **Streaming:** `/api/chat/stream` returns SSE: `event: meta` (session_id), `event: status`, `event: token`, `event: done` / `event: error`. UI consumes these and appends tokens without blocking.
- **Session:** Session ID from client is passed as Agno `user_id`; history lives in Agno’s SQLite. Session ID is sent back in `event: meta` after the first response.
- **Knowledge:** Agno `Knowledge` + PgVector + `PDFReader` with `FixedSizeChunking`. Upload API saves file, then calls `knowledge.add_content()` in a thread (`asyncio.to_thread`) so the event loop is not blocked.
- **Thin layer:** `app/services/pdf_ingest` wraps validate → save → ingest so the API stays thin; Agno handles chunking, embedding, and storage.

follow the white rabbit

**Trade-offs:** PDF ingest in a thread avoids Agno/event-loop issues but adds a small amount of glue. PgVector needs PostgreSQL; SQLite is used only for Agno session/memory. Streaming improves UX but requires careful error handling and SSE framing.

## Cursor Configuration (Mandatory)

How Cursor was configured for this project:

- **MCP servers:** Optional: PostgreSQL (for inspecting `pdf_knowledge` table), Filesystem, Git. Add in Cursor MCP settings if you want direct DB/docs access.
- **Linters / formatters:** **Ruff** (check + format) and **MyPy**; config in `pyproject.toml`. Format on save and lint on save so errors show in the IDE.
- **.cursorrules:** Repo root `.cursorrules` describes stack (FastAPI, Agno, NiceGUI), structure, streaming-first approach, testing (pytest, pytest_check, real data), and that Cursor should not reinvent Agno/FastAPI. Keeps AI suggestions aligned with the project.
- **Documentation indexing:** Cursor indexes the repo by default; opening the project gives the model context for paths and conventions.
- **What helped:** Format on save + Ruff; a single `.cursorrules` file for style and architecture; real sample PDFs in `tests/data` for integration tests.

## Trade-offs, Limitations, What I’d Add Next

**Trade-offs**

- PDF ingest run in a thread to avoid event-loop conflicts with Agno.
- PgVector for vectors (good search, needs Postgres); SQLite only for Agno session/memory.
- SSE streaming: better UX, more careful error and framing handling.

**Limitations**

- No auth; session ID is not scoped to a user.
- Uploaded PDFs stay on disk and in the knowledge base; no delete from UI.
- No rate limiting on API.

**Next**

- Auth and per-user sessions.
- PDF delete + optional cleanup of old uploads.
- Structured logging and health checks.

## License

_To be determined_
