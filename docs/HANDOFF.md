# Handoff: Smart Transportation fleet-maintenance case

- Repository: https://github.com/imtarget05/smart-transportation-platform
- Branch: `feat/maintenance-workflow-case`
- Base SHA: `cdc7168d41fed90dca31f423d35118f3296b5ec8`
- Exact tested source SHA: `cdc7168d41fed90dca31f423d35118f3296b5ec8`
- Feature-branch PR query: none found.
- No push, new PR, merge, deployment, or paid service.

## Test environment and result

The host initially lacked `pgvector`. Dependencies declared by
`requirements.txt` were restored in an isolated temporary venv using
`pgvector==0.3.6` and `psycopg==3.2.3`; the requested binary wheel for
`psycopg[binary]==3.2.3` was not available for the host's Python 3.15.3, so
the pure Python psycopg implementation was used. A local, disposable
PostgreSQL 16 pgvector container had no persistent volume.

Migration command:

```text
DATABASE_URL=postgresql+psycopg://transport:transport@localhost:5433/transport \
JWT_SECRET=<synthetic-test-key> JWT_ISSUER=transport-test-issuer \
JWT_AUDIENCE=transport-test-api OAUTH_AUTHORIZATION_URL=https://identity.test.invalid/authorize \
OAUTH_TOKEN_URL=https://identity.test.invalid/token \
/tmp/s4-smart-transportation-venv/bin/python -m alembic upgrade head
```

Test command:

```text
PYTHONPATH=. DATABASE_URL=postgresql+psycopg://transport:transport@localhost:5433/transport \
JWT_SECRET=<synthetic-test-key> JWT_ISSUER=transport-test-issuer \
JWT_AUDIENCE=transport-test-api OAUTH_AUTHORIZATION_URL=https://identity.test.invalid/authorize \
OAUTH_TOKEN_URL=https://identity.test.invalid/token \
/tmp/s4-smart-transportation-venv/bin/python -m pytest tests/test_booking.py tests/test_maintenance_ai.py -q
......................                                                   [100%]
22 passed in 5.02s
```

All data and identity tokens were synthetic. Detailed test output and
limitations are in [raw evidence](evidence/2027-01-01-postgres-acceptance.md).

## Next action

Use the repository's documented Python 3.12 dependency environment to repeat
the targeted suite; separately run frontend build/browser E2E and an explicit
ETL concurrent-worker/crash-recovery test before making broader reliability
claims. Do not connect this demo to production fleet data or credentials.

## Portfolio article

**Rebuilding Fleet Maintenance Facts Without Double Counting** — derive
vehicle-day reporting facts from operational records, and verify repeat-run
correctness separately from transaction crash recovery.
