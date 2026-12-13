"""Shared pytest fixtures.

Every test gets a fresh SQLite database file in a temp directory, so tests
are isolated from each other and from the developer's local database.
Time is controlled through a ``FrozenClock`` so date-based rules (upcoming
events, past events, cancellation deadlines) are deterministic.
"""
import os
from datetime import datetime, timedelta, timezone

# Cheap password hashing in tests; must be set before the app is imported.
os.environ.setdefault("BCRYPT_ROUNDS", "4")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402
from app.models import Role, User  # noqa: E402

NOW = datetime(2027, 1, 1, 10, 0, tzinfo=timezone.utc)


class FrozenClock:
    """A clock tests can move forward explicitly."""

    def __init__(self, now: datetime):
        self._now = now

    def now(self) -> datetime:
        return self._now

    def advance(self, **delta) -> None:
        self._now += timedelta(**delta)


@pytest.fixture
def clock():
    return FrozenClock(NOW)


@pytest.fixture
def app(tmp_path, clock):
    return create_app(database_url=f"sqlite:///{tmp_path / 'test.db'}", clock=clock)


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def make_user(client, app):
    """Register a user (optionally promoted to admin) and return auth headers."""
    counter = {"n": 0}

    def _make(role: Role = Role.USER, name: str | None = None) -> dict[str, str]:
        counter["n"] += 1
        email = f"user{counter['n']}@example.com"
        client.post(
            "/api/auth/register",
            json={"name": name or f"User {counter['n']}", "email": email, "password": "password123"},
        )
        if role == Role.ADMIN:
            with app.state.session_factory() as db:
                user = db.query(User).filter_by(email=email).one()
                user.role = Role.ADMIN
                db.commit()
        token = client.post(
            "/api/auth/login", json={"email": email, "password": "password123"}
        ).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _make


@pytest.fixture
def admin_headers(make_user):
    return make_user(Role.ADMIN)


@pytest.fixture
def user_headers(make_user):
    return make_user()


def event_payload(**overrides) -> dict:
    """A valid event request body, one week after the frozen 'now'."""
    payload = {
        "event_code": "ROCK-2027",
        "name": "Rock Night",
        "venue": "Palace Grounds, Bangalore",
        "category": "concert",
        "starts_at": (NOW + timedelta(days=7)).isoformat(),
        "ticket_price": 1500.00,
        "seats_available": 100,
    }
    payload.update(overrides)
    return payload


def create_event(client, headers, **overrides) -> dict:
    """Create an event through the API and return its JSON body."""
    response = client.post("/api/events", json=event_payload(**overrides), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()
