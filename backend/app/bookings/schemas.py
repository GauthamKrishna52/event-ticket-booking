from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class BookingRequest(BaseModel):
    tickets: int = Field(strict=True, ge=1, le=2_147_483_647)


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event_id: int
    tickets: int
    total_price: Decimal
    booked_at: datetime
    status: str


class AddSeatsRequest(BaseModel):
    seats: int = Field(strict=True, ge=1, le=2_147_483_647)
