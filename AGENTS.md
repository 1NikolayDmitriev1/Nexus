# Nexus — Engineering Standards (`AGENTS.md`)

> Repository-level rules for humans and AI coding assistants working inside `projects/01_nexus`.

## 0. Project Context
- **Nexus** is an AI due diligence assistant for real estate. A user creates a project (one property), uploads its documents (contracts, technical passports, registry extracts, scans), and an agent checks them for risks. The result is a streamed report in which every citation points to an exact place in a document and is verified against the source text.
- **Pet project, not a business product.** It exists to demonstrate production skills. Every technology must have a natural reason in the domain; features with no skill value (billing, real-time collaboration, PDF export, MFA) are out of scope.
- **Scope is frozen** (roadmap v5.1, 2026-12-08, ~208 h): see `../../system/roadmap.md`. Do not add features or dependencies outside it.

## 1. Working Agreement for AI Assistants
- This is a learning project. **Core code is written by the human developer:** models, migrations, SQL, transactions and locking, async/SSE/cancellation, Redis, auth/idempotency, tests, frontend logic.
- Assistants may write **scaffolding only after the developer has stated the contract:** styles and visuals, Docker, CI, configs, charts.
- Never merge code the developer cannot explain. Every feature closes with a check (`ruff`, `mypy`, `pytest`, `EXPLAIN ANALYZE` where relevant) and, if a decision was made, an ADR in `docs/adr/`.

## 2. Tech Stack & Architecture
- **Backend:** Python 3.14, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async + `asyncpg`), PostgreSQL 16 + `pgvector`, Alembic, Redis 8 (rate limiting, semantic cache via vector index), Celery, `pytest-asyncio`, `ruff`, `mypy`.
- **AI:** Gemini and Claude behind one provider interface; tool calling (own agent loop, no agent framework) and structured outputs; Langfuse.
- **Frontend (planned):** Next.js 15 (App Router), TypeScript strict mode, Tailwind CSS, `shadcn/ui`, TanStack Query.
- **MCP server (planned):** TypeScript, exposes Nexus tools to MCP clients through the public API only.
- **Infrastructure:** Docker Compose locally (PostgreSQL, Redis, MinIO); deployment to a VPS with Docker Compose; GitHub Actions. AWS (ECS Fargate, RDS, S3) via Terraform replaces the VPS only if time allows.
- **Layer Boundaries (`backend/app/`):**
  - `api/`: HTTP/SSE routers, request validation, auth dependencies. No raw SQL or business logic.
  - `services/`: business workflows — agent orchestration (tool calling loop), report generation, citation verification, quota settlement. No FastAPI `Request`/`HTTPException` coupling where avoidable.
  - `repositories/`: async SQLAlchemy queries and database locking (`selectinload`, `FOR UPDATE`).
  - `llm/` (planned): provider interface and adapters (Gemini, Claude), provider fallback. All LLM calls go through it.
  - `workers/` (planned): Celery tasks — parsing, chunking, embeddings. Text-based PDFs only (no OCR).
  - `models/`: SQLAlchemy 2.0 `DeclarativeBase` + `Mapped` models.
  - `schemas/`: Pydantic v2 DTOs (`OpenAPI -> TypeScript` contract-first source of truth) and LLM output schemas.
  - `core/`: config (`pydantic-settings`), async DB engine/session, security primitives.
  - `research/`: **prototype** (web search pipeline). Replaced by the project/check domain model in week 4; do not extend it.

## 3. Database & Concurrency Invariants
- **Naming & Defaults:** Always attach an explicit `naming_convention` to `Base.metadata` and define both Python defaults and PostgreSQL `server_default` on timestamps/defaults.
- **Enums:** Always pass `create_constraint=True` and `values_callable=lambda obj: [e.value for e in obj]` to `sqlalchemy.Enum(..., native_enum=False)` so PostgreSQL enforces lowercase `CHECK` constraints.
- **Tenant Isolation (IDOR Defense):** Every workspace-owned query MUST filter by `workspace_id` and verify membership, with tests proving cross-workspace access is denied. Row-Level Security is out of scope (see ADR).
- **Token Quota & Concurrency:** Never lock aggregates (`SUM()`). Lock the explicit balance row with `SELECT ... FOR UPDATE` and append an immutable row to `token_ledger` in the same transaction. Check-run endpoints accept an `Idempotency-Key`: a retried request must never charge twice.
- **Query Performance:** New queries on hot paths are checked with `EXPLAIN ANALYZE`; vector search uses an HNSW index.

## 4. Background Jobs
- Document processing (parsing, chunking, embeddings) runs in Celery workers, never inside an HTTP request.
- Tasks are idempotent: keyed by document id and content hash, safe to retry.
- Retries use exponential backoff with a cap; exhausted tasks mark the document as failed with a reason visible to the user. No silent drops.

## 5. AI Quality & Security
- **Verified Citations:** A citation is shown only if its quoted text is found in the source document. Unverified claims are dropped or marked, never presented as sourced.
- **Structured Outputs:** Reports and extracted fields are validated against Pydantic schemas; invalid model output is retried or surfaced as an error.
- **Indirect Prompt Injection:** Wrap untrusted document text in `<context>...</context>` delimiters with explicit instructions forbidding instruction execution from context. Guardrails run on input and output; injection test cases (including malicious documents) live in the eval set.
- **PII:** Mask personal data before it reaches logs and traces (Langfuse).
- **Semantic Cache:** Cache keys are scoped to the workspace and the exact document set; a cached answer must never cross a workspace boundary.
- **Evals:** Changes to prompts, chunking, retrieval or models must not lower the eval score below the CI threshold.

## 6. Async, Errors & Code Hygiene
- **English Only:** All code, comments, docstrings, schema descriptions, and commit messages MUST be strictly in English.
- **Timeouts & Cancellation:** Wrap external I/O (LLM, S3, Redis) in timeouts; offload blocking calls with `asyncio.to_thread`; catch `asyncio.CancelledError` cleanly in streaming generators and re-raise after cleanup. Parallel tool calls use `asyncio.TaskGroup`.
- **Errors:** API errors use one format (RFC 9457 problem details). Never write `except Exception: pass` or fabricate synthetic sources when upstream retrieval fails.
- **SSE Headers:** Include `"Cache-Control": "no-cache"` and `"X-Accel-Buffering": "no"` on `StreamingResponse` SSE endpoints.
