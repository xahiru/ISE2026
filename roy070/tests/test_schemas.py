from decimal import Decimal
import pytest
from pydantic import ValidationError
from app.schemas import RegisterRequest, TransferPrepareRequest, ChangePasswordRequest


def test_register_schema_normalizes_email_and_accepts_valid_customer():
    payload = RegisterRequest(
        full_name="Alice Example", email="Alice@Example.com",
        password="finn-demo-password-2026",
    )
    assert str(payload.email).lower() == "alice@example.com"
    assert payload.full_name == "Alice Example"


@pytest.mark.parametrize("password", ["short1", "lettersonly", "1234567890", ""])
def test_register_schema_rejects_weak_password(password):
    with pytest.raises(ValidationError):
        RegisterRequest(full_name="Alice Example", email="alice@example.com", password=password)


def test_password_cannot_exceed_bcrypt_utf8_byte_limit():
    with pytest.raises(ValidationError):
        RegisterRequest(full_name="Alice Example", email="alice@example.com", password=("é" * 37))


def test_transfer_amount_is_decimal_and_quantized():
    payload = TransferPrepareRequest(
        source_account_id="source", destination_account_number="622200000000000003",
        amount="12.30", idempotency_key="1234567890123456",
    )
    assert payload.amount == Decimal("12.30")
    assert isinstance(payload.amount, Decimal)


@pytest.mark.parametrize("amount", ["0", "-1", "NaN", "Infinity", "1.001"])
def test_transfer_amount_rejects_invalid_money(amount):
    with pytest.raises(ValidationError):
        TransferPrepareRequest(
            source_account_id="source", destination_account_number="622200000000000003",
            amount=amount, idempotency_key="1234567890123456",
        )


def test_change_password_requires_letter_and_digit():
    with pytest.raises(ValidationError):
        ChangePasswordRequest(current_password="oldpass", new_password="allletterswithoutdigits")
