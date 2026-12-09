"""Django forms for sign-in, simulated top-ups, and transfers."""

from decimal import Decimal

from django import forms
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .utils import decimal_to_paisa, format_npr, normalize_phone


MAX_TOPUP_NPR = Decimal(settings.MAX_TOPUP_PAISA) / Decimal(100)
MAX_TRANSFER_NPR = Decimal(settings.MAX_TRANSFER_PAISA) / Decimal(100)


class LoginForm(forms.Form):
    phone = forms.CharField(
        label="Phone number",
        max_length=20,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "tel",
                "inputmode": "tel",
                "placeholder": "98XXXXXXXX",
                "autofocus": True,
                "aria-describedby": "phone-help",
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "current-password",
                "placeholder": "Enter your password",
            }
        ),
    )

    def clean(self):
        cleaned_data = super().clean()
        phone = cleaned_data.get("phone")
        password = cleaned_data.get("password")

        if not phone or not password:
            return cleaned_data

        normalized_phone = normalize_phone(phone)
        if not normalized_phone:
            self.add_error(
                "phone", "Enter a valid 10-digit Nepali mobile number."
            )
            return cleaned_data

        user = authenticate(username=normalized_phone, password=password)
        if user is None:
            # Deliberately generic: do not reveal whether the phone exists.
            raise forms.ValidationError(
                "That phone number or password is not correct."
            )

        self.user = user
        return cleaned_data


class RegisterForm(forms.Form):
    full_name = forms.CharField(
        label="Full name",
        max_length=150,
        strip=True,
        error_messages={"required": "Enter your full name."},
        widget=forms.TextInput(
            attrs={
                "autocomplete": "name",
                "placeholder": "e.g. Sita Sharma",
                "autofocus": True,
            }
        ),
    )
    phone = forms.CharField(
        label="Phone number",
        max_length=20,
        error_messages={"required": "Enter your phone number."},
        widget=forms.TextInput(
            attrs={
                "autocomplete": "tel",
                "inputmode": "tel",
                "placeholder": "98XXXXXXXX",
            }
        ),
    )
    password1 = forms.CharField(
        label="Password",
        strip=False,
        error_messages={"required": "Choose a password."},
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "placeholder": "Create a password",
            }
        ),
    )
    password2 = forms.CharField(
        label="Confirm password",
        strip=False,
        error_messages={"required": "Repeat your password."},
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "placeholder": "Repeat your password",
            }
        ),
    )

    def clean_full_name(self):
        full_name = " ".join(self.cleaned_data["full_name"].split())
        if len(full_name) < 2:
            raise forms.ValidationError("Enter your full name.")
        return full_name

    def clean_phone(self):
        normalized_phone = normalize_phone(self.cleaned_data.get("phone"))
        if not normalized_phone:
            raise forms.ValidationError(
                "Enter a valid 10-digit Nepali mobile number."
            )

        if (
            get_user_model()
            .objects.filter(username=normalized_phone)
            .exists()
        ):
            raise forms.ValidationError(
                "A SathiPay wallet is already registered with this number."
            )

        return normalized_phone

    def clean_password1(self):
        password = self.cleaned_data.get("password1")
        if not password:
            return password

        first_name, last_name = self._name_parts()
        provisional_user = get_user_model()(
            username=self.cleaned_data.get("phone", ""),
            first_name=first_name,
            last_name=last_name,
        )

        try:
            validate_password(password, user=provisional_user)
        except ValidationError as error:
            raise forms.ValidationError(error.messages) from error

        return password

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        if password1 and password2 and password1 != password2:
            self.add_error("password2", "The two passwords do not match.")

        return cleaned_data

    @property
    def first_name(self):
        return self._name_parts()[0]

    @property
    def last_name(self):
        return self._name_parts()[1]

    def _name_parts(self):
        full_name = self.cleaned_data.get("full_name", "")
        first_name, _, last_name = full_name.partition(" ")
        return first_name, last_name


class AddFundsForm(forms.Form):
    amount = forms.DecimalField(
        label="Amount",
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
        max_value=MAX_TOPUP_NPR,
        error_messages={
            "required": "Enter an amount to add.",
            "invalid": "Enter a valid amount using numbers only.",
            "min_value": "Enter an amount greater than NPR 0.00.",
            "max_value": f"Top-ups are limited to NPR {format_npr(settings.MAX_TOPUP_PAISA)}.",
            "max_decimal_places": "Use no more than 2 decimal places.",
            "max_digits": "That amount is too large.",
        },
        widget=forms.NumberInput(
            attrs={
                "class": "money-field__input",
                "inputmode": "decimal",
                "min": "0.01",
                "max": f"{MAX_TOPUP_NPR:.2f}",
                "step": "0.01",
                "placeholder": "0.00",
                "autofocus": True,
            }
        ),
    )
    note = forms.CharField(
        label="Note",
        required=False,
        max_length=100,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Optional, e.g. Monthly top-up",
                "autocomplete": "off",
            }
        ),
    )

    @property
    def amount_paisa(self):
        """Only read after is_valid() returns True."""
        return decimal_to_paisa(self.cleaned_data["amount"])


class TransferForm(forms.Form):
    phone = forms.CharField(
        label="Recipient phone number",
        max_length=20,
        error_messages={
            "required": "Enter the recipient's phone number.",
        },
        widget=forms.TextInput(
            attrs={
                "autocomplete": "off",
                "inputmode": "tel",
                "placeholder": "98XXXXXXXX",
                "aria-describedby": "recipient-help",
            }
        ),
    )
    amount = forms.DecimalField(
        label="Amount",
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
        max_value=MAX_TRANSFER_NPR,
        error_messages={
            "required": "Enter an amount to send.",
            "invalid": "Enter a valid amount using numbers only.",
            "min_value": "Enter an amount greater than NPR 0.00.",
            "max_value": f"Transfers are limited to NPR {format_npr(settings.MAX_TRANSFER_PAISA)}.",
            "max_decimal_places": "Use no more than 2 decimal places.",
            "max_digits": "That amount is too large.",
        },
        widget=forms.NumberInput(
            attrs={
                "class": "money-field__input",
                "inputmode": "decimal",
                "min": "0.01",
                "max": f"{MAX_TRANSFER_NPR:.2f}",
                "step": "0.01",
                "placeholder": "0.00",
            }
        ),
    )
    note = forms.CharField(
        label="Note",
        required=False,
        max_length=100,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Optional, e.g. Lunch split",
                "autocomplete": "off",
            }
        ),
    )
    source = forms.ChoiceField(
        choices=(("transfer", "Transfer"), ("qr", "QR payment")),
        required=False,
        widget=forms.HiddenInput,
    )
    confirm = forms.BooleanField(
        label="I have checked the recipient, phone number, and amount.",
        required=True,
        error_messages={
            "required": "Please confirm the recipient and amount before sending.",
        },
        widget=forms.CheckboxInput(attrs={"class": "checkbox-input"}),
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.recipient = None

    def clean_phone(self):
        normalized_phone = normalize_phone(self.cleaned_data.get("phone"))
        if not normalized_phone:
            raise forms.ValidationError(
                "Enter a valid 10-digit Nepali mobile number."
            )

        User = get_user_model()
        recipient = (
            User.objects.select_related("wallet")
            .filter(username=normalized_phone, is_active=True)
            .first()
        )

        if recipient is None:
            raise forms.ValidationError(
                "No SathiPay wallet is registered with that number."
            )
        if recipient.pk == self.user.pk:
            raise forms.ValidationError(
                "You cannot send money to your own wallet."
            )
        if not hasattr(recipient, "wallet"):
            raise forms.ValidationError(
                "That account does not have an active wallet."
            )

        self.recipient = recipient
        return normalized_phone

    def clean_source(self):
        # An empty/missing source behaves like a normal transfer.
        return self.cleaned_data.get("source") or "transfer"

    def clean(self):
        cleaned_data = super().clean()
        amount = cleaned_data.get("amount")

        if amount is not None:
            available = self.user.wallet.balance_paisa
            if decimal_to_paisa(amount) > available:
                self.add_error(
                    "amount",
                    f"That is more than your available balance of "
                    f"NPR {format_npr(available)}.",
                )

        return cleaned_data

    @property
    def amount_paisa(self):
        """Only read after is_valid() returns True."""
        return decimal_to_paisa(self.cleaned_data["amount"])
