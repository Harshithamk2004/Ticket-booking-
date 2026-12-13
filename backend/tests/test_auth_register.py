"""POST /api/auth/register"""

VALID_USER = {"name": "Harshitha", "email": "harshithakrishna2004@gmail.com", "password": "Harshithagowda@31"}

def test_register_creates_user_and_returns_public_profile(client):
    response = client.post("/api/auth/register", json=VALID_USER)

    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["name"] == "Harshitha"
    assert body["email"] == "harshithakrishna2004@gmail.com"
    assert body["role"] == "user"


def test_register_never_returns_the_password(client):
    body = client.post("/api/auth/register", json=VALID_USER).json()

    assert "password" not in body
    assert "password_hash" not in body


def test_register_rejects_duplicate_email(client):
    client.post("/api/auth/register", json=VALID_USER)

    response = client.post("/api/auth/register", json=VALID_USER)

    assert response.status_code == 409
    assert response.json()["detail"] == "Email is already registered"


def test_register_treats_email_case_insensitively(client):
    client.post("/api/auth/register", json=VALID_USER)

    response = client.post(
        "/api/auth/register", json={**VALID_USER, "email": "harshithakrishna2004@gmail.com"}
    )

    assert response.status_code == 409


def test_register_rejects_invalid_email(client):
    response = client.post("/api/auth/register", json={**VALID_USER, "email": "not-an-email"})

    assert response.status_code == 422


def test_register_rejects_short_password(client):
    response = client.post("/api/auth/register", json={**VALID_USER, "password": "short"})

    assert response.status_code == 422


def test_register_cannot_self_assign_admin_role(client):
    response = client.post("/api/auth/register", json={**VALID_USER, "role": "admin"})

    assert response.status_code == 201
    assert response.json()["role"] == "user"
