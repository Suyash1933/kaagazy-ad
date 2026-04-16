"""
Domain-level exceptions for the service layer.

Service methods raise these instead of HTTPException, keeping HTTP concerns
out of business logic. exceptions.py registers handlers that convert each
subclass to its corresponding HTTP status code.
"""


class DomainError(Exception):
    """400 — generic domain rule violation."""

    status_code: int = 400

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class NotFoundError(DomainError):
    """404 — requested resource does not exist."""

    status_code = 404


class ConflictError(DomainError):
    """409 — operation violates a uniqueness or state constraint."""

    status_code = 409


class ForbiddenError(DomainError):
    """403 — authenticated user lacks permission for this operation."""

    status_code = 403


class AuthenticationError(DomainError):
    """401 — request cannot be authenticated."""

    status_code = 401


class DomainValidationError(DomainError):
    """422 — input passes structural validation but fails domain rules."""

    status_code = 422
