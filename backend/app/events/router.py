from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.auth.dependencies import require_admin, require_user_id
from app.database import get_session
from app.events.models import Event
from app.events.repository import EventCodeAlreadyExists, find_matching_events, find_upcoming_events
from app.events.schemas import EventCreate, EventResponse, EventSearch
from app.events.service import EventCapacityExceeded, EventHasBookings, create_event, delete_event, update_event


router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=list[EventResponse], dependencies=[Depends(require_user_id)])
def list_events(session: Annotated[Session, Depends(get_session)]) -> Sequence[Event]:
    return find_upcoming_events(session, datetime.now(UTC))


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def add_event(
    request: EventCreate, session: Annotated[Session, Depends(get_session)]
) -> EventResponse:
    try:
        return create_event(session, request)
    except EventCodeAlreadyExists as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An event with this code already exists.",
        ) from error


@router.get("/search", response_model=list[EventResponse], dependencies=[Depends(require_user_id)])
def search_events(
    filters: Annotated[EventSearch, Query()],
    session: Annotated[Session, Depends(get_session)],
) -> Sequence[Event]:
    return find_matching_events(session, filters)


@router.put("/{event_id}", dependencies=[Depends(require_admin)])
def replace_event(
    event_id: int,
    request: EventCreate,
    session: Annotated[Session, Depends(get_session)],
) -> EventResponse:
    try:
        event = update_event(session, event_id, request)
    except EventCapacityExceeded as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except EventCodeAlreadyExists as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An event with this code already exists.",
        ) from error

    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    return event


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def remove_event(event_id: int, session: Annotated[Session, Depends(get_session)]) -> Response:
    try:
        deleted = delete_event(session, event_id)
    except EventHasBookings as error:
        raise HTTPException(status_code=409, detail="This event has booking records.") from error
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
