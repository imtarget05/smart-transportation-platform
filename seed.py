from datetime import datetime, timedelta, timezone
from app import Session, Trip

SEED_ID = "demo-trip-ha-noi-da-nang"

with Session.begin() as db:
    if db.get(Trip, SEED_ID) is None:
        db.add(Trip(id=SEED_ID, origin="Ha Noi", destination="Da Nang",
                    departure_at=datetime.now(timezone.utc) + timedelta(days=1),
                    price_minor=350000, seats=40))
print(SEED_ID)
