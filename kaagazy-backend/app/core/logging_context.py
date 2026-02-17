"""Request-scoped context variables for structured logging."""

from contextvars import ContextVar

_request_id_ctx: ContextVar[str] = ContextVar("request_id", default="")
_user_id_ctx: ContextVar[str] = ContextVar("user_id", default="")


def get_request_id() -> str:
    return _request_id_ctx.get()


def set_request_id(value: str) -> None:
    _request_id_ctx.set(value)


def get_user_id() -> str:
    return _user_id_ctx.get()


def set_user_id(value: str) -> None:
    _user_id_ctx.set(value)
