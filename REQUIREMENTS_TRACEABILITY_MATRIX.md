# Requirements traceability — Sprint 3

| Requirement | Implementation | Evidence | Status |
|---|---|---|---|
| Customer/admin/driver/mechanic authentication and role gate | `app.py` JWT dependency and role dependencies | PostgreSQL suite covers invalid tokens, customer denial and fleet role actions; 22 passed | PASS |
| Booking ownership and customer identity | hold owner from JWT `sub`; owned confirm/cancel queries | cross-customer tests in `tests/test_booking.py` | PASS |
| Confirmation/cancellation retry | hold state transitions | repeat confirm/cancel integration tests | PASS |
| Trip update/cancel and seat guard | `PATCH /trips/{id}`, `POST /trips/{id}/cancel` | admin lifecycle and occupied-seat tests | PASS |
| Persistent audit | `AuditEvent`, migration 0002 | audit integration tests | PASS |
| Seat concurrency invariant | trip row lock + unique active-seat index | 10 baseline PostgreSQL tests retained | PASS |
| Frontend booking and CMMS operations | React API calls in `src/App.tsx` for booking, vehicles, inspections and work orders | `npm run build`; authenticated E2E not run | IMPLEMENTED; E2E NOT TESTED |
| Frontend auth token safety | memory-only; no storage | source review | IMPLEMENTED |
| API CORS for local frontend | `app.py`, `CORS_ALLOWED_ORIGINS` | preflight integration test | PASS |
| Booking history endpoint | owner-scoped `GET /holds` | API and cross-owner acceptance tests | PASS |
| Fleet and vehicle registry | `POST/GET /fleet/vehicles`, `Vehicle`, migration 0004 | fleet acceptance test, admin role gate and duplicate identifiers | PASS |
| Driver vehicle inspection | `POST/GET /fleet/inspections`, `VehicleInspection`, migration 0004 | driver ownership, role gate, checklist and odometer assertions | PASS |
| Defect-to-work-order lifecycle | `Defect`, `WorkOrder`, `GET/PATCH /fleet/work-orders` | automatic open order, mechanic assignment/completion, completed-order protection and audit assertions | PASS |
| MCP read-only tools | `mcp/server.py`, Docker Compose service, JWT token verifier, SELECT-only tools | Official MCP client lists three tools, reads fleet data, unauthenticated request returns 401 and customer workshop call is denied | PASS |
| Knowledge ingestion, pgvector hybrid retrieval, citations, role ACL and refusal | `app.py`, `knowledge.py`, migration 0005 | PostgreSQL acceptance verifies citations, admin-only ingestion, role filtering, prompt injection and insufficient-evidence refusal | PASS |
| RAG retrieval evaluation and cost metrics | `evaluate_maintenance_rag.py`, query response metrics | Three synthetic eval cases hit expected source at top-1; local extractive mode reports 0 LLM tokens and $0 inference cost | PASS |
| ETL/data mart | `etl.py`, migration 0005, rebuild/read API | PostgreSQL acceptance verifies aggregate counts and idempotent repeat rebuild | PASS |
| Azure/Cloudflare deployment | Terraform is opt-in; no apply | no cloud identity/resource use | DOCUMENTED_ONLY / NOT TESTED |
| Hosted CI | workflows configured, no remote/run | GitHub access unresolved | NOT TESTED |
