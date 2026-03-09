"""Request-scoped context variables for structured logging."""

from contextvars import ContextVar

_request_id_ctx: ContextVar[str] = ContextVar("request_id", default="")
_user_id_ctx: ContextVar[str] = ContextVar("user_id", default="")
# PR-A1: IP address propagated into compliance audit log entries
_ip_address_ctx: ContextVar[str] = ContextVar("ip_address", default="")


def get_request_id() -> str:
    return _request_id_ctx.get()


def set_request_id(value: str) -> None:
    _request_id_ctx.set(value)


def get_user_id() -> str:
    return _user_id_ctx.get()


def set_user_id(value: str) -> None:
    _user_id_ctx.set(value)


# PR-A1: IP address helpers — used by compliance audit in service + endpoint layers


def get_ip_address() -> str:
    return _ip_address_ctx.get()


def set_ip_address(value: str) -> None:
    _ip_address_ctx.set(value)
