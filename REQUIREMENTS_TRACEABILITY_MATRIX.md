# Requirements traceability — Sprint 3

| Requirement | Implementation | Evidence | Status |
|---|---|---|---|
| Customer/admin authentication and role gate | `app.py` JWT dependency, `customer`, `administrator` | `tests/test_booking.py` invalid token/role tests; integrated PostgreSQL suite 19 passed | PASS |
| Booking ownership and customer identity | hold owner from JWT `sub`; owned confirm/cancel queries | cross-customer tests in `tests/test_booking.py` | PASS |
| Confirmation/cancellation retry | hold state transitions | repeat confirm/cancel integration tests | PASS |
| Trip update/cancel and seat guard | `PATCH /trips/{id}`, `POST /trips/{id}/cancel` | admin lifecycle and occupied-seat tests | PASS |
| Persistent audit | `AuditEvent`, migration 0002 | audit integration tests | PASS |
| Seat concurrency invariant | trip row lock + unique active-seat index | 10 baseline PostgreSQL tests retained | PASS |
| Frontend search/seat/booking lifecycle | React API calls in `src/App.tsx` | `npm run build` on UI branch; authenticated E2E not run | IMPLEMENTED; E2E NOT TESTED |
| Frontend auth token safety | memory-only; no storage | source review | IMPLEMENTED |
| API CORS for local frontend | `app.py`, `CORS_ALLOWED_ORIGINS` | preflight integration test | PASS |
| Booking history endpoint | no API contract route available | API contract review | NOT IMPLEMENTED |
| MCP read-only tools and RAG/pgvector | no source implementation | source inventory | NOT IMPLEMENTED |
| Ingestion, retrieval eval and ETL/data mart | no source implementation | source inventory | NOT IMPLEMENTED |
| Azure/Cloudflare deployment | Terraform is opt-in; no apply | no cloud identity/resource use | DOCUMENTED_ONLY / NOT TESTED |
| Hosted CI | workflows configured, no remote/run | GitHub access unresolved | NOT TESTED |
