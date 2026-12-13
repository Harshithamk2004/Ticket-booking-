"""GET /api/events and GET /api/events/{id}."""
from tests.conftest import NOW, event_payload


def create(client, headers, **overrides):
    return client.post("/api/events", json=event_payload(**overrides), headers=headers).json()


def test_listing_events_requires_authentication(client):
    assert client.get("/api/events").status_code == 401


def test_regular_user_can_list_events(client, admin_headers, user_headers):
    create(client, admin_headers)

    response = client.get("/api/events", headers=user_headers)

    assert response.status_code == 200
    assert [e["event_code"] for e in response.json()] == ["ROCK-2027"]


def test_list_is_empty_when_there_are_no_events(client, user_headers):
    assert client.get("/api/events", headers=user_headers).json() == []


def test_list_is_sorted_by_start_time_soonest_first(client, admin_headers, user_headers):
    create(client, admin_headers, event_code="LATER", starts_at="2027-03-01T10:00:00Z")
    create(client, admin_headers, event_code="SOONER", starts_at="2027-01-05T10:00:00Z")
    create(client, admin_headers, event_code="MIDDLE", starts_at="2027-02-01T10:00:00Z")

    codes = [e["event_code"] for e in client.get("/api/events", headers=user_headers).json()]

    assert codes == ["SOONER", "MIDDLE", "LATER"]


def test_list_only_shows_upcoming_events(client, clock, admin_headers, user_headers):
    create(client, admin_headers, event_code="TOMORROW", starts_at="2027-01-02T10:00:00Z")
    create(client, admin_headers, event_code="NEXT-WEEK", starts_at="2027-01-08T10:00:00Z")

    clock.advance(days=3)  # TOMORROW has now happened

    codes = [e["event_code"] for e in client.get("/api/events", headers=user_headers).json()]

    assert codes == ["NEXT-WEEK"]


def test_event_starting_right_now_is_no_longer_upcoming(client, clock, admin_headers, user_headers):
    create(client, admin_headers, starts_at="2027-01-01T12:00:00Z")

    clock.advance(hours=2)  # exactly the start time

    assert client.get("/api/events", headers=user_headers).json() == []


def test_get_event_by_id(client, admin_headers, user_headers):
    event = create(client, admin_headers)

    response = client.get(f"/api/events/{event['id']}", headers=user_headers)

    assert response.status_code == 200
    assert response.json() == event


def test_get_unknown_event_returns_404(client, user_headers):
    response = client.get("/api/events/999", headers=user_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"
