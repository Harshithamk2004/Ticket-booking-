"""User registration and authentication use cases."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import AuthenticationError, ConflictError
from app.models import User
from app.security import create_access_token, hash_password, verify_password


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    def register(self, name: str, email: str, password: str) -> User:
        """Create a regular (non-admin) user. Emails are stored lower-cased."""
        email = email.lower()
        if self._find_by_email(email):
            raise ConflictError("Email is already registered")

        user = User(name=name, email=email, password_hash=hash_password(password))
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def login(self, email: str, password: str) -> tuple[User, str]:
        """Return the user and a fresh access token, or raise AuthenticationError.

        The same message is used for unknown email and wrong password so the
        endpoint does not reveal which emails are registered.
        """
        user = self._find_by_email(email.lower())
        if user is None or not verify_password(password, user.password_hash):
            raise AuthenticationError("Invalid email or password")
        return user, create_access_token(user.id, user.role.value)

    def _find_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))
