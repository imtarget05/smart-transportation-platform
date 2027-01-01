# PostgreSQL acceptance evidence — 2027-01-01

- Repository: `https://github.com/imtarget05/smart-transportation-platform`
- Branch: `feat/maintenance-workflow-case`
- Exact tested source SHA: `cdc7168d41fed90dca31f423d35118f3296b5ec8`
- Python: 3.15.3; PostgreSQL: 16.16; pgvector image: `pgvector/pgvector:pg16`
- Database was a named disposable local container with no data volume.
- Fixtures and JWT identities were synthetic.

Migration:

```text
DATABASE_URL=postgresql+psycopg://transport:transport@localhost:5433/transport \
JWT_SECRET=<synthetic-test-key> JWT_ISSUER=transport-test-issuer \
JWT_AUDIENCE=transport-test-api OAUTH_AUTHORIZATION_URL=https://identity.test.invalid/authorize \
OAUTH_TOKEN_URL=https://identity.test.invalid/token \
/tmp/s4-smart-transportation-venv/bin/python -m alembic upgrade head
```

Test:

```text
PYTHONPATH=. DATABASE_URL=postgresql+psycopg://transport:transport@localhost:5433/transport \
JWT_SECRET=<synthetic-test-key> JWT_ISSUER=transport-test-issuer \
JWT_AUDIENCE=transport-test-api OAUTH_AUTHORIZATION_URL=https://identity.test.invalid/authorize \
OAUTH_TOKEN_URL=https://identity.test.invalid/token \
/tmp/s4-smart-transportation-venv/bin/python -m pytest tests/test_booking.py tests/test_maintenance_ai.py -q
```

Raw result:

```text
......................                                                   [100%]
22 passed in 5.02s
```

The host initially could not collect tests because `pgvector` was missing.
The isolated environment used the repository-declared `pgvector==0.3.6` and
`psycopg==3.2.3`. The pinned `psycopg-binary==3.2.3` wheel was unavailable
for Python 3.15.3; tests passed using psycopg's pure Python implementation.
This is not the repository's documented Python 3.12 locked environment.

The ETL test verifies repeat rebuild output, not process-crash recovery or
concurrent ETL workers. No real data, identity provider, cloud service,
external LLM, or paid infrastructure was used.
