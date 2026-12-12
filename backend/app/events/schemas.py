from datetime import datetime
from decimal import Decimal
from typing import Annotated, Self

from typing_extensions import TypedDict

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime
    ticket_price: Decimal
    available_seats: int


EventCode = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
EventText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
EventCategory = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
TicketPrice = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
SeatCount = Annotated[int, Field(ge=0, le=2_147_483_647, strict=True)]


class EventCreate(BaseModel):
    code: EventCode
    name: EventText
    venue: EventText
    category: EventCategory
    starts_at: AwareDatetime
    ticket_price: TicketPrice
    available_seats: SeatCount


class EventUpdate(TypedDict, total=False):
    code: EventCode
    name: EventText
    venue: EventText
    category: EventCategory
    starts_at: AwareDatetime
    ticket_price: TicketPrice
    available_seats: Annotated[SeatCount, Field(description="Last observed count, used only to detect stale edits.")]


class EventSearch(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] | None = None
    venue: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] | None = None
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] | None = None
    date_from: AwareDatetime | None = None
    date_to: AwareDatetime | None = None
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_ranges(self) -> Self:
        if self.date_from is not None and self.date_to is not None and self.date_from > self.date_to:
            raise ValueError("date_from must be on or before date_to")
        if self.min_price is not None and self.max_price is not None and self.min_price > self.max_price:
            raise ValueError("min_price must be less than or equal to max_price")
        return self
