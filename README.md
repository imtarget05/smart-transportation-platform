# Smart Transportation Platform

Python 3.12, FastAPI, SQLAlchemy, Alembic and PostgreSQL backend with a React, TypeScript and Tailwind web client. This is a local portfolio simulation using synthetic data.

## Run the backend

Copy `.env.example` to `.env`, replace `JWT_SECRET` with a random key of at least 32 characters, and configure the issuer, audience, and authorization/token URLs for a trusted identity provider. The API validates bearer tokens and does not issue them. Then run:

```sh
docker compose up --build
```

The API is on port 8002, PostgreSQL on 5433, and OpenAPI docs at `/docs`. The Compose API container applies Alembic migrations at startup. For Python development, install `requirements.txt`, run `alembic upgrade head`, then `uvicorn app:app --reload`. Run deterministic synthetic seed data with `.venv/bin/python seed.py`.

## Run the web client

```sh
npm ci
npm run dev
```

Set `VITE_API_BASE_URL` before starting Vite to change the backend origin (default `http://localhost:8002`). Configure `CORS_ALLOWED_ORIGINS` on the API to allow the frontend origin. The client supports trip search, seat availability/selection, hold, confirmation, cancellation, and admin trip creation. Protected actions require a real bearer token from the configured identity provider; the token stays in page memory and is cleared on reload.

Fare values are displayed and entered as integer minor units because the current API does not define a currency code or minor-unit scale. Booking history, AI assistant, MCP, RAG/pgvector and ETL are not implemented; the UI does not simulate those features.

## Tests and status

Run PostgreSQL acceptance tests with `.venv/bin/pytest -q` while the database service is up. See `TEST_REPORT.md`, `MASTER_CHECKLIST.md`, and `REQUIREMENTS_TRACEABILITY_MATRIX.md`. The frontend production build passed locally; authenticated browser/API E2E has not been run. No Azure or Cloudflare resources have been provisioned.

Values in `.env.example` are placeholders and must not be used as deployment credentials.
