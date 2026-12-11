"""Unit tests for Protrack GPS helper functions and value parsing."""

from __future__ import annotations

from datetime import timezone

from custom_components.protrack_gps.entity import number, timestamp


def test_number_parsing() -> None:
    """Verify number helper rejects booleans, NaN, inf, and invalid strings."""
    assert number(12.5) == 12.5
    assert number("42") == 42.0
    assert number(0) == 0.0
    assert number(None) is None
    assert number(True) is None
    assert number(False) is None
    assert number("nan") is None
    assert number("inf") is None
    assert number("abc") is None


def test_timestamp_parsing() -> None:
    """Verify timestamp helper converts valid Unix epochs to UTC datetime."""
    dt = timestamp(1700000000)
    assert dt is not None
    assert dt.tzinfo == timezone.utc
    assert timestamp(0) is None
    assert timestamp(100) is None
    assert timestamp(None) is None
