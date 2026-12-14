import os
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
import jwt

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://transport:transport@localhost:5433/transport")
os.environ.setdefault("JWT_SECRET", "test-only-signing-key-not-for-any-deployment-123456")
os.environ.setdefault("JWT_ISSUER", "transport-test-issuer")
os.environ.setdefault("JWT_AUDIENCE", "transport-test-api")
os.environ.setdefault("OAUTH_AUTHORIZATION_URL", "https://identity.test.invalid/authorize")
os.environ.setdefault("OAUTH_TOKEN_URL", "https://identity.test.invalid/token")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app

def auth(subject="customer-1", role="customer"):
    from app import settings
    token = jwt.encode({"sub": subject, "role": role, "iss": settings.jwt_issuer, "aud": settings.jwt_audience, "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}, settings.jwt_secret, algorithm="HS256")
    return {"Authorization": f"Bearer {token}"}

class AuthenticatedTestClient(TestClient):
    def request(self, method, url, **kwargs):
        if kwargs.get("headers") is None:
            kwargs["headers"] = auth()
        return super().request(method, url, **kwargs)

client = AuthenticatedTestClient(app, raise_server_exceptions=False)
raw_client = TestClient(app, raise_server_exceptions=False)

@pytest.fixture
def trip():
    response = client.post("/trips", json={"origin":"Ha Noi","destination":"Da Nang","departure_at":(datetime.now(timezone.utc)+timedelta(days=2)).isoformat(),"price_minor":350000,"seats":3},headers=auth(role="admin"))
    assert response.status_code == 201
    return response.json()["id"]

def test_trip_search_and_availability(trip):
    assert client.get("/trips", params={"origin":"Ha Noi"}).status_code == 200
    assert client.get(f"/trips/{trip}/availability").json()["available_seats"] == [1,2,3]

def test_frontend_origin_can_make_authorized_api_preflight():
    response = raw_client.options("/trips/example/holds", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type",
    })
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "authorization" in response.headers["access-control-allow-headers"].lower()

def test_hold_confirmation_and_duplicate_rejection(trip):
    held=client.post(f"/trips/{trip}/holds",json={"seat_number":1})
    assert held.status_code == 201
    assert client.post(f"/holds/{held.json()['hold_id']}/confirm").json()["status"] == "booked"
    assert client.post(f"/trips/{trip}/holds",json={"seat_number":1},headers=auth("c2")).status_code == 409

def test_unknown_trip_and_bad_seat(trip):
    assert client.post("/trips/missing/holds",json={"seat_number":1}).status_code == 404
    assert client.post(f"/trips/{trip}/holds",json={"seat_number":4}).status_code == 422

def test_concurrent_claim_same_seat_only_one_wins(trip):
    def claim(customer):
        return client.post(f"/trips/{trip}/holds",json={"seat_number":2}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses=list(pool.map(claim,["c1","c2"]))
    assert sorted(statuses) == [201,409]

def test_many_concurrent_claims_for_same_seat_have_one_winner(trip):
    def claim(customer):
        return client.post(f"/trips/{trip}/holds",json={"seat_number":2}).status_code
    with ThreadPoolExecutor(max_workers=12) as pool:
        statuses=list(pool.map(claim,[f"customer-{n}" for n in range(12)]))
    assert statuses.count(201) == 1
    assert statuses.count(409) == 11

def test_expired_hold_cannot_be_confirmed(trip):
    from sqlalchemy import text
    from app import Session, AuditEvent
    held=client.post(f"/trips/{trip}/holds",json={"seat_number":3}).json()
    with Session.begin() as db:
        db.execute(text("UPDATE seat_holds SET expires_at = now() - interval '1 minute' WHERE id = :id"),{"id":held["hold_id"]})
    assert client.post(f"/holds/{held['hold_id']}/confirm").status_code == 409
    history = client.get("/holds", headers=auth()).json()
    expired = next(row for row in history if row["hold_id"] == held["hold_id"])
    assert expired["status"] == "expired"
    with Session() as db:
        event = db.query(AuditEvent).filter_by(entity_id=held["hold_id"], action="hold.expired").one()
        assert event.details["trip_id"] == trip
        assert event.details["seat_number"] == 3

def test_expired_hold_releases_seat_for_reuse(trip):
    from sqlalchemy import text
    from app import Session
    held=client.post(f"/trips/{trip}/holds",json={"seat_number":1}).json()
    with Session.begin() as db:
        db.execute(text("UPDATE seat_holds SET expires_at = now() - interval '1 minute' WHERE id = :id"),{"id":held["hold_id"]})
    replacement=client.post(f"/trips/{trip}/holds",json={"seat_number":1},headers=auth("new"))
    assert replacement.status_code == 201

def test_invalid_payload_and_confirmed_seat_cannot_be_resold(trip):
    assert client.post(f"/trips/{trip}/holds",json={"seat_number":0}).status_code == 422
    held=client.post(f"/trips/{trip}/holds",json={"seat_number":1}).json()
    assert client.post(f"/holds/{held['hold_id']}/confirm").status_code == 200
    assert client.post(f"/trips/{trip}/holds",json={"seat_number":1},headers=auth("two")).status_code == 409

def test_hold_database_failure_rolls_back_insert(trip):
    from sqlalchemy import text
    from app import Session
    with Session.begin() as db:
        db.execute(text("CREATE OR REPLACE FUNCTION reject_hold_test() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'forced hold failure'; END $$"))
        db.execute(text("CREATE TRIGGER reject_hold_test BEFORE INSERT ON seat_holds FOR EACH ROW EXECUTE FUNCTION reject_hold_test()"))
    try:
        response=client.post(f"/trips/{trip}/holds",json={"seat_number":2})
        assert response.status_code == 500
        with Session() as db:
            count=db.execute(text("SELECT count(*) FROM seat_holds WHERE trip_id=:id AND seat_number=2"),{"id":trip}).scalar_one()
            assert count == 0
    finally:
        with Session.begin() as db:
            db.execute(text("DROP TRIGGER IF EXISTS reject_hold_test ON seat_holds"))
            db.execute(text("DROP FUNCTION IF EXISTS reject_hold_test()"))

def test_database_constraint_rejects_duplicate_active_hold(trip):
    from sqlalchemy.exc import IntegrityError
    from app import SeatHold, Session
    unique = __import__("uuid").uuid4().hex
    with Session.begin() as db:
        db.add(SeatHold(id=f"constraint-a-{unique}",trip_id=trip,seat_number=1,customer_id="a",status="held",expires_at=datetime.now(timezone.utc)+timedelta(minutes=5)))
    with pytest.raises(IntegrityError):
        with Session.begin() as db:
            db.add(SeatHold(id=f"constraint-b-{unique}",trip_id=trip,seat_number=1,customer_id="b",status="held",expires_at=datetime.now(timezone.utc)+timedelta(minutes=5)))

def test_booking_routes_require_valid_token_and_admin_trip_creation():
    payload={"origin":"Ha Noi","destination":"Da Nang","departure_at":(datetime.now(timezone.utc)+timedelta(days=2)).isoformat(),"price_minor":350000,"seats":3}
    assert raw_client.post("/trips",json=payload).status_code == 401
    assert client.post("/trips",json=payload,headers=auth(role="customer")).status_code == 403
    assert client.post("/trips",json=payload,headers=auth(role="admin")).status_code == 201
    assert client.post("/trips",json=payload,headers={"Authorization":"Bearer not-a-jwt"}).status_code == 401
    from app import settings
    expired=jwt.encode({"sub":"x","role":"admin","iss":settings.jwt_issuer,"aud":settings.jwt_audience,"exp":datetime.now(timezone.utc)-timedelta(seconds=1)},settings.jwt_secret,algorithm="HS256")
    wrong_issuer=jwt.encode({"sub":"x","role":"admin","iss":"untrusted","aud":settings.jwt_audience,"exp":datetime.now(timezone.utc)+timedelta(minutes=1)},settings.jwt_secret,algorithm="HS256")
    wrong_audience=jwt.encode({"sub":"x","role":"admin","iss":settings.jwt_issuer,"aud":"other-api","exp":datetime.now(timezone.utc)+timedelta(minutes=1)},settings.jwt_secret,algorithm="HS256")
    assert client.post("/trips",json=payload,headers={"Authorization":f"Bearer {expired}"}).status_code == 401
    assert client.post("/trips",json=payload,headers={"Authorization":f"Bearer {wrong_issuer}"}).status_code == 401
    assert client.post("/trips",json=payload,headers={"Authorization":f"Bearer {wrong_audience}"}).status_code == 401
    assert client.post("/trips",json=payload,headers=auth(role="unknown")).status_code == 401

def test_hold_identity_comes_from_token_and_customer_id_is_rejected(trip):
    response=client.post(f"/trips/{trip}/holds",json={"customer_id":"attacker","seat_number":1},headers=auth("verified-customer"))
    assert response.status_code == 422
    response=client.post(f"/trips/{trip}/holds",json={"seat_number":1},headers=auth("verified-customer"))
    assert response.status_code == 201
    from app import Session, SeatHold
    with Session() as db:
        hold=db.get(SeatHold,response.json()["hold_id"])
        assert hold.customer_id == "verified-customer"

def test_only_hold_owner_can_confirm_or_cancel(trip):
    held=client.post(f"/trips/{trip}/holds",json={"seat_number":1},headers=auth("owner")).json()
    path=f"/holds/{held['hold_id']}/confirm"
    assert client.post(path,headers=auth("other")).status_code == 404
    assert client.post(f"/holds/{held['hold_id']}/cancel",headers=auth("other")).status_code == 404
    assert client.post(path,headers=auth("owner")).status_code == 200
    cancelled=client.post(f"/holds/{held['hold_id']}/cancel",headers=auth("owner"))
    assert cancelled.status_code == 200 and cancelled.json()["status"] == "cancelled"
    assert 1 in client.get(f"/trips/{trip}/availability").json()["available_seats"]

def test_confirmation_retry_is_idempotent_for_owner(trip):
    held=client.post(f"/trips/{trip}/holds",json={"seat_number":1},headers=auth("owner")).json()
    path=f"/holds/{held['hold_id']}/confirm"
    assert client.post(path,headers=auth("owner")).status_code == 200
    retry=client.post(path,headers=auth("owner"))
    assert retry.status_code == 200 and retry.json()["status"] == "booked"
    cancel_path=f"/holds/{held['hold_id']}/cancel"
    assert client.post(cancel_path,headers=auth("owner")).status_code == 200
    assert client.post(cancel_path,headers=auth("owner")).status_code == 200
    assert client.post(path,headers=auth("other")).status_code == 404

def test_owner_can_cancel_an_unconfirmed_hold_and_retry(trip):
    held=client.post(f"/trips/{trip}/holds",json={"seat_number":3},headers=auth("owner")).json()
    path=f"/holds/{held['hold_id']}/cancel"
    assert client.post(path,headers=auth("owner")).json()["status"] == "cancelled"
    assert client.post(path,headers=auth("owner")).json()["status"] == "cancelled"
    assert 3 in client.get(f"/trips/{trip}/availability").json()["available_seats"]

def test_audit_records_sensitive_actions_without_token_content(trip):
    headers=auth("audited-customer")
    held=client.post(f"/trips/{trip}/holds",json={"seat_number":2},headers=headers).json()
    client.post(f"/holds/{held['hold_id']}/confirm",headers=headers)
    client.post(f"/holds/{held['hold_id']}/confirm",headers=headers)
    client.post(f"/holds/{held['hold_id']}/cancel",headers=headers)
    client.post(f"/holds/{held['hold_id']}/cancel",headers=headers)
    from app import Session, AuditEvent
    with Session() as db:
        events=list(db.query(AuditEvent).filter_by(actor_id="audited-customer",entity_id=held["hold_id"]).order_by(AuditEvent.created_at))
        assert [event.action for event in events] == ["hold.created","hold.confirmed","hold.cancelled"]
        assert all("Bearer" not in (event.details or "") and "eyJ" not in (event.details or "") for event in events)

def test_admin_can_update_and_cancel_trip_with_audit(trip):
    from app import Session, AuditEvent
    updated = client.patch(f"/trips/{trip}", json={"price_minor": 420000, "seats": 4}, headers=auth("dispatcher", "admin"))
    assert updated.status_code == 200
    assert updated.json()["price_minor"] == 420000
    assert updated.json()["seats"] == 4
    assert client.patch(f"/trips/{trip}", json={"price_minor": 420000}, headers=auth()).status_code == 403
    cancelled = client.post(f"/trips/{trip}/cancel", headers=auth("dispatcher", "admin"))
    assert cancelled.status_code == 200 and cancelled.json()["status"] == "cancelled"
    assert client.get(f"/trips/{trip}").status_code == 200
    assert all(row["id"] != trip for row in client.get("/trips", params={"origin":"Ha Noi"}).json())
    with Session() as db:
        actions = list(db.query(AuditEvent.action).filter_by(entity_id=trip).order_by(AuditEvent.created_at))
        assert [row[0] for row in actions] == ["trip.created", "trip.updated", "trip.cancelled"]

def test_trip_management_rejects_incompatible_seat_reduction(trip):
    held = client.post(f"/trips/{trip}/holds", json={"seat_number":3}).json()
    assert client.patch(f"/trips/{trip}", json={"seats":2}, headers=auth("dispatcher", "admin")).status_code == 409
    assert client.post(f"/holds/{held['hold_id']}/confirm").status_code == 200
    assert client.post(f"/trips/{trip}/cancel", headers=auth("dispatcher", "admin")).status_code == 409


def test_fleet_inspection_creates_work_order_and_mechanic_closes_it():
    from app import Session, AuditEvent
    suffix = uuid4().hex[:10]
    vehicle_payload = {
        "fleet_number": f"BUS-CMMS-{suffix}", "make_model": "Electric bus 12m", "registration": f"CMMS-{suffix}",
    }
    vehicle = client.post("/fleet/vehicles", json=vehicle_payload, headers=auth("fleet-admin", "admin"))
    assert vehicle.status_code == 201, vehicle.text
    assert client.post("/fleet/vehicles", json=vehicle_payload,
                       headers=auth("fleet-admin", "admin")).status_code == 409
    vehicle_id = vehicle.json()["id"]
    payload = {
        "vehicle_id": vehicle_id, "odometer_km": 12345,
        "checklist": {"brakes": False, "lights": True},
        "notes": "Driver pre-trip check", "defects": [{
            "description": "Brake warning light stays on", "severity": "high",
        }],
    }
    submitted = client.post("/fleet/inspections", json=payload,
                            headers=auth("driver-7", "driver"))
    assert submitted.status_code == 201, submitted.text
    inspection_id = submitted.json()["id"]
    driver_history = client.get("/fleet/inspections", headers=auth("driver-7", "driver")).json()
    assert any(row["id"] == inspection_id and row["vehicle_id"] == vehicle_id for row in driver_history)
    assert client.get("/fleet/inspections", headers=auth("driver-other", "driver")).json() == []
    assert client.get("/fleet/inspections", headers=auth("customer-1", "customer")).status_code == 403
    orders = client.get("/fleet/work-orders", headers=auth("mechanic-4", "mechanic")).json()
    order = next(row for row in orders if row["vehicle_id"] == vehicle_id)
    assert order["status"] == "open"
    started = client.patch(f"/fleet/work-orders/{order['id']}", json={
        "status": "in_progress", "assigned_to": "mechanic-4",
    }, headers=auth("mechanic-4", "mechanic"))
    assert started.status_code == 200, started.text
    completed = client.patch(f"/fleet/work-orders/{order['id']}", json={
        "status": "completed",
    }, headers=auth("mechanic-4", "mechanic"))
    assert completed.status_code == 200
    assert completed.json()["completed_at"] is not None
    assert client.patch(f"/fleet/work-orders/{order['id']}", json={
        "status": "open",
    }, headers=auth("mechanic-4", "mechanic")).status_code == 409
    with Session() as db:
        actions = [row[0] for row in db.query(AuditEvent.action).filter(
            AuditEvent.entity_id.in_([vehicle_id, inspection_id, order["id"]])
        ).all()]
        assert {"vehicle.registered", "inspection.submitted", "work_order.updated"} <= set(actions)
