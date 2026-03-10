"""Envelope types for all API responses."""
from datetime import datetime, timezone
from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ErrorDetail(BaseModel):
    field: Optional[str] = None
    value: Optional[Any] = None


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: Optional[ErrorDetail] = None


class BaseAPIResponse(BaseModel, Generic[T]):
    """Standard API envelope. All endpoints return this wrapper."""
    success: bool
    data: Optional[T] = None
    error: Optional[ErrorResponse] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
