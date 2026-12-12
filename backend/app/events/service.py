from psycopg.errors import ForeignKeyViolation
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.bookings.models import Booking
from app.events.models import Event
from app.events.repository import save_event
from app.events.schemas import EventCreate, EventResponse, EventUpdate


class EventCapacityExceeded(Exception):
    pass


def check_event_capacity(session: Session, event_id: int, available_seats: int) -> None:
    """Check proposed availability while the caller holds the event row lock."""
    confirmed_tickets = session.scalar(
        select(func.coalesce(func.sum(Booking.tickets), 0))
        .where(Booking.event_id == event_id, Booking.status == "confirmed")
    )
    if available_seats + confirmed_tickets > 2_147_483_647:
        raise EventCapacityExceeded("Available seats and confirmed tickets would exceed the capacity limit.")


def create_event(session: Session, request: EventCreate) -> EventResponse:
    return _persist_event(session, Event(**request.model_dump()))


class StaleSeatCount(Exception):
    pass


def update_event(session: Session, event_id: int, request: EventUpdate) -> EventResponse | None:
    event = session.get(Event, event_id, with_for_update=True)
    if event is None:
        return None

    changes = request.copy()
    observed_seats = changes.pop("available_seats", None)
    if observed_seats is not None and observed_seats != event.available_seats:
        raise StaleSeatCount("Seat availability has changed. Refresh the event before saving.")

    for field, value in changes.items():
        setattr(event, field, value)
    return _persist_event(session, event)


def _persist_event(session: Session, event: Event) -> EventResponse:
    try:
        save_event(session, event)
        response = EventResponse.model_validate(event)
        session.commit()
    except Exception:
        session.rollback()
        raise
    return response


class EventHasBookings(Exception):
    pass


def delete_event(session: Session, event_id: int) -> bool:
    statement = delete(Event).where(Event.id == event_id).returning(Event.id)
    try:
        deleted_id = session.scalar(statement)
        session.commit()
    except IntegrityError as error:
        session.rollback()
        if isinstance(error.orig, ForeignKeyViolation) and error.orig.diag.constraint_name == "fk_bookings_event":
            raise EventHasBookings from error
        raise
    except Exception:
        session.rollback()
        raise
    return deleted_id is not None
