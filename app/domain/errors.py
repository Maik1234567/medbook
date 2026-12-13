"""Domain exception hierarchy. The API layer turns them into HTTP responses."""
from __future__ import annotations

from typing import Any, Optional


class DomainError(Exception):
    code = "domain_error"
    http_status = 400

    def __init__(self, message: str, details: Optional[dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationError(DomainError):
    code = "validation_error"
    http_status = 400


class AuthenticationError(DomainError):
    code = "unauthorized"
    http_status = 401


class PermissionDenied(DomainError):
    code = "forbidden"
    http_status = 403


class NotFoundError(DomainError):
    code = "not_found"
    http_status = 404


class ConflictError(DomainError):
    code = "conflict"
    http_status = 409


class InvalidTransitionError(DomainError):
    code = "invalid_transition"
    http_status = 409


class BookingRejected(DomainError):
    """The booking was rejected by one of the validators in the chain."""
    code = "booking_rejected"
    http_status = 409
