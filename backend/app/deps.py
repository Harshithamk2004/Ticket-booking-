"""Reusable FastAPI dependencies for authentication and authorisation."""
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.errors import AuthenticationError
from app.models import User
from app.security import InvalidTokenError, decode_access_token

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the user from the ``Authorization: Bearer <token>`` header."""
    if credentials is None:
        raise AuthenticationError("Not authenticated")
    try:
        claims = decode_access_token(credentials.credentials)
        user_id = int(claims["sub"])
    except (InvalidTokenError, KeyError, ValueError):
        raise AuthenticationError("Invalid or expired token")

    user = db.get(User, user_id)
    if user is None:
        raise AuthenticationError("Invalid or expired token")
    return user
