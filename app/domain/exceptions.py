"""Domain-level exceptions translated cleanly by API and UI layers."""

from __future__ import annotations


class HotelError(Exception):
    """Base domain exception with an associated HTTP status code."""

    status_code: int = 400

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class ValidationError(HotelError):
    """Raised when domain invariants or input formats fail."""

    status_code = 422


class NotFoundError(HotelError):
    """Raised when a booking, guest, or catalog item does not exist."""

    status_code = 404


class RoomUnavailableError(HotelError):
    """Raised when no physical rooms remain for the requested dates."""

    status_code = 409


class BookingStateError(HotelError):
    """Raised when an operation is invalid for the booking's current status."""

    status_code = 409
