from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2AuthorizationCodeBearer
from pydantic import BaseModel, ConfigDict, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import (CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, JSON, String, UniqueConstraint,
                        create_engine, select, text)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from pgvector.sqlalchemy import Vector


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
    rag_min_score: float = Field(default=0.45, ge=0.0, le=1.0)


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


class Vehicle(Base):
    __tablename__ = "vehicles"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    fleet_number: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    make_model: Mapped[str] = mapped_column(String, nullable=False)
    registration: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    active: Mapped[bool] = mapped_column(nullable=False, default=True)


class VehicleInspection(Base):
    __tablename__ = "vehicle_inspections"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    vehicle_id: Mapped[str] = mapped_column(String, ForeignKey("vehicles.id"), index=True)
    inspector_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    odometer_km: Mapped[int] = mapped_column(nullable=False)
    checklist: Mapped[dict] = mapped_column(JSON, nullable=False)
    notes: Mapped[str] = mapped_column(String, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


class Defect(Base):
    __tablename__ = "vehicle_defects"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    inspection_id: Mapped[str] = mapped_column(String, ForeignKey("vehicle_inspections.id"), index=True)
    description: Mapped[str] = mapped_column(String, nullable=False)
    severity: Mapped[str] = mapped_column(String, nullable=False)


class WorkOrder(Base):
    __tablename__ = "work_orders"
    __table_args__ = (CheckConstraint("status IN ('open', 'in_progress', 'completed')"),)
    id: Mapped[str] = mapped_column(String, primary_key=True)
    vehicle_id: Mapped[str] = mapped_column(String, ForeignKey("vehicles.id"), index=True)
    defect_id: Mapped[str] = mapped_column(String, ForeignKey("vehicle_defects.id"), unique=True)
    status: Mapped[str] = mapped_column(String, nullable=False, default="open")
    assigned_to: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MaintenanceKnowledgeDoc(Base):
    __tablename__ = "maintenance_knowledge_docs"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    slug: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    allowed_roles: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    created_by: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False,
                                                 default=lambda: datetime.now(timezone.utc))


class MaintenanceKnowledgeChunk(Base):
    __tablename__ = "maintenance_knowledge_chunks"
    __table_args__ = (UniqueConstraint("document_id", "chunk_index", name="uq_maintenance_knowledge_doc_chunk"),)
    id: Mapped[str] = mapped_column(String, primary_key=True)
    document_id: Mapped[str] = mapped_column(String, ForeignKey("maintenance_knowledge_docs.id", ondelete="CASCADE"), index=True)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(String, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(384), nullable=False)
    chunk_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class MaintenanceDailyFact(Base):
    __tablename__ = "maintenance_daily_facts"
    report_date: Mapped[date] = mapped_column(Date, primary_key=True)
    vehicle_id: Mapped[str] = mapped_column(String, ForeignKey("vehicles.id"), primary_key=True)
    inspections_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    defects_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    critical_defects_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    work_orders_created: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    work_orders_completed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False,
                                                  default=lambda: datetime.now(timezone.utc))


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
        if not isinstance(subject, str) or not subject.strip() or role not in {"customer", "admin", "driver", "mechanic"}:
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


def fleet_staff(principal: Principal = Depends(current_principal)) -> Principal:
    if principal.role not in {"admin", "driver", "mechanic"}:
        raise HTTPException(status_code=403, detail="Fleet staff role required")
    return principal


def workshop_staff(principal: Principal = Depends(current_principal)) -> Principal:
    if principal.role not in {"admin", "mechanic"}:
        raise HTTPException(status_code=403, detail="Workshop staff role required")
    return principal


def record_audit(db, actor: str, action: str, entity_type: str, entity_id: str, **details):
    # Explicit allowlisted metadata only; bearer tokens and request headers are never recorded.
    db.add(AuditEvent(actor_id=actor, action=action, entity_type=entity_type, entity_id=entity_id, details=details))


def expire_hold(db, hold: SeatHold, now) -> None:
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


class VehicleIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fleet_number: str = Field(min_length=1, max_length=40)
    make_model: str = Field(min_length=2, max_length=120)
    registration: str = Field(min_length=2, max_length=40)


class DefectIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    description: str = Field(min_length=3, max_length=500)
    severity: str = Field(pattern="^(low|medium|high|critical)$")


class InspectionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    vehicle_id: str
    odometer_km: int = Field(ge=0)
    checklist: dict[str, bool]
    notes: str = Field(default="", max_length=2000)
    defects: list[DefectIn] = Field(default_factory=list, max_length=50)


class WorkOrderPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str | None = Field(default=None, pattern="^(open|in_progress|completed)$")
    assigned_to: str | None = Field(default=None, min_length=1, max_length=255)


class KnowledgeDocumentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slug: str = Field(pattern="^[a-z0-9][a-z0-9-]{2,99}$")
    title: str = Field(min_length=3, max_length=200)
    content: str = Field(min_length=30, max_length=50000)
    allowed_roles: list[str] = Field(default_factory=lambda: ["admin", "driver", "mechanic"], max_length=3)


class KnowledgeQueryIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=10)


class DailyFactRebuildIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_date: date
    end_date: date


@app.get("/health")
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}


@app.post("/fleet/vehicles", status_code=201)
def register_vehicle(payload: VehicleIn, principal: Principal = Depends(administrator)):
    vehicle = Vehicle(id=str(uuid4()), **payload.model_dump(), active=True)
    try:
        with Session.begin() as db:
            db.add(vehicle)
            record_audit(db, principal.subject, "vehicle.registered", "vehicle", vehicle.id,
                         fleet_number=vehicle.fleet_number)
    except IntegrityError as error:
        raise HTTPException(409, "Fleet number or registration already exists") from error
    return {"id": vehicle.id, **payload.model_dump(), "active": vehicle.active}


@app.get("/fleet/vehicles")
def list_vehicles(principal: Principal = Depends(fleet_staff)):
    with Session() as db:
        return [{"id": v.id, "fleet_number": v.fleet_number, "make_model": v.make_model,
                 "registration": v.registration, "active": v.active}
                for v in db.scalars(select(Vehicle).order_by(Vehicle.fleet_number))]


@app.post("/fleet/inspections", status_code=201)
def submit_inspection(payload: InspectionIn, principal: Principal = Depends(fleet_staff)):
    if not payload.checklist:
        raise HTTPException(422, "Inspection checklist must include at least one item")
    inspection = VehicleInspection(
        id=str(uuid4()), vehicle_id=payload.vehicle_id, inspector_id=principal.subject,
        odometer_km=payload.odometer_km, checklist=payload.checklist, notes=payload.notes)
    orders = []
    with Session.begin() as db:
        vehicle = db.get(Vehicle, payload.vehicle_id)
        if vehicle is None or not vehicle.active:
            raise HTTPException(404, "Active vehicle not found")
        db.add(inspection)
        db.flush()
        for item in payload.defects:
            defect = Defect(id=str(uuid4()), inspection_id=inspection.id,
                            description=item.description, severity=item.severity)
            db.add(defect)
            db.flush()
            order = WorkOrder(id=str(uuid4()), vehicle_id=vehicle.id, defect_id=defect.id,
                              status="open")
            db.add(order)
            orders.append(order)
        record_audit(db, principal.subject, "inspection.submitted", "inspection", inspection.id,
                     vehicle_id=vehicle.id, defect_count=len(payload.defects),
                     work_order_ids=[order.id for order in orders])
    return {"id": inspection.id, "vehicle_id": inspection.vehicle_id,
            "inspector_id": inspection.inspector_id, "odometer_km": inspection.odometer_km,
            "checklist": inspection.checklist, "notes": inspection.notes,
            "created_at": inspection.created_at, "work_order_ids": [order.id for order in orders]}


@app.get("/fleet/inspections")
def list_inspections(principal: Principal = Depends(fleet_staff)):
    with Session() as db:
        query = select(VehicleInspection).order_by(VehicleInspection.created_at.desc())
        if principal.role == "driver":
            query = query.where(VehicleInspection.inspector_id == principal.subject)
        inspections = db.scalars(query).all()
        return [{"id": row.id, "vehicle_id": row.vehicle_id, "inspector_id": row.inspector_id,
                 "odometer_km": row.odometer_km, "checklist": row.checklist,
                 "notes": row.notes, "created_at": row.created_at} for row in inspections]


@app.get("/fleet/work-orders")
def list_work_orders(principal: Principal = Depends(workshop_staff), status_filter: str | None = None):
    if status_filter is not None and status_filter not in {"open", "in_progress", "completed"}:
        raise HTTPException(422, "Invalid work order status")
    with Session() as db:
        query = select(WorkOrder).order_by(WorkOrder.created_at.desc())
        if status_filter:
            query = query.where(WorkOrder.status == status_filter)
        rows = db.scalars(query).all()
        result = []
        for row in rows:
            defect = db.get(Defect, row.defect_id)
            result.append({"id": row.id, "vehicle_id": row.vehicle_id, "defect_id": row.defect_id,
                           "description": defect.description, "severity": defect.severity,
                           "status": row.status, "assigned_to": row.assigned_to,
                           "created_at": row.created_at, "completed_at": row.completed_at})
        return result


@app.patch("/fleet/work-orders/{work_order_id}")
def update_work_order(work_order_id: str, payload: WorkOrderPatch,
                      principal: Principal = Depends(workshop_staff)):
    values = payload.model_dump(exclude_unset=True)
    if not values or any(value is None for value in values.values()):
        raise HTTPException(422, "Provide a non-null status or assignee")
    with Session.begin() as db:
        order = db.get(WorkOrder, work_order_id)
        if order is None:
            raise HTTPException(404, "Work order not found")
        if order.status == "completed" and values.get("status", "completed") != "completed":
            raise HTTPException(409, "Completed work orders cannot be reopened")
        for key, value in values.items():
            setattr(order, key, value)
        if values.get("status") == "completed":
            order.completed_at = datetime.now(timezone.utc)
        record_audit(db, principal.subject, "work_order.updated", "work_order", order.id,
                     fields=sorted(values), status=order.status)
    return {"id": order.id, "vehicle_id": order.vehicle_id, "defect_id": order.defect_id,
            "status": order.status, "assigned_to": order.assigned_to,
            "completed_at": order.completed_at}


@app.post("/fleet/knowledge/documents", status_code=201)
def ingest_knowledge_document(payload: KnowledgeDocumentIn,
                              principal: Principal = Depends(administrator)):
    from knowledge import persist_chunks

    valid_roles = {"admin", "driver", "mechanic"}
    if not payload.allowed_roles or not set(payload.allowed_roles) <= valid_roles:
        raise HTTPException(422, "allowed_roles must contain fleet roles")
    document = MaintenanceKnowledgeDoc(
        id=str(uuid4()), slug=payload.slug, title=payload.title,
        allowed_roles=payload.allowed_roles, created_by=principal.subject)
    try:
        with Session.begin() as db:
            db.add(document)
            db.flush()
            chunk_count = persist_chunks(db, document, payload.content)
            record_audit(db, principal.subject, "knowledge.document.ingested", "knowledge_document",
                         document.id, slug=document.slug, chunks=chunk_count)
    except IntegrityError as error:
        raise HTTPException(409, "Knowledge document slug already exists") from error
    return {"id": document.id, "slug": document.slug, "title": document.title,
            "allowed_roles": document.allowed_roles, "chunk_count": chunk_count}


@app.get("/fleet/knowledge/documents")
def list_knowledge_documents(principal: Principal = Depends(fleet_staff)):
    with Session() as db:
        documents = db.scalars(select(MaintenanceKnowledgeDoc).order_by(MaintenanceKnowledgeDoc.title)).all()
        return [{"id": row.id, "slug": row.slug, "title": row.title,
                 "created_at": row.created_at}
                for row in documents if principal.role in row.allowed_roles]


@app.post("/fleet/knowledge/query")
def query_maintenance_knowledge(payload: KnowledgeQueryIn,
                                principal: Principal = Depends(fleet_staff)):
    import time
    from knowledge import hybrid_search, is_prompt_injection

    started = time.perf_counter()
    query_id = str(uuid4())
    with Session.begin() as db:
        if is_prompt_injection(payload.question):
            record_audit(db, principal.subject, "knowledge.query.refused.injection",
                         "knowledge_query", query_id)
            return {"answer": "Yêu cầu chứa chỉ dẫn không được phép nên đã bị từ chối.",
                    "citations": [], "refused": True, "reason": "prompt_injection",
                    "metrics": {"latency_ms": round((time.perf_counter() - started) * 1000),
                                "embedding_tokens": 0, "llm_tokens": 0,
                                "estimated_cost_usd": 0.0}}

        docs = db.scalars(select(MaintenanceKnowledgeDoc)).all()
        accessible_ids = [row.id for row in docs if principal.role in row.allowed_roles]
        results = hybrid_search(db, document_ids=accessible_ids,
                                question=payload.question, top_k=payload.top_k)
        best = results[0] if results else None
        if best is None or best["score"] < settings.rag_min_score:
            record_audit(db, principal.subject, "knowledge.query.refused.insufficient",
                         "knowledge_query", query_id,
                         best_score=best["score"] if best else None)
            return {"answer": "Chưa tìm thấy tài liệu bảo trì đủ liên quan để trả lời.",
                    "citations": [], "refused": True, "reason": "insufficient_evidence",
                    "metrics": {"latency_ms": round((time.perf_counter() - started) * 1000),
                                "embedding_tokens": len(payload.question.split()), "llm_tokens": 0,
                                "estimated_cost_usd": 0.0}}

        citations = [{"slug": row["slug"], "title": row["title"],
                      "chunk_index": row["chunk_index"], "score": row["score"]}
                     for row in results[:3]]
        record_audit(db, principal.subject, "knowledge.query.answered", "knowledge_query",
                     query_id, citations=[row["slug"] for row in citations])
        elapsed = round((time.perf_counter() - started) * 1000)
        return {"answer": best["content"], "citations": citations,
                "refused": False, "reason": None,
                "metrics": {"latency_ms": elapsed,
                            "embedding_tokens": len(payload.question.split()),
                            "llm_tokens": 0, "estimated_cost_usd": 0.0}}


@app.post("/fleet/analytics/rebuild")
def rebuild_maintenance_data_mart(payload: DailyFactRebuildIn,
                                  principal: Principal = Depends(administrator)):
    if payload.end_date < payload.start_date:
        raise HTTPException(422, "end_date must be on or after start_date")
    if (payload.end_date - payload.start_date).days > 365:
        raise HTTPException(422, "A rebuild can cover at most 366 calendar days")
    from etl import rebuild_daily_facts

    with Session.begin() as db:
        rows = rebuild_daily_facts(db, payload.start_date, payload.end_date)
        record_audit(db, principal.subject, "maintenance_data_mart.rebuilt", "data_mart",
                     f"{payload.start_date}:{payload.end_date}", rows=rows)
    return {"start_date": payload.start_date, "end_date": payload.end_date,
            "vehicle_day_rows": rows, "idempotent": True}


@app.get("/fleet/analytics/daily")
def read_daily_maintenance_facts(start_date: date, end_date: date,
                                 principal: Principal = Depends(fleet_staff)):
    if end_date < start_date or (end_date - start_date).days > 365:
        raise HTTPException(422, "Provide an ordered range of at most 366 calendar days")
    with Session() as db:
        rows = db.execute(select(MaintenanceDailyFact, Vehicle.fleet_number)
                          .join(Vehicle, Vehicle.id == MaintenanceDailyFact.vehicle_id)
                          .where(MaintenanceDailyFact.report_date.between(start_date, end_date))
                          .order_by(MaintenanceDailyFact.report_date, Vehicle.fleet_number)).all()
        return [{"report_date": fact.report_date, "vehicle_id": fact.vehicle_id,
                 "fleet_number": fleet_number, "inspections_count": fact.inspections_count,
                 "defects_count": fact.defects_count,
                 "critical_defects_count": fact.critical_defects_count,
                 "work_orders_created": fact.work_orders_created,
                 "work_orders_completed": fact.work_orders_completed,
                 "computed_at": fact.computed_at}
                for fact, fleet_number in rows]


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
    expired = False
    with Session.begin() as db:
        hold = owned_hold(db, hold_id, principal, lock=True)
        if hold.status == "booked":
            return {"hold_id": hold_id, "status": "booked"}
        if hold.status == "held" and hold.expires_at <= datetime.now(timezone.utc):
            expire_hold(db, hold, datetime.now(timezone.utc))
            expired = True
        elif hold.status != "held":
            raise HTTPException(409, "Hold is expired or no longer active")
        else:
            hold.status = "booked"
            record_audit(db, principal.subject, "hold.confirmed", "hold", hold.id)
    if expired:
        raise HTTPException(409, "Hold is expired or no longer active")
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
