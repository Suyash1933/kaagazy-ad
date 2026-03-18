"""
Domain-level exceptions for the service layer.

Service methods raise these instead of HTTPException, keeping HTTP concerns
out of business logic. The FastAPI exception handler in exceptions.py converts
them to the appropriate HTTP responses.
"""


class DomainError(Exception):
    """Base class for all service-layer errors."""
    status_code: int = 400

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class NotFoundError(DomainError):
    """Raised when a requested resource does not exist."""
    status_code = 404


class ConflictError(DomainError):
    """Raised when an operation violates a uniqueness or state constraint."""
    status_code = 409
