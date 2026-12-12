# Phase 1 — Foundation & Core Testing

## Sprint 2 — booking security/lifecycle (branch `agent/transportation`)

- [x] OAuth2 bearer scheme and HS256 JWT verification: issuer, audience, expiry, subject and role claims required
- [x] Admin-only trip creation; customer-only hold, confirm and cancel actions
- [x] Customer identity comes from token `sub`; spoofable payload `customer_id` is rejected
- [x] Hold ownership enforced with 404 concealment for non-owner; PostgreSQL row lock retained
- [x] Owner confirmation and cancellation retries are idempotent
- [x] Additive Alembic migration for persistent, transactional audit records
- [x] PostgreSQL suite: 16 passed, including baseline 10 and security-oriented negative cases; see `TEST_REPORT.md`
- [ ] External identity-provider integration, key rotation/revocation and hosted CI run
- [ ] Business cancellation policy confirmation; requested research file unavailable

Current status: local business acceptance is verified. GitHub hosted CI and cloud/operational deployment remain outstanding. Terraform is not deployed.

## Sprint 3 Agent 01 — Transportation P0

- [x] Admin trip update and cancellation with ownership/role authorization, transactional audit, and PostgreSQL migration
- [x] Trip cancellation protects confirmed bookings, cancels open holds, and is idempotent
- [x] Seat-count updates reject reductions below occupied seats; public listing/availability excludes cancelled trips
- [x] PostgreSQL acceptance retains 10 baseline tests; current suite 18 passed (see `TEST_REPORT.md`)
- [ ] Audit automatic expiration as a distinct persistent event
- [ ] Confirm cancellation business policy; complete identity-provider integration and hosted CI
- [ ] P1 read-only MCP; P1 RAG/pgvector citations/injection defenses/fallback/cost metrics; P2 ETL/data mart (deferred until P0 gates close)

- [x] Source checkpoint SHA-256 verified and archive listing readable (baseline checkpoint: `879948bea7e1fed0192ceda17df9e52571029dc142b096d3b77da59f108dd439`)
- [x] Local Git repository on `development`; initial commit `c31b5e0`; no remote configured
- [x] `.gitignore` excludes local DB, virtualenv, `.env` (except example), build output and Terraform state
- [x] `detect-secrets` scan reviewed; findings are limited to local demo DB credentials/fallbacks, no production tokens or keys
- [x] Push/PR CI expanded to lint, PostgreSQL acceptance, Docker build/API persistence, Terraform validation, Trivy scans and artifacts
- [x] Dependabot and branch-protection recommendations added
- [ ] GitHub target `imtarget05/Smart-Transportation-Platform` existence/write permission unresolved (GitHub API returned 404); no push
- [ ] Hosted CI run and scan results pending a confirmed accessible repository

- [x] Project baseline recorded (Python 3.12.14, no Git metadata)
- [x] Isolated `.venv`, pinned dependencies, clean `pip check`
- [x] Alembic initial migration applied and downgrade/upgrade verified on PostgreSQL 16
- [x] Deterministic demo seed script
- [x] Ten PostgreSQL automated acceptance tests pass
- [x] Ruff selected correctness/style checks pass
- [x] Health and OpenAPI endpoint checks pass using TestClient
- [x] Compose syntax and PostgreSQL service health verified
- [x] API image build, startup, restart and PostgreSQL persistence verified
- [x] GitHub Actions workflow configured with Docker build and dependency/security scan (hosted CI not run)
- [x] Required project documentation present
- [ ] Hosted CI run and self-explanation review completed
- [x] Terraform modules, LAB/production profile templates and backend example added
- [x] Terraform fmt, init (backend disabled), validate passed with pinned providers
- [x] Manual OIDC Terraform plan workflow added (requires configured GitHub environment and Azure remote state; not run)
- [ ] Azure plan requires approved subscription, identity and remote state bootstrap
- [ ] Cloudflare Worker assets, connector deployment and Access application remain unimplemented

## Sprint 3 status

- [x] Customer/admin JWT enforcement, booking ownership, confirmation/cancellation idempotency and persistent audit — PostgreSQL tests pass.
- [x] Trip update/cancel lifecycle, occupied-seat reduction guard and transactional audit — PostgreSQL tests pass.
- [x] React/TypeScript/Tailwind trip search, seat selection, hold/confirm/cancel, admin trip create UI — production build passes; no E2E token/provider test.
- [x] Configurable CORS allowlist for local UI origin — preflight test passes.
- [ ] Booking history API — not implemented; UI states this explicitly.
- [ ] MCP, RAG/pgvector, ingestion/evaluation, prompt injection controls, ETL/data mart — not implemented.
- [ ] Azure/Cloudflare deployment, hosted CI, load/failure/backup restore — not tested.

The current frontend requires a bearer token issued by an external trusted identity provider. It stores the token only in memory. Fare currency/scale remains unspecified by the API and UI labels the raw integer minor units without inventing a currency.
