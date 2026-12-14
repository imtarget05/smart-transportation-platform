"""Idempotently load synthetic bus-maintenance knowledge for the RAG demo."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select

from app import MaintenanceKnowledgeDoc, Session
from knowledge import persist_chunks


SAMPLE_DOCS = [
    {
        "slug": "brake-warning-response",
        "title": "Brake warning response",
        "content": (
            "When a brake warning light remains on during a pre-trip inspection, do not dispatch the bus. "
            "Record the warning and odometer in the vehicle inspection. The system opens a high-priority work order. "
            "A qualified mechanic must inspect the brake fluid level, air pressure, warning sensor, and service brakes. "
            "Return the vehicle to service only after the mechanic records a completed work order and a clear brake check."
        ),
    },
    {
        "slug": "daily-bus-inspection",
        "title": "Daily bus inspection checklist",
        "content": (
            "Before dispatch, drivers check service brakes, parking brake, tires, exterior lights, mirrors, doors, "
            "emergency equipment, leaks, and the odometer. Record every checklist result. Describe each defect clearly "
            "and select a severity. Critical safety defects require the vehicle to remain out of service until repaired."
        ),
    },
    {
        "slug": "work-order-closeout",
        "title": "Workshop work-order closeout",
        "content": (
            "A mechanic assigns an open work order to a named technician and moves it to in progress when work begins. "
            "After repair, verify the affected system, add the maintenance record, and mark the work order completed. "
            "Completed work orders are immutable in the demo and cannot be reopened; a new inspection should record a new defect."
        ),
    },
]


def seed() -> int:
    inserted = 0
    with Session.begin() as db:
        for item in SAMPLE_DOCS:
            if db.scalar(select(MaintenanceKnowledgeDoc.id).where(
                    MaintenanceKnowledgeDoc.slug == item["slug"])):
                continue
            document = MaintenanceKnowledgeDoc(
                id=str(uuid4()), slug=item["slug"], title=item["title"],
                allowed_roles=["admin", "driver", "mechanic"], created_by="demo-seed")
            db.add(document)
            db.flush()
            persist_chunks(db, document, item["content"])
            inserted += 1
    return inserted


if __name__ == "__main__":
    print(f"Inserted {seed()} new maintenance knowledge documents.")
