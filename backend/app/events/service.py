from psycopg.errors import ForeignKeyViolation
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.events.models import Event
from app.events.repository import save_event
from app.events.schemas import EventCreate, EventResponse


def create_event(session: Session, request: EventCreate) -> EventResponse:
    return _persist_event(session, Event(**request.model_dump()))


def update_event(session: Session, event_id: int, request: EventCreate) -> EventResponse | None:
    event = session.get(Event, event_id, with_for_update=True)
    if event is None:
        return None

    for field, value in request.model_dump().items():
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
