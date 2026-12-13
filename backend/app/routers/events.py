"""Event endpoints. All require authentication; writes require admin."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.database import get_db
from app.deps import get_current_user, require_admin
from app.models import Event
from app.schemas import EventCreate, EventOut, EventUpdate
from app.services.event_service import EventService

router = APIRouter(prefix="/api/events", tags=["events"])


def get_event_service(db: Session = Depends(get_db), clock: Clock = Depends(get_clock)) -> EventService:
    return EventService(db, clock)


@router.post(
    "",
    response_model=EventOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_event(payload: EventCreate, service: EventService = Depends(get_event_service)) -> Event:
    return service.create(payload)


@router.get("", response_model=list[EventOut], dependencies=[Depends(get_current_user)])
def list_events(service: EventService = Depends(get_event_service)) -> list[Event]:
    return service.list_upcoming()


@router.get("/{event_id}", response_model=EventOut, dependencies=[Depends(get_current_user)])
def get_event(event_id: int, service: EventService = Depends(get_event_service)) -> Event:
    return service.get(event_id)


@router.put("/{event_id}", response_model=EventOut, dependencies=[Depends(require_admin)])
def update_event(
    event_id: int, payload: EventUpdate, service: EventService = Depends(get_event_service)
) -> Event:
    return service.update(event_id, payload)


@router.delete(
    "/{event_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)]
)
def delete_event(event_id: int, service: EventService = Depends(get_event_service)) -> None:
    service.delete(event_id)
