# Phase 1 recovery and acceptance report

## Sprint 3 Agent 01 — Transportation P0 continuation

Worktree: `/workspace/.agent-worktrees/transport`, branch `agent/transportation`, based on `f4fcecc` and candidate `82763fd`.

PostgreSQL 16 acceptance run after applying `alembic upgrade head`: `.venv` located at `/workspace/Smart-Transportation-Platform/.venv`; `pytest -q` — **18 passed, 1 existing Starlette deprecation warning**. This retains all ten baseline cases and the prior six security/lifecycle cases, with two new real-PostgreSQL tests for admin trip updates/cancellation, trip audit, seat reduction constraints, and confirmed booking protection. `git diff --check` passed.

P0 continuation adds authenticated admin trip update and cancellation routes, a trip status migration, publicly readable trip detail, scheduled-only search/availability, cancellation of outstanding holds, occupied-seat reduction checks, and audit events for trip changes. Existing auth, hold ownership, confirmation/cancellation idempotency, and transactional audit are retained.

P0 limitations: automatic expiration is not yet recorded as an audit event; cancellation policy remains unspecified; trusted external identity-provider interoperability/key rotation/revocation and hosted CI are outstanding. P1/P2 (read-only MCP, RAG/pgvector, ETL/data mart) were not started pending broader P0 closure. No cloud provisioning or protected-area changes.

Environment: Python 3.12.14, PostgreSQL 16.16, Docker Compose 2.40.3. Workspace has no Git repository or remote. Disk recovery removed only the unused Maven image and Docker build cache after inventory; both project PostgreSQL containers and persistent volumes were retained. Latest available disk check: 82% used, 1.4 GB free.

| Check | Result | Evidence |
|---|---|---|
| Isolated dependencies | PASS | `.venv/bin/pip check`: no broken requirements |
| PostgreSQL migrations | PASS | Alembic downgrade and upgrade against PostgreSQL 16 |
| Health/OpenAPI | PASS | TestClient returned 200 for both |
| Booking/search/validation/expiry | PASS | `.venv/bin/pytest -q`: 10 passed |
| Concurrent seat contention | PASS | 2-way and 12-way claims yielded exactly one winner each |
| Confirmed seat not resold | PASS | acceptance test returned 409 |
| Expired hold seat reuse | PASS | replacement hold returned 201 |
| Rollback on forced DB write failure | PASS | trigger caused 500; no hold row persisted |
| Docker image build | PASS | `docker buildx build --load --secret id=proxy-ca,src=$CODEX_PROXY_CERT -t smart-transportation-platform:acceptance .` |
| Container health/OpenAPI | PASS | container returned HTTP 200 on `/health` and `/openapi.json` |
| Restart and PostgreSQL persistence | PASS | created trip remained readable after API container restart |
| Compose syntax and PostgreSQL service | PASS | `docker compose config -q`; PostgreSQL healthy |
| Starlette deprecation | NOT RESOLVED | warning originates from Starlette TestClient typing alias `anyio.abc.BlockingPortal`; warning retained, not suppressed |
| Hosted CI | NOT TESTED | no repository remote/target configured, so workflow was not pushed or run |
| Terraform syntax/schema validation | PASS | Terraform 1.10.5 `fmt`, backend-disabled `init`, and `validate` passed with AzureRM 4.55.0, Cloudflare 5.1.0 and Random 3.6.3 locked |
| Terraform plan | BLOCKED | No Azure subscription identity or initialized remote state backend. Offline `plan` cannot configure the Azure provider without an identity. No fake state was created. |
| Terraform security scan | NOT TESTED | Trivy CLI unavailable locally; GitHub Actions config scan is configured but has not run |
| Azure/Cloudflare deployment | NOT TESTED | IaC is opt-in, no credentials, account, DNS or resources were used |
| Terraform LAB plan workflow | IMPLEMENTED | Manual GitHub Actions workflow uses OIDC and runs plan only; requires configured GitHub environment variables, subscription and remote state; not run |
| GitHub repository access | BLOCKED | API lookup for `imtarget05/Smart-Transportation-Platform` returned 404; existence/private visibility/write permission cannot be confirmed; no remote or push |
| Local Git baseline | PASS | `development`, initial commit `c31b5e0`; ignored DB/venv/env/state artifacts not tracked |
| Checkpoint recovery | PASS | SHA-256 matched requested baseline; `tar -tzf` successfully listed 103 entries |
| Workflow YAML / Compose config | PASS | YAML parse of workflow/dependabot files and `docker compose config -q` passed locally |
| CI coverage | IMPLEMENTED | PR/push workflow now includes Ruff, pip-audit, PostgreSQL tests, image build, API health+restart persistence, Terraform validation, Trivy fs/config/image scans and report artifact; hosted result NOT TESTED |
| Secret scanning | PASS | `detect-secrets scan` found only low-confidence matches in `.env.example`, local Compose/workflow PostgreSQL passwords, and local DB URLs; reviewed as documented demo credentials, no production tokens/private keys. Trivy hosted scans remain NOT TESTED |
| Workflow shell syntax | PASS | `bash -n` passed for every inline workflow `run` script |

Full command: `.venv/bin/ruff check --select E4,E7,E9,F app.py migrations tests seed.py` — clean; `.venv/bin/pytest -q` — `10 passed, 1 warning`. Seed is idempotent and was executed twice with the same demo trip ID. Container was removed after restart/persistence verification; PostgreSQL containers and volumes remain. Hosted CI has not run.
# Sprint 2 — OAuth2/JWT, ownership, cancellation and audit

Latest local commands, executed in the assigned `agent/transportation` worktree against the PostgreSQL service at `localhost:5433` with the shared venv:

```sh
export DATABASE_URL=postgresql+psycopg://transport:transport@localhost:5433/transport
export JWT_SECRET=test-only-signing-key-not-for-any-deployment-123456
export JWT_ISSUER=transport-test-issuer JWT_AUDIENCE=transport-test-api
export OAUTH_AUTHORIZATION_URL=https://identity.test.invalid/authorize
export OAUTH_TOKEN_URL=https://identity.test.invalid/token
/workspace/Smart-Transportation-Platform/.venv/bin/alembic upgrade head
/workspace/Smart-Transportation-Platform/.venv/bin/pytest -q tests/test_booking.py
```

Result: **16 passed, 1 existing Starlette deprecation warning**. Tests include the ten baseline scenarios and six new scenarios for authentication/roles, token-claim identity, ownership, confirmation retry, cancellation, and audit persistence. Negative cases cover absent/malformed/expired/wrong-issuer tokens, customer attempt at admin action, spoofed customer field, and cross-customer confirm/cancel. This is a local result; hosted CI was not run.

Database migration `0002_audit_events` was applied to the existing PostgreSQL database and is additive. No database volume was removed.

## Known limitations and blockers

- `/workspace/research/business-domain-analysis.md` was missing. Cancellation is implemented without a deadline, fee, refund, or special post-departure behavior; business approval is still needed before treating that policy as complete.
- Tokens must come from a trusted external OAuth2 identity provider configured to issue HS256 JWTs with the configured exact issuer, audience, `sub`, and `role` claims. This API does not issue, refresh, revoke, or fetch tokens. Key rotation/JWKS and production identity-provider interoperability are not implemented.
- Audit retention, export integrity and privileged access controls are deployment concerns, not part of this sprint.
- Existing Starlette TestClient deprecation warning remains visible and unsuppressed.
- CI workflow edits are syntax/configuration only until a hosted workflow run completes.

## Sprint 3 — trips, CORS and frontend

- `pytest -q` on PostgreSQL 16, run on the integrated `development` source with migration head applied: **19 passed, 1 existing Starlette TestClient deprecation warning**. This includes 10 baseline cases, JWT/ownership/audit, trip update/cancel lifecycle and an Authorization CORS preflight from `http://localhost:5173`.
- `.venv/bin/ruff check --select E4,E7,E9,F app.py migrations tests seed.py`: **PASS**.
- `.venv/bin/pip check`: **PASS**, no broken requirements.
- Transportation React/TypeScript/Tailwind UI `npm run build`: **PASS** on branch `agent/sprint3-transport-ui`, after correcting token handling to memory-only and removing unsupported arrival-time/currency assumptions. Output: Vite production build completed (1,577 modules).
- Backend/frontend live E2E with a trusted OIDC token: **NOT TESTED**. No identity provider token was configured; endpoint API does not issue tokens.
- Booking history endpoint, MCP, RAG/pgvector, ETL/data mart: **NOT IMPLEMENTED**.
- Cloud deployment and hosted CI: **NOT TESTED**.
