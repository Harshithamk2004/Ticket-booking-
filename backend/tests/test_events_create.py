"""POST /api/events (admin only)."""
from tests.conftest import event_payload


def test_admin_can_create_event(client, admin_headers):
    response = client.post("/api/events", json=event_payload(), headers=admin_headers)

    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["event_code"] == "ROCK-2027"
    assert body["name"] == "Rock Night"
    assert body["venue"] == "Palace Grounds, Bangalore"
    assert body["category"] == "concert"
    assert body["starts_at"].startswith("2027-01-08T10:00:00")
    assert body["ticket_price"] == 1500.00
    assert body["seats_available"] == 100


def test_create_event_requires_authentication(client):
    response = client.post("/api/events", json=event_payload())

    assert response.status_code == 401


def test_regular_user_cannot_create_event(client, user_headers):
    response = client.post("/api/events", json=event_payload(), headers=user_headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin privileges required"


# --- unique event code ----------------------------------------------------

def test_duplicate_event_code_is_rejected(client, admin_headers):
    client.post("/api/events", json=event_payload(), headers=admin_headers)

    response = client.post(
        "/api/events", json=event_payload(name="Another Show"), headers=admin_headers
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Event code 'ROCK-2027' already exists"


def test_event_code_uniqueness_ignores_case_and_whitespace(client, admin_headers):
    client.post("/api/events", json=event_payload(), headers=admin_headers)

    response = client.post(
        "/api/events", json=event_payload(event_code="  rock-2027 "), headers=admin_headers
    )

    assert response.status_code == 409


def test_event_code_is_stored_normalised(client, admin_headers):
    body = client.post(
        "/api/events", json=event_payload(event_code=" jazz-01 "), headers=admin_headers
    ).json()

    assert body["event_code"] == "JAZZ-01"


def test_rejected_duplicate_does_not_create_an_event(client, admin_headers):
    client.post("/api/events", json=event_payload(), headers=admin_headers)
    client.post("/api/events", json=event_payload(), headers=admin_headers)

    events = client.get("/api/events", headers=admin_headers).json()

    assert len(events) == 1


# --- field validation -----------------------------------------------------

import pytest  # noqa: E402


@pytest.mark.parametrize(
    "overrides",
    [
        {"category": "circus"},
        {"ticket_price": -1},
        {"ticket_price": 10.555},
        {"seats_available": -5},
        {"seats_available": 2.5},
        {"name": ""},
        {"venue": "   "},
        {"event_code": ""},
        {"starts_at": "not-a-date"},
    ],
)
def test_invalid_event_fields_are_rejected(client, admin_headers, overrides):
    response = client.post("/api/events", json=event_payload(**overrides), headers=admin_headers)

    assert response.status_code == 422


def test_event_in_the_past_cannot_be_created(client, admin_headers):
    response = client.post(
        "/api/events",
        json=event_payload(starts_at="2026-12-31T10:00:00Z"),
        headers=admin_headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Event date and time must be in the future"


def test_starts_at_with_offset_is_stored_as_utc(client, admin_headers):
    body = client.post(
        "/api/events",
        json=event_payload(starts_at="2027-01-08T19:30:00+05:30"),
        headers=admin_headers,
    ).json()

    assert body["starts_at"].startswith("2027-01-08T14:00:00")
