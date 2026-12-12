# Decisions

- PostgreSQL is required evidence for lock/concurrency behavior.
- Trip row locking serializes seat claims. A partial unique index is the database safety net.
- Alembic is the only schema management path for PostgreSQL.
- SQLite fallback exists for import convenience only and is not used by acceptance tests.

# Sprint 2 — identity and booking lifecycle

- JWT validation uses a fixed HS256 algorithm allowlist with required expiration, issuer, audience, subject and `customer`/`admin` role. The trusted external OAuth2 provider issues tokens; the API does not mint or refresh credentials.
- `sub` is the sole customer identity source. Extra hold fields are rejected to prevent spoofing.
- Unknown and non-owned hold IDs both return 404 to avoid leaking ownership.
- Confirmation and cancellation retries are idempotent for the hold owner. Cancellation is allowed for active held/booked states and releases the seat. No cutoff, fee or refund behavior was added because the requested research file was missing.
- Successful trip/hold/confirm/cancel operations write an audit row in the same transaction. Audit metadata is structured and allowlisted; no token or request-header capture is performed.
