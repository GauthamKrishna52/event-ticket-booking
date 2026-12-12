from collections.abc import Sequence
from datetime import datetime

from psycopg.errors import UniqueViolation
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.events.models import Event
from app.events.schemas import EventSearch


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


def find_matching_events(session: Session, filters: EventSearch) -> Sequence[Event]:
    query = select(Event)
    if filters.name is not None:
        query = query.where(Event.name.icontains(filters.name, autoescape=True))
    if filters.venue is not None:
        query = query.where(Event.venue.icontains(filters.venue, autoescape=True))
    if filters.category is not None:
        query = query.where(func.lower(Event.category) == filters.category.lower())
    if filters.date_from is not None:
        query = query.where(Event.starts_at >= filters.date_from)
    if filters.date_to is not None:
        query = query.where(Event.starts_at <= filters.date_to)
    if filters.min_price is not None:
        query = query.where(Event.ticket_price >= filters.min_price)
    if filters.max_price is not None:
        query = query.where(Event.ticket_price <= filters.max_price)
    return session.scalars(query.order_by(Event.starts_at, Event.id)).all()
