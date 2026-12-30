from decimal import Decimal
import pytest
from app.services.fare import calculate_fare


def test_default_settings_10km():
    # 8.00 + 10 x 2.30 = 31.00
    assert calculate_fare(10, "8.00", "2.30") == Decimal("31.00")


def test_zero_distance_is_base_fee():
    assert calculate_fare(0, "8.00", "2.30") == Decimal("8.00")


def test_rounds_to_two_decimals():
    # 8.00 + 3.46 x 2.30 = 15.958 -> 15.96
    assert calculate_fare(3.46, "8.00", "2.30") == Decimal("15.96")


def test_rounds_half_up():
    # 8.00 + 0.05 x 2.30 = 8.115 -> 8.12 (half up, not banker's rounding)
    assert calculate_fare(0.05, "8.00", "2.30") == Decimal("8.12")


def test_new_rate_applies():
    # admin changes the rate to 2.50: 8.00 + 10 x 2.50 = 33.00
    assert calculate_fare(10, "8.00", "2.50") == Decimal("33.00")


def test_accepts_decimal_input():
    assert calculate_fare(Decimal("12.5"), Decimal("8.00"), Decimal("2.30")) == Decimal("36.75")


def test_negative_distance_rejected():
    with pytest.raises(ValueError):
        calculate_fare(-1, "8.00", "2.30")
