from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr


class BookingCreate(BaseModel):
    seat_id: int
    user_email: EmailStr


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    seat_id: int
    user_email: str
    idempotency_key: str
    created_at: datetime


class SeatResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    seat_number: str
    status: str


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    venue: str