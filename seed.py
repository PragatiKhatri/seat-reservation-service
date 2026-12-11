from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import Event, Seat

SAMPLE_EVENT_NAME = "Tech & AI Meetup 2026"
SAMPLE_VENUE = "Kolkata Convention Hall"


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        existing_event = db.scalar(
            select(Event).where(Event.name == SAMPLE_EVENT_NAME)
        )
        if existing_event:
            print(f"Event '{SAMPLE_EVENT_NAME}' already exists (id={existing_event.id}). Skipping seed.")
            return

        event = Event(name=SAMPLE_EVENT_NAME, venue=SAMPLE_VENUE)
        db.add(event)
        db.flush()  # event.id generate karne ke liye

        seats = [
            Seat(event_id=event.id, seat_number=f"S{i}", status="AVAILABLE")
            for i in range(1, 11)
        ]
        db.add_all(seats)
        db.commit()
        print(f"Seeded event '{event.name}' (id={event.id}) with 10 AVAILABLE seats (S1-S10).")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()