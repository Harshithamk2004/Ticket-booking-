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
