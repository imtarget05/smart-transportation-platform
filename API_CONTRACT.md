# API contract

- `GET /health` verifies database connectivity.
- `POST /trips` creates a trip and requires a valid bearer JWT with role `admin`. `PATCH /trips/{trip_id}` updates trip fields; seat count cannot be reduced below an occupied seat. `POST /trips/{trip_id}/cancel` cancels a trip without confirmed bookings and cancels outstanding holds. Repeated trip cancellation is idempotent. `GET /trips?origin=&destination=` searches scheduled trips publicly; `GET /trips/{trip_id}` retrieves a trip including its status.
- `GET /trips/{trip_id}/availability` returns free seat numbers.
- `POST /trips/{trip_id}/holds` requires role `customer` and takes `{seat_number}`; owner identity comes from validated token `sub`.
- `POST /holds/{hold_id}/confirm` confirms an unexpired owned hold; owner retries after success are idempotent.
- `POST /holds/{hold_id}/cancel` cancels an active owned hold or booking. Repeated cancellation is idempotent.
- Expected errors include 401 for invalid/missing credentials on protected endpoints, 403 for role mismatch, 404 for missing/non-owned resources, 409 for unavailable/expired claims, and 422 for invalid data.
- Authentication requires `JWT_SECRET` (minimum 32 characters), `JWT_ISSUER`, `JWT_AUDIENCE`, `OAUTH_AUTHORIZATION_URL` and `OAUTH_TOKEN_URL`. The API validates HS256, issuer, audience, expiry, subject and `customer`/`admin` role claims. It does not issue tokens.
- Browser CORS origins use comma-separated `CORS_ALLOWED_ORIGINS` (local default `http://localhost:5173`). Credentials/cookies are disabled; allowlisted origins may send Authorization and Content-Type headers. CORS is not authentication.
