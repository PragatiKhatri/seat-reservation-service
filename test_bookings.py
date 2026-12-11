from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import uuid
import pytest
import requests

from app.database import SessionLocal
from app.models import Booking, Event, Seat

BASE_URL = "http://127.0.0.1:8000"


@pytest.fixture
def booking_test_seats():
    db = SessionLocal()
    tag = uuid.uuid4().hex[:8]
    event = Event(name=f"Test Event {tag}", venue="Test Venue")
    db.add(event)
    db.flush()

    seat_concurrent = Seat(event_id=event.id, seat_number=f"C-{tag}", status="AVAILABLE")
    seat_idempotent = Seat(event_id=event.id, seat_number=f"I-{tag}", status="AVAILABLE")
    db.add_all([seat_concurrent, seat_idempotent])
    db.commit()
    db.refresh(seat_concurrent)
    db.refresh(seat_idempotent)

    ids = {
        "event_id": event.id,
        "concurrent_seat_id": seat_concurrent.id,
        "idempotent_seat_id": seat_idempotent.id,
    }
    db.close()

    try:
        yield ids
    finally:
        cleanup_db = SessionLocal()
        try:
            seat_ids = [ids["concurrent_seat_id"], ids["idempotent_seat_id"]]
            cleanup_db.query(Booking).filter(Booking.seat_id.in_(seat_ids)).delete(
                synchronize_session=False
            )
            cleanup_db.query(Seat).filter(Seat.id.in_(seat_ids)).delete(
                synchronize_session=False
            )
            cleanup_db.query(Event).filter(Event.id == ids["event_id"]).delete(
                synchronize_session=False
            )
            cleanup_db.commit()
        finally:
            cleanup_db.close()


def test_concurrent_booking_prevents_double_booking(booking_test_seats):
    seat_id = booking_test_seats["concurrent_seat_id"]
    total_requests = 20

    def send_request(worker_num: int) -> int:
        headers = {
            "Idempotency-Key": f"conc-{worker_num}-{uuid.uuid4().hex[:8]}",
            "Content-Type": "application/json",
        }
        payload = {
            "seat_id": seat_id,
            "user_email": f"buyer{worker_num}@example.com",
        }
        res = requests.post(
            f"{BASE_URL}/bookings", json=payload, headers=headers, timeout=10
        )
        return res.status_code

    with ThreadPoolExecutor(max_workers=total_requests) as pool:
        futures = [pool.submit(send_request, i) for i in range(1, total_requests + 1)]
        statuses = [f.result() for f in as_completed(futures)]

    counts = Counter(statuses)
    assert counts[201] == 1, f"Expected 1x 201, got {counts}"
    assert counts[409] == total_requests - 1, f"Expected 19x 409, got {counts}"


def test_idempotent_retries_return_same_booking_id(booking_test_seats):
    seat_id = booking_test_seats["idempotent_seat_id"]
    idem_key = f"idem-{uuid.uuid4().hex[:10]}"
    payload = {
        "seat_id": seat_id,
        "user_email": "retry@example.com",
    }
    headers = {
        "Idempotency-Key": idem_key,
        "Content-Type": "application/json",
    }

    booking_ids = []
    for _ in range(5):
        res = requests.post(
            f"{BASE_URL}/bookings", json=payload, headers=headers, timeout=10
        )
        assert res.status_code in (200, 201), f"Unexpected status {res.status_code}: {res.text}"
        booking_ids.append(res.json()["id"])

    assert len(set(booking_ids)) == 1, f"Expected same booking ID, got {booking_ids}"