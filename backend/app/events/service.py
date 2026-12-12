from sqlalchemy.orm import Session

from app.events.models import Event
from app.events.repository import insert_event
from app.events.schemas import EventCreate, EventResponse


def create_event(session: Session, request: EventCreate) -> EventResponse:
    event = Event(**request.model_dump())
    try:
        insert_event(session, event)
        response = EventResponse.model_validate(event)
        session.commit()
    except Exception:
        session.rollback()
        raise
    return response
