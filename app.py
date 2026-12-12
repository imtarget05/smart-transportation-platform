from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2AuthorizationCodeBearer
from pydantic import BaseModel, ConfigDict, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import (CheckConstraint, DateTime, ForeignKey, Index, JSON, String,
                        create_engine, select, text)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
    database_url: str = "sqlite:///./transport.db"
    hold_seconds: int = 600
    jwt_secret: str = Field(min_length=32)
    jwt_issuer: str
    jwt_audience: str
    oauth_authorization_url: str
    oauth_token_url: str
    cors_allowed_origins: str = "http://localhost:5173"


settings = Settings()
engine = create_engine(settings.database_url, connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {})
Session = sessionmaker(engine, expire_on_commit=False)
app = FastAPI(title="Smart Transportation Platform", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_allowed_origins.split(",") if origin.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
oauth2_scheme = OAuth2AuthorizationCodeBearer(
    authorizationUrl=settings.oauth_authorization_url,
    tokenUrl=settings.oauth_token_url,
)


class Base(DeclarativeBase):
    pass


class Trip(Base):
    __tablename__ = "trips"
    __table_args__ = (CheckConstraint("price_minor > 0"), CheckConstraint("seats > 0 AND seats <= 80"))
    id: Mapped[str] = mapped_column(String, primary_key=True)
    origin: Mapped[str] = mapped_column(String)
    destination: Mapped[str] = mapped_column(String)
    departure_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    price_minor: Mapped[int] = mapped_column()
    seats: Mapped[int] = mapped_column()
    status: Mapped[str] = mapped_column(String, nullable=False, default="scheduled")


class SeatHold(Base):
    __tablename__ = "seat_holds"
    __table_args__ = (CheckConstraint("status IN ('held', 'booked', 'expired', 'cancelled')"), CheckConstraint("seat_number > 0"))
    id: Mapped[str] = mapped_column(String, primary_key=True)
    trip_id: Mapped[str] = mapped_column(String, ForeignKey("trips.id"), index=True)
    seat_number: Mapped[int] = mapped_column()
    customer_id: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="held")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


Index("ix_trips_seat_active", SeatHold.trip_id, SeatHold.seat_number, unique=True,
      postgresql_where=text("status IN ('held', 'booked')"))


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    actor_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    action: Mapped[str] = mapped_column(String, nullable=False)
    entity_type: Mapped[str] = mapped_column(String, nullable=False)
    entity_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    details: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


if engine.dialect.name == "sqlite":
    Base.metadata.create_all(engine)


class Principal(BaseModel):
    subject: str
    role: str


def current_principal(token: str = Depends(oauth2_scheme)) -> Principal:
    try:
        claims = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"], issuer=settings.jwt_issuer,
                            audience=settings.jwt_audience, options={"require": ["exp", "sub", "iss", "aud", "role"]})
        subject, role = claims.get("sub"), claims.get("role")
        if not isinstance(subject, str) or not subject.strip() or role not in {"customer", "admin"}:
            raise jwt.InvalidTokenError("invalid subject or role")
        return Principal(subject=subject, role=role)
    except jwt.PyJWTError as error:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid bearer token",
                            headers={"WWW-Authenticate": "Bearer"}) from error


def customer(principal: Principal = Depends(current_principal)) -> Principal:
    if principal.role != "customer":
        raise HTTPException(status_code=403, detail="Customer role required")
    return principal


def administrator(principal: Principal = Depends(current_principal)) -> Principal:
    if principal.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator role required")
    return principal


def record_audit(db, actor: str, action: str, entity_type: str, entity_id: str, **details):
    # Explicit allowlisted metadata only; bearer tokens and request headers are never recorded.
    db.add(AuditEvent(actor_id=actor, action=action, entity_type=entity_type, entity_id=entity_id, details=details))


def expire_hold(db, hold: SeatHold, now) -> None:
    # Expiring a hold is a distinct, persistent audit event.
    hold.status = "expired"
    record_audit(db, hold.customer_id, "hold.expired", "hold", hold.id,
                 trip_id=hold.trip_id, seat_number=hold.seat_number)


class TripIn(BaseModel):
    origin: str = Field(min_length=2)
    destination: str = Field(min_length=2)
    departure_at: datetime
    price_minor: int = Field(gt=0)
    seats: int = Field(gt=0, le=80)


class TripPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    origin: str | None = Field(default=None, min_length=2)
    destination: str | None = Field(default=None, min_length=2)
    departure_at: datetime | None = None
    price_minor: int | None = Field(default=None, gt=0)
    seats: int | None = Field(default=None, gt=0, le=80)

    def validate_values(self):
        values = self.model_dump(exclude_unset=True)
        if any(value is None for value in values.values()):
            raise HTTPException(422, "Trip fields cannot be null")
        return values


class HoldIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seat_number: int = Field(gt=0)


@app.get("/health")
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}


@app.post("/trips", status_code=201)
def create_trip(payload: TripIn, principal: Principal = Depends(administrator)):
    trip = Trip(id=str(uuid4()), **payload.model_dump())
    with Session.begin() as db:
        db.add(trip)
        record_audit(db, principal.subject, "trip.created", "trip", trip.id)
    return {"id": trip.id, **payload.model_dump(mode="json")}


@app.get("/trips/{trip_id}")
def get_trip(trip_id: str):
    with Session() as db:
        trip = db.get(Trip, trip_id)
        if trip is None:
            raise HTTPException(404, "Trip not found")
        return {"id": trip.id, "origin": trip.origin, "destination": trip.destination,
                "departure_at": trip.departure_at, "price_minor": trip.price_minor,
                "seats": trip.seats, "status": trip.status}


@app.patch("/trips/{trip_id}")
def update_trip(trip_id: str, payload: TripPatch, principal: Principal = Depends(administrator)):
    values = payload.validate_values()
    if not values:
        raise HTTPException(422, "At least one trip field is required")
    with Session.begin() as db:
        query = select(Trip).where(Trip.id == trip_id)
        if engine.dialect.name == "postgresql":
            query = query.with_for_update()
        trip = db.scalar(query)
        if trip is None:
            raise HTTPException(404, "Trip not found")
        if trip.status != "scheduled":
            raise HTTPException(409, "Trip is cancelled")
        if "seats" in values:
            highest = db.scalar(select(SeatHold.seat_number).where(
                SeatHold.trip_id == trip_id, SeatHold.status.in_(["held", "booked"]),
                SeatHold.expires_at > datetime.now(timezone.utc)).order_by(SeatHold.seat_number.desc()).limit(1))
            if highest is not None and highest > values["seats"]:
                raise HTTPException(409, "Seat count cannot be reduced below an occupied seat")
        for key, value in values.items():
            setattr(trip, key, value)
        record_audit(db, principal.subject, "trip.updated", "trip", trip.id, fields=sorted(values))
    return {"id": trip.id, "origin": trip.origin, "destination": trip.destination,
            "departure_at": trip.departure_at, "price_minor": trip.price_minor,
            "seats": trip.seats, "status": trip.status}


@app.post("/trips/{trip_id}/cancel")
def cancel_trip(trip_id: str, principal: Principal = Depends(administrator)):
    with Session.begin() as db:
        query = select(Trip).where(Trip.id == trip_id)
        if engine.dialect.name == "postgresql":
            query = query.with_for_update()
        trip = db.scalar(query)
        if trip is None:
            raise HTTPException(404, "Trip not found")
        if trip.status == "cancelled":
            return {"id": trip.id, "status": trip.status}
        booked = db.scalar(select(SeatHold.id).where(
            SeatHold.trip_id == trip_id, SeatHold.status == "booked").limit(1))
        if booked:
            raise HTTPException(409, "Trip with confirmed bookings cannot be cancelled")
        trip.status = "cancelled"
        db.query(SeatHold).filter(SeatHold.trip_id == trip_id, SeatHold.status == "held").update(
            {"status": "cancelled"}, synchronize_session=False)
        record_audit(db, principal.subject, "trip.cancelled", "trip", trip.id)
    return {"id": trip.id, "status": "cancelled"}


@app.get("/trips")
def list_trips(origin: str | None = None, destination: str | None = None):
    with Session() as db:
        query = select(Trip)
        query = query.where(Trip.status == "scheduled")
        if origin:
            query = query.where(Trip.origin.ilike(f"%{origin}%"))
        if destination:
            query = query.where(Trip.destination.ilike(f"%{destination}%"))
        return [{"id": t.id, "origin": t.origin, "destination": t.destination, "departure_at": t.departure_at, "price_minor": t.price_minor, "seats": t.seats} for t in db.scalars(query)]


@app.post("/trips/{trip_id}/holds", status_code=201)
def hold_seat(trip_id: str, payload: HoldIn, principal: Principal = Depends(customer)):
    now = datetime.now(timezone.utc)
    try:
        with Session.begin() as db:
            trip = db.get(Trip, trip_id)
            if not trip:
                raise HTTPException(404, "Trip not found")
            if trip.status != "scheduled":
                raise HTTPException(409, "Trip is cancelled")
            if payload.seat_number > trip.seats:
                raise HTTPException(422, "Seat number is outside this vehicle")
            if engine.dialect.name == "postgresql":
                db.execute(text("SELECT id FROM trips WHERE id = :id FOR UPDATE"), {"id": trip_id})
            expired = db.scalars(select(SeatHold).where(
                SeatHold.trip_id == trip_id, SeatHold.status == "held", SeatHold.expires_at <= now)).all()
            for h in expired:
                expire_hold(db, h, now)
            existing = db.scalar(select(SeatHold).where(SeatHold.trip_id == trip_id, SeatHold.seat_number == payload.seat_number, SeatHold.status.in_(["held", "booked"])))
            if existing:
                raise HTTPException(409, "Seat is already held or booked")
            hold = SeatHold(id=str(uuid4()), trip_id=trip_id, seat_number=payload.seat_number,
                            customer_id=principal.subject, expires_at=now + timedelta(seconds=settings.hold_seconds))
            db.add(hold)
            record_audit(db, principal.subject, "hold.created", "hold", hold.id, trip_id=trip_id, seat_number=payload.seat_number)
    except IntegrityError as error:
        raise HTTPException(409, "Seat is already held or booked") from error
    return {"hold_id": hold.id, "trip_id": trip_id, "seat_number": hold.seat_number, "status": hold.status, "expires_at": hold.expires_at}


def owned_hold(db, hold_id: str, principal: Principal, *, lock: bool = False):
    query = select(SeatHold).where(SeatHold.id == hold_id, SeatHold.customer_id == principal.subject)
    if lock and engine.dialect.name == "postgresql":
        query = query.with_for_update()
    hold = db.scalar(query)
    if hold is None:
        # Avoid disclosing whether another customer's hold exists.
        raise HTTPException(404, "Hold not found")
    return hold


@app.post("/holds/{hold_id}/confirm")
def confirm_hold(hold_id: str, principal: Principal = Depends(customer)):
    with Session.begin() as db:
        hold = owned_hold(db, hold_id, principal, lock=True)
        if hold.status == "booked":
            return {"hold_id": hold_id, "status": "booked"}
        if hold.status == "held" and hold.expires_at <= datetime.now(timezone.utc):
            expire_hold(db, hold, datetime.now(timezone.utc))
        if hold.status != "held":
            raise HTTPException(409, "Hold is expired or no longer active")
        hold.status = "booked"
        record_audit(db, principal.subject, "hold.confirmed", "hold", hold.id)
    return {"hold_id": hold_id, "status": "booked"}


@app.post("/holds/{hold_id}/cancel")
def cancel_hold(hold_id: str, principal: Principal = Depends(customer)):
    with Session.begin() as db:
        hold = owned_hold(db, hold_id, principal, lock=True)
        if hold.status == "cancelled":
            return {"hold_id": hold_id, "status": "cancelled"}
        if hold.status == "held" and hold.expires_at <= datetime.now(timezone.utc):
            expire_hold(db, hold, datetime.now(timezone.utc))
        if hold.status not in {"held", "booked"}:
            raise HTTPException(409, "Hold is expired or no longer active")
        hold.status = "cancelled"
        record_audit(db, principal.subject, "hold.cancelled", "hold", hold.id)
    return {"hold_id": hold_id, "status": "cancelled"}


@app.get("/holds")
def list_holds(principal: Principal = Depends(customer)):
    with Session() as db:
        holds = db.scalars(select(SeatHold).where(SeatHold.customer_id == principal.subject).order_by(SeatHold.expires_at.desc())).all()
        return [
            {
                "hold_id": h.id,
                "trip_id": h.trip_id,
                "seat_number": h.seat_number,
                "status": h.status,
                "expires_at": h.expires_at,
            }
            for h in holds
        ]


@app.get("/trips/{trip_id}/availability")
def availability(trip_id: str):
    with Session() as db:
        trip = db.get(Trip, trip_id)
        if not trip:
            raise HTTPException(404, "Trip not found")
        if trip.status != "scheduled":
            raise HTTPException(409, "Trip is cancelled")
        occupied = set(db.scalars(select(SeatHold.seat_number).where(SeatHold.trip_id == trip_id, SeatHold.status.in_(["held", "booked"]), SeatHold.expires_at > datetime.now(timezone.utc))))
        return {"trip_id": trip_id, "available_seats": [n for n in range(1, trip.seats + 1) if n not in occupied]}
