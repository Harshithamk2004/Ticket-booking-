"""PUT /api/events/{id} (admin only).

Updates are partial: only the fields sent are changed. Seat counts are not
editable here; they change through bookings and POST /add-seats.
"""
from tests.conftest import event_payload


def create(client, headers, **overrides):
    return client.post("/api/events", json=event_payload(**overrides), headers=headers).json()


def test_admin_can_update_event_details(client, admin_headers):
    event = create(client, admin_headers)

    response = client.put(
        f"/api/events/{event['id']}",
        json={"name": "Rock Night II", "venue": "Bhartiya City", "ticket_price": 1800},
        headers=admin_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Rock Night II"
    assert body["venue"] == "Bhartiya City"
    assert body["ticket_price"] == 1800.0
    # untouched fields keep their values
    assert body["event_code"] == "ROCK-2027"
    assert body["category"] == "concert"
    assert body["seats_available"] == 100


def test_update_is_persisted(client, admin_headers):
    event = create(client, admin_headers)
    client.put(f"/api/events/{event['id']}", json={"category": "theatre"}, headers=admin_headers)

    fetched = client.get(f"/api/events/{event['id']}", headers=admin_headers).json()

    assert fetched["category"] == "theatre"


def test_regular_user_cannot_update_event(client, admin_headers, user_headers):
    event = create(client, admin_headers)

    response = client.put(f"/api/events/{event['id']}", json={"name": "X"}, headers=user_headers)

    assert response.status_code == 403


def test_update_requires_authentication(client, admin_headers):
    event = create(client, admin_headers)

    assert client.put(f"/api/events/{event['id']}", json={"name": "X"}).status_code == 401


def test_updating_unknown_event_returns_404(client, admin_headers):
    response = client.put("/api/events/999", json={"name": "X"}, headers=admin_headers)

    assert response.status_code == 404


def test_update_to_an_existing_event_code_is_rejected(client, admin_headers):
    create(client, admin_headers, event_code="TAKEN")
    event = create(client, admin_headers, event_code="MINE")

    response = client.put(
        f"/api/events/{event['id']}", json={"event_code": " taken "}, headers=admin_headers
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Event code 'TAKEN' already exists"
    unchanged = client.get(f"/api/events/{event['id']}", headers=admin_headers).json()
    assert unchanged["event_code"] == "MINE"


def test_event_may_keep_its_own_code_on_update(client, admin_headers):
    event = create(client, admin_headers)

    response = client.put(
        f"/api/events/{event['id']}",
        json={"event_code": "rock-2027", "name": "Renamed"},
        headers=admin_headers,
    )

    assert response.status_code == 200


def test_update_cannot_move_event_into_the_past(client, admin_headers):
    event = create(client, admin_headers)

    response = client.put(
        f"/api/events/{event['id']}",
        json={"starts_at": "2026-06-01T10:00:00Z"},
        headers=admin_headers,
    )

    assert response.status_code == 400


def test_seats_cannot_be_changed_through_update(client, admin_headers):
    event = create(client, admin_headers)

    response = client.put(
        f"/api/events/{event['id']}", json={"seats_available": 5000}, headers=admin_headers
    )

    assert response.status_code == 422


def test_update_validates_fields(client, admin_headers):
    event = create(client, admin_headers)

    response = client.put(
        f"/api/events/{event['id']}", json={"ticket_price": -10}, headers=admin_headers
    )

    assert response.status_code == 422


def test_update_rejects_explicit_nulls(client, admin_headers):
    event = create(client, admin_headers)

    response = client.put(f"/api/events/{event['id']}", json={"name": None}, headers=admin_headers)

    assert response.status_code == 422
