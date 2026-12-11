from fastapi import Depends, FastAPI, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import Booking, Event, Seat
from app.schemas import BookingCreate, BookingResponse, EventResponse, SeatResponse

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Event Seat Booking API")


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/events", response_model=list[EventResponse])
def list_events(db: Session = Depends(get_db)):
    return db.scalars(select(Event).order_by(Event.id)).all()


@app.get("/events/{event_id}/seats", response_model=list[SeatResponse])
def list_seats(event_id: int, db: Session = Depends(get_db)):
    event = db.scalar(select(Event).where(Event.id == event_id))
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    return db.scalars(
        select(Seat).where(Seat.event_id == event_id).order_by(Seat.id)
    ).all()


@app.post(
    "/bookings",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_booking(
    payload: BookingCreate,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    db: Session = Depends(get_db),
):
    existing_booking = db.scalar(
        select(Booking).where(Booking.idempotency_key == idempotency_key)
    )
    if existing_booking:
        return existing_booking

    seat = db.scalar(
        select(Seat).where(Seat.id == payload.seat_id).with_for_update()
    )
    if not seat:
        db.rollback()
        raise HTTPException(status_code=404, detail="Seat not found")

    if seat.status != "AVAILABLE":
        db.rollback()
        raise HTTPException(status_code=409, detail="Seat is already booked")

    seat.status = "BOOKED"
    new_booking = Booking(
        seat_id=seat.id,
        user_email=payload.user_email,
        idempotency_key=idempotency_key,
    )
    db.add(new_booking)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raced_booking = db.scalar(
            select(Booking).where(Booking.idempotency_key == idempotency_key)
        )
        if raced_booking:
            return raced_booking
        raise HTTPException(status_code=409, detail="Seat is already booked")

    db.refresh(new_booking)
    return new_booking