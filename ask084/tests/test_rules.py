"""Unit tests for pure rules. No database needed."""
from decimal import Decimal
from app.services.ride_service import cancellation_fee_for, driver_share
from app.services.ride_state import can_transition, ALLOWED
from app.services.tracking import driver_position


def test_free_cancel_while_requested():
    assert cancellation_fee_for("REQUESTED", None) == Decimal("0.00")


def test_free_cancel_within_two_minutes():
    assert cancellation_fee_for("DRIVER_ARRIVING", 119) == Decimal("0.00")
    assert cancellation_fee_for("MATCHED", 120) == Decimal("0.00")


def test_fee_after_two_minutes():
    assert cancellation_fee_for("DRIVER_ARRIVING", 121) == Decimal("5.00")


def test_driver_share_is_80_percent():
    assert driver_share("64.81") == Decimal("51.85")     # 51.848 rounds up
    assert driver_share("100.00") == Decimal("80.00")


def test_allowed_transitions():
    chain = ["REQUESTED", "MATCHED", "DRIVER_ARRIVING", "IN_PROGRESS", "COMPLETED"]
    for a, b in zip(chain, chain[1:]):
        assert can_transition(a, b)
    for s in ("REQUESTED", "MATCHED", "DRIVER_ARRIVING"):
        assert can_transition(s, "CANCELLED")


def test_forbidden_transitions():
    assert not can_transition("IN_PROGRESS", "CANCELLED")      # no cancel during a trip
    assert not can_transition("REQUESTED", "IN_PROGRESS")      # no skipping states
    assert not can_transition("COMPLETED", "REQUESTED")
    assert not ALLOWED["COMPLETED"] and not ALLOWED["CANCELLED"]


def test_tracking_start_middle_end():
    start = driver_position(24.0, 102.0, 24.1, 102.0, 0, travel_seconds=30)
    mid = driver_position(24.0, 102.0, 24.1, 102.0, 15, travel_seconds=30)
    end = driver_position(24.0, 102.0, 24.1, 102.0, 40, travel_seconds=30)
    assert start["percent"] == 0 and not start["arrived"]
    assert mid["percent"] == 50 and 5 < mid["remaining_km"] < 6
    assert end["arrived"] and end["remaining_km"] == 0 and end["eta_seconds"] == 0
