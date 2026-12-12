from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.events.models import Event


def find_upcoming_events(session: Session, now: datetime) -> Sequence[Event]:
    query = select(Event).where(Event.starts_at > now).order_by(Event.starts_at, Event.id)
    return session.scalars(query).all()
