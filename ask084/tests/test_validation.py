from app.services.auth_service import validate_registration


def test_valid_passenger():
    assert validate_registration("PASSENGER", "Li Wei", "13912345678", "abcd1234") == []


def test_phone_must_be_11_digits():
    assert validate_registration("PASSENGER", "Li Wei", "1391234567", "abcd1234")


def test_phone_must_be_digits_only():
    assert validate_registration("PASSENGER", "Li Wei", "1391234567a", "abcd1234")


def test_password_min_8():
    assert validate_registration("PASSENGER", "Li Wei", "13912345678", "abc1234")


def test_driver_needs_plate_and_model():
    assert validate_registration("DRIVER", "Li Wei", "13912345678", "abcd1234", "", "")


def test_driver_valid():
    assert validate_registration("DRIVER", "Li Wei", "13912345678", "abcd1234",
                                 "YA-9X999", "BYD Han") == []


def test_cannot_register_as_admin():
    assert validate_registration("ADMIN", "Eve", "13912345678", "abcd1234")
