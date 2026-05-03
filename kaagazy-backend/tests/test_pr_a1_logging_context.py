"""Tests for PR-A1: IP address ContextVar in app/core/logging_context.py.

Covers get/set for all three context variables (request_id, user_id, ip_address),
default values, overwrite semantics, and independence between variables.
"""

import threading
from contextvars import copy_context

import pytest

from app.core.logging_context import (
    get_ip_address,
    get_request_id,
    get_user_id,
    set_ip_address,
    set_request_id,
    set_user_id,
)


# ─────────────────────────────────────────────────────────────────────────────
# IP address context (PR-A1)
# ─────────────────────────────────────────────────────────────────────────────


class TestIPAddressContext:
    def test_default_is_empty_string(self):
        set_ip_address("")
        assert get_ip_address() == ""

    def test_set_and_get_ipv4(self):
        set_ip_address("192.168.1.100")
        assert get_ip_address() == "192.168.1.100"

    def test_set_and_get_ipv6_loopback(self):
        set_ip_address("::1")
        assert get_ip_address() == "::1"

    def test_set_and_get_full_ipv6(self):
        ip = "2001:0db8:85a3:0000:0000:8a2e:0370:7334"
        set_ip_address(ip)
        assert get_ip_address() == ip

    def test_set_empty_string_clears(self):
        set_ip_address("10.0.0.1")
        set_ip_address("")
        assert get_ip_address() == ""

    def test_overwrite_replaces_previous(self):
        set_ip_address("1.2.3.4")
        set_ip_address("5.6.7.8")
        assert get_ip_address() == "5.6.7.8"

    def test_loopback_ipv4(self):
        set_ip_address("127.0.0.1")
        assert get_ip_address() == "127.0.0.1"

    def test_private_range_address(self):
        set_ip_address("10.255.255.254")
        assert get_ip_address() == "10.255.255.254"

    def test_ip_with_port(self):
        # Some proxies surface host:port as the "client"
        set_ip_address("127.0.0.1:8080")
        assert get_ip_address() == "127.0.0.1:8080"

    def test_returns_string_type(self):
        set_ip_address("192.168.0.1")
        assert isinstance(get_ip_address(), str)


# ─────────────────────────────────────────────────────────────────────────────
# Request-ID context
# ─────────────────────────────────────────────────────────────────────────────


class TestRequestIdContext:
    def test_default_is_empty_string(self):
        set_request_id("")
        assert get_request_id() == ""

    def test_set_uuid_string(self):
        rid = "550e8400-e29b-41d4-a716-446655440000"
        set_request_id(rid)
        assert get_request_id() == rid

    def test_overwrite(self):
        set_request_id("first-req")
        set_request_id("second-req")
        assert get_request_id() == "second-req"

    def test_arbitrary_string(self):
        set_request_id("req-abc-123")
        assert get_request_id() == "req-abc-123"

    def test_returns_string_type(self):
        set_request_id("any")
        assert isinstance(get_request_id(), str)


# ─────────────────────────────────────────────────────────────────────────────
# User-ID context
# ─────────────────────────────────────────────────────────────────────────────


class TestUserIdContext:
    def test_default_is_empty_string(self):
        set_user_id("")
        assert get_user_id() == ""

    def test_set_user_id(self):
        set_user_id("user-xyz")
        assert get_user_id() == "user-xyz"

    def test_overwrite(self):
        set_user_id("user-a")
        set_user_id("user-b")
        assert get_user_id() == "user-b"

    def test_uuid_format(self):
        uid = "11111111-1111-1111-1111-111111111111"
        set_user_id(uid)
        assert get_user_id() == uid


# ─────────────────────────────────────────────────────────────────────────────
# Independence — setting one var must not affect the others
# ─────────────────────────────────────────────────────────────────────────────


class TestContextVarIndependence:
    def test_ip_does_not_overwrite_request_id(self):
        set_request_id("req-stable")
        set_ip_address("9.9.9.9")
        assert get_request_id() == "req-stable"

    def test_ip_does_not_overwrite_user_id(self):
        set_user_id("user-stable")
        set_ip_address("8.8.8.8")
        assert get_user_id() == "user-stable"

    def test_request_id_does_not_overwrite_ip(self):
        set_ip_address("3.3.3.3")
        set_request_id("new-req")
        assert get_ip_address() == "3.3.3.3"

    def test_user_id_does_not_overwrite_request_id(self):
        set_request_id("req-x")
        set_user_id("usr-y")
        assert get_request_id() == "req-x"

    def test_all_three_independent(self):
        set_ip_address("1.1.1.1")
        set_request_id("req-123")
        set_user_id("uid-abc")
        assert get_ip_address() == "1.1.1.1"
        assert get_request_id() == "req-123"
        assert get_user_id() == "uid-abc"

    def test_clear_one_leaves_others_intact(self):
        set_ip_address("10.0.0.1")
        set_request_id("req-111")
        set_user_id("usr-222")
        set_ip_address("")
        assert get_request_id() == "req-111"
        assert get_user_id() == "usr-222"
        assert get_ip_address() == ""


# ─────────────────────────────────────────────────────────────────────────────
# Isolation across Python execution contexts (ContextVar scoping)
# ─────────────────────────────────────────────────────────────────────────────


class TestContextVarIsolation:
    def test_child_context_sees_parent_value(self):
        """copy_context() inherits current values — simulates middleware → service call."""
        set_ip_address("parent-ip")
        results = {}

        def _child():
            results["ip"] = get_ip_address()

        ctx = copy_context()
        ctx.run(_child)
        assert results["ip"] == "parent-ip"

    def test_child_mutation_does_not_leak_to_parent(self):
        """Mutation inside a copy_context() does NOT affect the parent scope."""
        set_ip_address("parent-stable")
        results = {}

        def _child():
            set_ip_address("child-mutated")
            results["child_ip"] = get_ip_address()

        ctx = copy_context()
        ctx.run(_child)

        # Parent value unchanged
        assert get_ip_address() == "parent-stable"
        assert results["child_ip"] == "child-mutated"

    def test_thread_has_own_context(self):
        """Each thread starts with the *default* ContextVar value (not the spawning thread's)."""
        set_ip_address("main-thread-ip")
        thread_result = {}

        def _thread_target():
            # Thread context starts fresh — default is ""
            thread_result["ip"] = get_ip_address()

        t = threading.Thread(target=_thread_target)
        t.start()
        t.join()

        assert thread_result["ip"] == ""  # thread sees default, not "main-thread-ip"
