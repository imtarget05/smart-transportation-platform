# Transportation — Concurrency Demo (double-booking prevention)

## Objective
Prove that when many customers attempt to hold the same seat at the same time, the system confirms exactly one valid transaction and never double-books. Evidence: load test result + operating dashboard.

## What the code guarantees
- PostgreSQL row lock (`SELECT ... FOR UPDATE`) on the trip row before claiming a seat.
- Partial unique index `ix_trips_seat_active` on `(trip_id, seat_number)` where `status IN ('held', 'booked')` — the database itself rejects a second active hold even if the application lock is bypassed.
- Idempotent confirm/retry; confirmed seats are never resold (409).

## Load test script
`scripts/load_test_concurrency.py` launches N concurrent hold requests for the same seat on the same trip and asserts exactly one returns 201, all others return 409.

```sh
# Start stack
docker compose up --build
# Seed a trip (see seed.py) then run:
python scripts/load_test_concurrency.py --trip-id <trip_id> --seat 3 --concurrency 12 --customer customer-load
```

Expected output (sample):
```
Concurrent holds for seat 3: 12 requests
Winners (201): 1
Rejected (409): 11
Double-booked seats: 0
Result: PASS
```

## Operating dashboard evidence
The admin view (`/trips`, seat map) shows occupied vs available seats in real time. After the load test:
- Availability endpoint `GET /trips/{id}/availability` excludes the held seat.
- Dashboard KPI: fill rate = booked seats / total seats; updates on hold confirm/cancel.

## Test evidence (committed)
`tests/test_booking.py` includes:
- `test_concurrent_seat_contention`: 2-way and 12-way claims → exactly one winner each.
- `test_confirmed_seat_not_resold`: confirmed seat returns 409 on re-hold.

Run: `.venv/bin/pytest -q -k concurrency`
