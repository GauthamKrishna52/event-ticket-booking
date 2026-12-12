from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import require_admin, require_user_id
from app.bookings.models import Booking
from app.bookings.schemas import AddSeatsRequest, BookingRequest, BookingResponse
from app.database import get_session
from app.events.models import Event
from app.events.schemas import EventResponse
from app.events.service import EventCapacityExceeded, check_event_capacity


router = APIRouter(tags=["bookings"])


@router.post("/api/events/{event_id}/book", status_code=status.HTTP_201_CREATED)
def book_tickets(
    event_id: int,
    request: BookingRequest,
    user_id: Annotated[int, Depends(require_user_id)],
    session: Annotated[Session, Depends(get_session)],
) -> BookingResponse:
    with session.begin():
        event = session.get(Event, event_id, with_for_update=True)
        if event is None:
            raise HTTPException(status_code=404, detail="Event not found.")

        booked_at = datetime.now(UTC)
        if event.starts_at.timestamp() <= booked_at.timestamp():
            raise HTTPException(status_code=409, detail="The event has already started.")
        if event.available_seats < request.tickets:
            raise HTTPException(status_code=409, detail="Not enough seats available.")

        event.available_seats -= request.tickets
        booking = Booking(
            user_id=user_id,
            event_id=event.id,
            tickets=request.tickets,
            total_price=event.ticket_price * request.tickets,
            booked_at=booked_at,
            status="confirmed",
        )
        session.add(booking)
        session.flush()
        return BookingResponse.model_validate(booking)


@router.post("/api/events/{event_id}/add-seats", dependencies=[Depends(require_admin)])
def add_seats(
    event_id: int,
    request: AddSeatsRequest,
    session: Annotated[Session, Depends(get_session)],
) -> EventResponse:
    try:
        event = session.get(Event, event_id, with_for_update=True)
        if event is None:
            raise HTTPException(status_code=404, detail="Event not found.")
        proposed_seats = event.available_seats + request.seats
        check_event_capacity(session, event.id, proposed_seats)
        event.available_seats = proposed_seats
        response = EventResponse.model_validate(event)
        session.commit()
        return response
    except EventCapacityExceeded as error:
        session.rollback()
        raise HTTPException(status_code=409, detail=str(error)) from error
    except Exception:
        session.rollback()
        raise


@router.get("/api/bookings/me", response_model=list[BookingResponse])
def list_my_bookings(
    user_id: Annotated[int, Depends(require_user_id)],
    session: Annotated[Session, Depends(get_session)],
) -> Sequence[Booking]:
    query = (
        select(Booking)
        .where(Booking.user_id == user_id)
        .order_by(Booking.booked_at.desc(), Booking.id.desc())
    )
    return session.scalars(query).all()


@router.post("/api/bookings/{booking_id}/cancel")
def cancel_booking(
    booking_id: int,
    user_id: Annotated[int, Depends(require_user_id)],
    session: Annotated[Session, Depends(get_session)],
) -> BookingResponse:
    with session.begin():
        query = (
            select(Booking, Event)
            .join(Event, Event.id == Booking.event_id)
            .where(Booking.id == booking_id, Booking.user_id == user_id)
            .with_for_update()
        )
        row = session.execute(query).one_or_none()
        if row is None:
            raise HTTPException(status_code=404, detail="Booking not found.")

        booking, event = row
        if booking.status == "cancelled":
            raise HTTPException(status_code=409, detail="Booking has already been cancelled.")
        if event.starts_at.timestamp() <= datetime.now(UTC).timestamp():
            raise HTTPException(status_code=409, detail="The event has already started.")
        if event.available_seats + booking.tickets > 2_147_483_647:
            raise HTTPException(status_code=409, detail="Available seats would exceed the limit.")

        booking.status = "cancelled"
        event.available_seats += booking.tickets
        return BookingResponse.model_validate(booking)
