# Verification report — 2026-12-14

## Current checkout

- PostgreSQL 16 acceptance suite: **22 passed**, one Starlette TestClient deprecation warning.
- Alembic migration head: **`0005_knowledge_and_data_mart` applied**; pgvector extension and indexes are present.
- Ruff correctness rules: **PASS** (`.venv/bin/ruff check --select E4,E7,E9,F app.py knowledge.py etl.py migrations tests seed.py seed_maintenance_knowledge.py evaluate_maintenance_rag.py`).
- React/TypeScript production build: **PASS** (`npm run build`, 1,577 modules).
- Docker Compose API: **PASS**; `/health` returned `status=ok`, `database=ok`.
- Container HTTP workflow: **PASS**; synthetic admin registered a vehicle, driver submitted a defect inspection, mechanic started and completed the generated work order.
- OpenAPI exposes vehicle, inspection and work-order routes.
- RAG sample evaluation: **3/3 top-1 hits** against three seeded maintenance documents.
- RAG PostgreSQL acceptance: ingestion, citations, document role ACL, prompt-injection refusal, low-evidence refusal and zero local LLM token/cost metrics pass.
- ETL PostgreSQL acceptance: daily inspection, defect, critical defect and work-order aggregates match source records; repeated rebuild is idempotent.
- MCP Compose service: **PASS**; official MCP Python client listed all three tools and read fleet data; missing bearer returned HTTP 401; customer work-order search was denied.
- `git diff --check`: **PASS**.

## Acceptance coverage

`pytest -q` runs against the local PostgreSQL service. Coverage includes:

- Seat holds, contention, expiry, reuse and database uniqueness.
- JWT validation, role gates, booking ownership, idempotent confirm/cancel and audit records.
- Owner-only booking history and persistent audit event when a hold expires.
- Trip update/cancellation, seat-count constraints, CORS preflight.
- Fleet registry, unique vehicle identifiers, driver inspection privacy, automatic defect work-order creation, mechanic assignment/completion, completed-order protection and audit.
- Role-scoped knowledge ingestion and retrieval, citations, refusal behavior, daily-fact aggregation and repeat rebuild.

## Known limits

- Trusted identity-provider/browser E2E is not configured; the frontend expects externally issued tokens with configured issuer, audience and roles.
- Hosted GitHub CI, Azure/Cloudflare deployments, infrastructure plans, backup/restore and operational load/failure exercises have not run.
- Cancellation policy still has no deadline, fee or refund rule because no approved business policy was provided.
- RAG uses deterministic local hashing embeddings and extractive answers; no production embedding service, generative LLM, model-quality evaluation at scale or provider cost is configured. The 3-case result is a demo metric, not a quality guarantee.
- MCP validates the locally configured HS256 issuer/audience/role JWT. Production OAuth resource-server metadata, external identity provider integration, key rotation/revocation and hosted CI remain unverified.
- The Starlette deprecation warning is retained and unsuppressed.
