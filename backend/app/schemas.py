"""Request / response schemas (the API contract)."""
from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, PlainSerializer, field_validator

from app.models import Category, Role

# Money is handled as Decimal internally and serialised as a JSON number.
Money = Annotated[Decimal, PlainSerializer(float, return_type=float)]


def _as_utc(value: datetime) -> datetime:
    """Treat naive datetimes as UTC; convert aware ones to UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


# --- auth ---------------------------------------------------------------

class RegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: Role


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- events -------------------------------------------------------------

class EventCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    event_code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    venue: str = Field(min_length=1, max_length=200)
    category: Category
    starts_at: datetime
    ticket_price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    seats_available: int = Field(ge=0)

    _normalise_starts_at = field_validator("starts_at")(_as_utc)

    @field_validator("event_code")
    @classmethod
    def _upper_code(cls, value: str) -> str:
        return value.upper()


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: Category
    starts_at: datetime
    ticket_price: Money
    seats_available: int


class EventUpdate(BaseModel):
    """Partial update: only fields present in the request are changed.

    Fields default to None but an explicit ``null`` fails validation, so a
    field is either omitted or given a valid value.
    """

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    event_code: str = Field(default=None, min_length=1, max_length=50)
    name: str = Field(default=None, min_length=1, max_length=200)
    venue: str = Field(default=None, min_length=1, max_length=200)
    category: Category = None
    starts_at: datetime = None
    ticket_price: Decimal = Field(default=None, ge=0, max_digits=10, decimal_places=2)

    _normalise_starts_at = field_validator("starts_at")(_as_utc)

    @field_validator("event_code")
    @classmethod
    def _upper_code(cls, value: str) -> str:
        return value.upper()
