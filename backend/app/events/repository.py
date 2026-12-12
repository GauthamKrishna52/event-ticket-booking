from collections.abc import Sequence
from datetime import datetime

from psycopg.errors import UniqueViolation
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.events.models import Event


def find_upcoming_events(session: Session, now: datetime) -> Sequence[Event]:
    query = select(Event).where(Event.starts_at > now).order_by(Event.starts_at, Event.id)
    return session.scalars(query).all()


class EventCodeAlreadyExists(Exception):
    pass


def insert_event(session: Session, event: Event) -> None:
    session.add(event)
    try:
        session.flush()
    except IntegrityError as error:
        if (
            isinstance(error.orig, UniqueViolation)
            and error.orig.diag.constraint_name == "uq_events_code"
        ):
            raise EventCodeAlreadyExists from error
        raise
