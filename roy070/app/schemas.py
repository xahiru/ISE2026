"""Request and response contracts. All monetary input is decimal with 2 places."""

from decimal import Decimal, InvalidOperation
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=32)
    password: str = Field(min_length=10, max_length=72)

    @field_validator("password")
    @classmethod
    def password_policy(cls, value: str) -> str:
        if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
            raise ValueError("Password must include at least one letter and one digit")
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be no more than 72 bytes when encoded as UTF-8")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class FirebaseVerifyRequest(BaseModel):
    firebase_id_token: str = Field(min_length=20)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: EmailStr
    full_name: str
    phone: str | None
    role: str
    status: str
    email_verified: bool


class LoginOut(BaseModel):
    access_token: str | None = None
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class TransferPrepareRequest(BaseModel):
    source_account_id: str
    destination_account_number: str = Field(min_length=6, max_length=24)
    amount: Decimal
    description: str = Field(default="", max_length=140)
    idempotency_key: str = Field(min_length=16, max_length=80)

    @field_validator("amount")
    @classmethod
    def valid_amount(cls, value: Decimal) -> Decimal:
        try:
            amount = Decimal(value)
        except (InvalidOperation, TypeError) as exc:
            raise ValueError("Invalid transfer amount") from exc
        if not amount.is_finite() or amount <= 0:
            raise ValueError("Transfer amount must be positive")
        if amount.as_tuple().exponent < -2:
            raise ValueError("Transfer amount cannot have more than two decimal places")
        return amount.quantize(Decimal("0.01"))


class DepositCreateRequest(BaseModel):
    account_id: str = Field(min_length=36, max_length=36)
    amount: Decimal
    external_bank: str = Field(default="Demo External Bank", min_length=2, max_length=120)
    idempotency_key: str = Field(min_length=16, max_length=80)
    simulate_failure: bool = False

    @field_validator("amount")
    @classmethod
    def valid_deposit_amount(cls, value: Decimal) -> Decimal:
        try:
            amount = Decimal(value)
        except (InvalidOperation, TypeError) as exc:
            raise ValueError("Invalid deposit amount") from exc
        if not amount.is_finite() or amount <= 0:
            raise ValueError("Deposit amount must be positive")
        if amount.as_tuple().exponent < -2:
            raise ValueError("Deposit amount cannot have more than two decimal places")
        return amount.quantize(Decimal("0.01"))

    @field_validator("external_bank")
    @classmethod
    def valid_external_bank(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("External bank name is required")
        return cleaned


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=10, max_length=72)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
            raise ValueError("Password must include at least one letter and one digit")
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be no more than 72 bytes when encoded as UTF-8")
        return value


class PasswordRecoveryRequest(BaseModel):
    email: EmailStr


class PasswordRecoveryCompleteRequest(BaseModel):
    challenge_id: str = Field(min_length=36, max_length=36)
    challenge_token: str = Field(min_length=20, max_length=200)
    firebase_id_token: str = Field(min_length=20)
    new_password: str = Field(min_length=10, max_length=72)

    @field_validator("new_password")
    @classmethod
    def validate_recovery_password(cls, value: str) -> str:
        if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
            raise ValueError("Password must include at least one letter and one digit")
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be no more than 72 bytes when encoded as UTF-8")
        return value


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=32)


class BeneficiaryUpdateRequest(BaseModel):
    nickname: str = Field(min_length=1, max_length=80)


class TransferConfirmRequest(BaseModel):
    challenge_id: str | None = None
    challenge_token: str | None = None
    firebase_id_token: str | None = None


class BeneficiaryPrepareRequest(BaseModel):
    destination_account_number: str = Field(min_length=6, max_length=24)
    nickname: str = Field(min_length=1, max_length=80)


class BeneficiaryConfirmRequest(BaseModel):
    destination_account_number: str = Field(min_length=6, max_length=24)
    nickname: str = Field(min_length=1, max_length=80)
    challenge_id: str
    challenge_token: str
    firebase_id_token: str = Field(min_length=20)


class OperationCompleteRequest(BaseModel):
    operation_type: str = Field(pattern="^(transfer|beneficiary_add)$")
    target_id: str
    challenge_id: str
    challenge_token: str = Field(min_length=20)
    firebase_id_token: str = Field(min_length=20)
    destination_account_number: str | None = None
    nickname: str | None = Field(default=None, max_length=80)


class AssistantChatRequest(BaseModel):
    conversation_id: str | None = Field(
        default=None,
        min_length=36,
        max_length=36,
        pattern=r"^[0-9a-fA-F-]{36}$",
    )
    message: str = Field(min_length=1, max_length=4000)

    @field_validator("message")
    @classmethod
    def normalize_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be empty")
        return value


class SmartTransferDraftRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)

    @field_validator("message")
    @classmethod
    def normalize_transfer_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be empty")
        return value


class KycStartOut(BaseModel):
    inquiry_id: str
    verification_url: str
    status: str
    message: str


class KycStatusOut(BaseModel):
    configured: bool
    status: str
    activated: bool
    verified: bool
    message: str
    inquiry_id: str | None = None
    verification_url: str | None = None
