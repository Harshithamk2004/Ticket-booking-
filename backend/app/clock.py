"""Time source abstraction.

Business rules depend on "now" (upcoming events, booking cut-off, cancellation
deadline). Injecting the clock keeps those rules testable without sleeping
or patching ``datetime``.
"""
from datetime import datetime, timezone
from typing import Protocol

from fastapi import Request


class Clock(Protocol):
    def now(self) -> datetime: ...


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(timezone.utc)


def get_clock(request: Request) -> Clock:
    return request.app.state.clock
