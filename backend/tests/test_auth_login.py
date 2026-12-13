"""POST /api/auth/login and token-protected access."""
import jwt

from app.config import get_settings

USER = {"name": "Harshitha", "email": "harshithakrishna2004@gmail.com", "password": "Harshithagowda@31"}


def register(client, **overrides):
    return client.post("/api/auth/register", json={**USER, **overrides})


def login(client, email=USER["email"], password=USER["password"]):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_login_returns_bearer_token_and_user(client):
    register(client)

    response = login(client)

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == USER["email"]


def test_login_token_carries_user_id_and_role(client):
    user_id = register(client).json()["id"]
    token = login(client).json()["access_token"]

    settings = get_settings()
    claims = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])

    assert claims["sub"] == str(user_id)
    assert claims["role"] == "user"
    assert "exp" in claims


def test_login_is_case_insensitive_on_email(client):
    register(client)

    assert login(client, email="harshithakrishna2004@gmail.com").status_code == 200


def test_login_rejects_wrong_password(client):
    register(client)

    response = login(client, password="wrong-password")

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_login_rejects_unknown_email_with_same_message(client):
    response = login(client, email="nobody@example.com")

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_me_requires_a_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_rejects_a_garbage_token(client):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.jwt"})

    assert response.status_code == 401


def test_me_rejects_an_expired_token(client):
    from datetime import datetime, timedelta, timezone

    user_id = register(client).json()["id"]
    settings = get_settings()
    expired = jwt.encode(
        {"sub": str(user_id), "role": "user", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"})

    assert response.status_code == 401


def test_me_returns_the_logged_in_user(client):
    register(client)
    token = login(client).json()["access_token"]

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["email"] == USER["email"]
