from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import require_user_id
from app.database import get_session
from app.events.models import Event
from app.events.repository import find_upcoming_events
from app.events.schemas import EventResponse


router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=list[EventResponse], dependencies=[Depends(require_user_id)])
def list_events(session: Annotated[Session, Depends(get_session)]) -> Sequence[Event]:
    return find_upcoming_events(session, datetime.now(UTC))
