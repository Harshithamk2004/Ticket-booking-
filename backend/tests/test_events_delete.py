"""DELETE /api/events/{id} (admin only)."""
from tests.conftest import event_payload


def create(client, headers, **overrides):
    return client.post("/api/events", json=event_payload(**overrides), headers=headers).json()


def test_admin_can_delete_event(client, admin_headers):
    event = create(client, admin_headers)

    response = client.delete(f"/api/events/{event['id']}", headers=admin_headers)

    assert response.status_code == 204
    assert client.get(f"/api/events/{event['id']}", headers=admin_headers).status_code == 404


def test_regular_user_cannot_delete_event(client, admin_headers, user_headers):
    event = create(client, admin_headers)

    response = client.delete(f"/api/events/{event['id']}", headers=user_headers)

    assert response.status_code == 403
    assert client.get(f"/api/events/{event['id']}", headers=admin_headers).status_code == 200


def test_deleting_unknown_event_returns_404(client, admin_headers):
    assert client.delete("/api/events/999", headers=admin_headers).status_code == 404


def test_event_code_can_be_reused_after_delete(client, admin_headers):
    event = create(client, admin_headers)
    client.delete(f"/api/events/{event['id']}", headers=admin_headers)

    response = client.post("/api/events", json=event_payload(), headers=admin_headers)

    assert response.status_code == 201
