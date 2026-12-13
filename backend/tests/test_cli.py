"""`python -m app.cli create-admin` — bootstraps the first admin account."""
from app.cli import main


def login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_create_admin_creates_a_new_admin_user(client, app, capsys):
    exit_code = main(
        ["create-admin", "--name", "Admin", "--email", "admin@example.com", "--password", "admin-pass-1"],
        session_factory=app.state.session_factory,
    )

    assert exit_code == 0
    assert "admin@example.com is now an admin" in capsys.readouterr().out
    body = login(client, "admin@example.com", "admin-pass-1").json()
    assert body["user"]["role"] == "admin"


def test_create_admin_promotes_an_existing_user_keeping_their_password(client, app):
    client.post(
        "/api/auth/register",
        json={"name": "Yash", "email": "yash@example.com", "password": "original-pass"},
    )

    exit_code = main(
        ["create-admin", "--email", "YASH@example.com"], session_factory=app.state.session_factory
    )

    assert exit_code == 0
    body = login(client, "yash@example.com", "original-pass").json()
    assert body["user"]["role"] == "admin"


def test_create_admin_for_new_email_needs_name_and_password(client, app, capsys):
    exit_code = main(
        ["create-admin", "--email", "new@example.com"], session_factory=app.state.session_factory
    )

    assert exit_code == 1
    assert "--name and --password are required" in capsys.readouterr().err
