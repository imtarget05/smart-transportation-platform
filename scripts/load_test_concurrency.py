"""Concurrency load test: N concurrent holds for the same seat → exactly one winner."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import urllib.request
import urllib.error


def hold_seat(base_url, token, trip_id, seat):
    body = json.dumps({"seat_number": seat}).encode()
    req = urllib.request.Request(
        f"{base_url}/trips/{trip_id}/holds",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def make_token(sub="load-customer", role="customer"):
    import jwt
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    claims = {
        "sub": sub, "role": role,
        "iss": "transport-test-issuer",
        "aud": "transport-test-api",
        "exp": now + timedelta(minutes=10),
    }
    secret = "test-only-signing-key-not-for-any-deployment-123456"
    return jwt.encode(claims, secret, algorithm="HS256")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://localhost:8002")
    ap.add_argument("--trip-id", required=True)
    ap.add_argument("--seat", type=int, required=True)
    ap.add_argument("--concurrency", type=int, default=12)
    ap.add_argument("--customer", default="customer-load")
    args = ap.parse_args()

    token = make_token(sub=args.customer)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futures = [ex.submit(hold_seat, args.base_url, token, args.trip_id, args.seat)
                   for _ in range(args.concurrency)]
        for f in concurrent.futures.as_completed(futures):
            results.append(f.result())

    winners = [r for r in results if r[0] == 201]
    rejected = [r for r in results if r[0] == 409]
    others = [r for r in results if r[0] not in (201, 409)]

    print(f"Concurrent holds for seat {args.seat}: {args.concurrency} requests")
    print(f"Winners (201): {len(winners)}")
    print(f"Rejected (409): {len(rejected)}")
    print(f"Other: {len(others)}")
    print(f"Double-booked seats: {0 if len(winners) <= 1 else len(winners) - 1}")
    print("Result: " + ("PASS" if len(winners) == 1 and len(others) == 0 else "FAIL"))


if __name__ == "__main__":
    main()
