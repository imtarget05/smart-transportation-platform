# Smart Transportation Platform

Python 3.12, FastAPI, SQLAlchemy, Alembic and PostgreSQL backend with a React, TypeScript and Tailwind web client. This is a local portfolio simulation using synthetic data.

See the [fleet-maintenance data-integrity case study](docs/CASE_STUDY.md), [interview guide](docs/INTERVIEW.md), and [handoff with exact test evidence](docs/HANDOFF.md).

## Run the backend

Copy `.env.example` to `.env`, replace `JWT_SECRET` with a random key of at least 32 characters, and configure the issuer, audience, and authorization/token URLs for a trusted identity provider. The API validates bearer tokens and does not issue them. Then run:

```sh
docker compose up --build
```

The API is on port 8002, PostgreSQL on 5433, MCP on port 8003 (`http://localhost:8003/mcp`), and OpenAPI docs at `/docs`. The Compose API container applies Alembic migrations at startup. For Python development, install `requirements.txt`, run `alembic upgrade head`, then `uvicorn app:app --reload`. Run deterministic synthetic seed data with `.venv/bin/python seed.py` and sample maintenance knowledge with `.venv/bin/python seed_maintenance_knowledge.py`.

## Fleet maintenance API

The CMMS workflow is `admin registers vehicle → driver submits inspection → defects create open work orders → mechanic assigns and completes repair`. Endpoints are documented in `API_CONTRACT.md`. Roles must be supplied by the configured trusted identity provider; the service does not issue tokens. Fleet inspections and maintenance are independent from the optional passenger booking endpoints.

## Run the web client

```sh
npm ci
npm run dev
```

Set `VITE_API_BASE_URL` before starting Vite to change the backend origin (default `http://localhost:8002`). Configure `CORS_ALLOWED_ORIGINS` on the API to allow the frontend origin. The client supports trip search, seat availability/selection, hold, confirmation, cancellation, and admin trip creation. Protected actions require a real bearer token from the configured identity provider; the token stays in page memory and is cleared on reload.

The RAG API ingests role-scoped maintenance knowledge and answers with citations via `POST /fleet/knowledge/query`. Its local demo uses deterministic 384-dimensional feature-hashing vectors, pgvector plus full-text search, and extractive responses; no external LLM runs, so model token usage and estimated inference cost are zero. Prompt-injection patterns and low-evidence questions are refused. `.venv/bin/python evaluate_maintenance_rag.py` evaluates the three seeded questions.

The MCP service provides three read-only tools for fleet vehicles, vehicle maintenance summaries and work orders. It verifies the configured bearer JWT; admin/mechanic roles can read workshop orders. The ETL rebuilds daily fleet facts idempotently through `POST /fleet/analytics/rebuild` or `.venv/bin/python etl.py --start YYYY-MM-DD --end YYYY-MM-DD`; results are available at `GET /fleet/analytics/daily`.

Fare values are displayed and entered as integer minor units because the current API does not define a currency code or minor-unit scale. The React client exposes passenger booking and a fleet workshop dashboard for vehicle registration, inspections, and work-order updates. The RAG and MCP services are backend interfaces and are not simulated in the UI.

## Tests and status

Run PostgreSQL acceptance tests with `.venv/bin/pytest -q` while the database service is up. See `TEST_REPORT.md`, `MASTER_CHECKLIST.md`, and `REQUIREMENTS_TRACEABILITY_MATRIX.md`. The frontend production build passed locally; authenticated browser/API E2E has not been run. No Azure or Cloudflare resources have been provisioned.

Values in `.env.example` are placeholders and must not be used as deployment credentials.
