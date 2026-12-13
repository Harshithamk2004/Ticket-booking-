"""Request / response schemas (the API contract)."""
from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, PlainSerializer

from app.models import Category, Role

def _as_utc(value: datetime) -> datetime:
    """Treat naive datetimes as UTC; convert aware ones to UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


# Reusable field types ------------------------------------------------------

# Money is handled as Decimal internally and serialised as a JSON number.
Money = Annotated[Decimal, PlainSerializer(float, return_type=float)]
Price = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]
# Event codes are compared case-insensitively, so they are stored upper-cased.
EventCode = Annotated[str, Field(min_length=1, max_length=50), AfterValidator(str.upper)]
EventName = Annotated[str, Field(min_length=1, max_length=200)]
Venue = Annotated[str, Field(min_length=1, max_length=200)]
UtcDateTime = Annotated[datetime, AfterValidator(_as_utc)]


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

    event_code: EventCode
    name: EventName
    venue: Venue
    category: Category
    starts_at: UtcDateTime
    ticket_price: Price
    seats_available: int = Field(ge=0)


class EventUpdate(BaseModel):
    """Partial update: only fields present in the request are changed.

    Fields default to None but an explicit ``null`` fails validation, so a
    field is either omitted or given a valid value. Seats are deliberately
    absent: they change only through bookings and the add-seats endpoint.
    """

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    event_code: EventCode = None
    name: EventName = None
    venue: Venue = None
    category: Category = None
    starts_at: UtcDateTime = None
    ticket_price: Price = None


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
