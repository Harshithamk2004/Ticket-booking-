"""Command-line admin tasks.

Usage:
    python -m app.cli create-admin --email admin@example.com --name Admin --password secret123

If the email already belongs to a user, that user is promoted to admin and
keeps their password. Otherwise a new admin user is created.
"""
import argparse
import sys
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Base, build_engine, build_session_factory
from app.models import Role, User
from app.security import hash_password


def create_admin(db: Session, email: str, name: str | None, password: str | None) -> User:
    email = email.lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        if not name or not password:
            raise ValueError("--name and --password are required when creating a new user")
        user = User(name=name, email=email, password_hash=hash_password(password))
        db.add(user)
    user.role = Role.ADMIN
    db.commit()
    return user


def _default_session_factory() -> Callable[[], Session]:
    engine = build_engine(get_settings().database_url)
    Base.metadata.create_all(engine)
    return build_session_factory(engine)


def main(argv: list[str] | None = None, session_factory: Callable[[], Session] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    admin = commands.add_parser("create-admin", help="create or promote an admin user")
    admin.add_argument("--email", required=True)
    admin.add_argument("--name")
    admin.add_argument("--password")
    args = parser.parse_args(argv)

    factory = session_factory or _default_session_factory()
    with factory() as db:
        try:
            user = create_admin(db, args.email, args.name, args.password)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
    print(f"{user.email} is now an admin")
    return 0


if __name__ == "__main__":
    sys.exit(main())
