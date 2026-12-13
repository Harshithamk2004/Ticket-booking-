"""Event management use cases."""
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clock import Clock
from app.errors import ConflictError, DomainError, NotFoundError
from app.models import Event
from app.schemas import EventCreate, EventUpdate


class EventService:
    def __init__(self, db: Session, clock: Clock):
        self.db = db
        self.clock = clock

    def create(self, data: EventCreate) -> Event:
        self._ensure_in_future(data.starts_at)
        self._ensure_code_is_free(data.event_code)

        event = Event(**data.model_dump())
        self.db.add(event)
        self._commit_or_conflict(data.event_code)
        self.db.refresh(event)
        return event

    def list_upcoming(self) -> list[Event]:
        """Events that have not started yet, soonest first."""
        query = (
            select(Event)
            .where(Event.starts_at > self.clock.now())
            .order_by(Event.starts_at, Event.id)
        )
        return list(self.db.scalars(query))

    def get(self, event_id: int) -> Event:
        event = self.db.get(Event, event_id)
        if event is None:
            raise NotFoundError("Event not found")
        return event

    def update(self, event_id: int, data: EventUpdate) -> Event:
        event = self.get(event_id)
        changes = data.model_dump(exclude_unset=True)

        if "starts_at" in changes:
            self._ensure_in_future(changes["starts_at"])
        if "event_code" in changes and changes["event_code"] != event.event_code:
            self._ensure_code_is_free(changes["event_code"])

        for field, value in changes.items():
            setattr(event, field, value)
        self._commit_or_conflict(event.event_code)
        self.db.refresh(event)
        return event

    def delete(self, event_id: int) -> None:
        event = self.get(event_id)
        self.db.delete(event)
        self.db.commit()

    # --- rules -------------------------------------------------------------

    def _ensure_in_future(self, starts_at) -> None:
        if starts_at <= self.clock.now():
            raise DomainError("Event date and time must be in the future")

    def _ensure_code_is_free(self, code: str) -> None:
        if self.db.scalar(select(Event.id).where(Event.event_code == code)) is not None:
            raise ConflictError(f"Event code '{code}' already exists")

    def _commit_or_conflict(self, code: str) -> None:
        """Commit, translating a unique-constraint race into a clean 409."""
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ConflictError(f"Event code '{code}' already exists")
