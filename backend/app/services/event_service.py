"""Event management use cases."""
from sqlalchemy.orm import Session

from app.clock import Clock
from app.models import Event
from app.schemas import EventCreate


class EventService:
    def __init__(self, db: Session, clock: Clock):
        self.db = db
        self.clock = clock

    def create(self, data: EventCreate) -> Event:
        event = Event(**data.model_dump())
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event
