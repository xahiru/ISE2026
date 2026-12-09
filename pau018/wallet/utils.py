"""Formatting and QR helpers used by SathiPay views and templates."""

import base64
import io
import re
import secrets
from decimal import Decimal

import qrcode
import qrcode.image.svg
from django.utils import timezone


_PHONE_PATTERN = re.compile(r"^9[78]\d{8}$")


def decimal_to_paisa(amount):
    """Convert a Decimal NPR amount to a whole number of paisa."""
    return int((amount * Decimal(100)).to_integral_value())


def format_npr(paisa):
    """Format integer paisa as grouped NPR digits without the currency label."""
    amount = Decimal(int(paisa)) / Decimal(100)
    return f"{amount:,.2f}"


def normalize_phone(raw_phone):
    """Return a 10-digit Nepali phone number, or None if it is invalid."""
    compact = re.sub(r"[\s\-().]", "", str(raw_phone or "").strip())

    if compact.startswith("+977"):
        compact = compact[4:]
    elif compact.startswith("977") and len(compact) == 13:
        compact = compact[3:]

    if _PHONE_PATTERN.fullmatch(compact):
        return compact
    return None


def format_phone(phone):
    """Display a phone number in a readable 4-3-3 layout."""
    text = str(phone or "")
    if len(text) == 10 and text.isdigit():
        return f"{text[:4]} {text[4:7]} {text[7:]}"
    return text


def format_datetime_npt(value):
    """Show a stored timestamp in Nepal time."""
    if not value:
        return ""
    if timezone.is_naive(value):
        value = timezone.make_aware(value)
    local_value = timezone.localtime(value)
    hour = local_value.strftime("%I").lstrip("0")
    return f"{local_value:%d %b %Y} · {hour}:{local_value:%M %p}"


def format_date_npt(value):
    """Show a stored timestamp as a full date in Nepal time."""
    if not value:
        return ""
    if timezone.is_naive(value):
        value = timezone.make_aware(value)
    return timezone.localtime(value).strftime("%d %B %Y")


def initials(full_name):
    """Create up to two initials for a profile avatar."""
    parts = [part for part in str(full_name or "").split() if part]
    return "".join(part[0].upper() for part in parts[:2]) or "SP"


def generate_reference():
    """Create a readable transaction reference, for example SP-260205-7F2A19."""
    stamp = timezone.localtime().strftime("%y%m%d")
    return f"SP-{stamp}-{secrets.token_hex(3).upper()}"


def generate_wallet_id():
    """Create an unguessable wallet ID that fits the model's 16 characters."""
    return f"SP-{secrets.token_hex(4).upper()}"


def make_qr_data_uri(payload):
    """Render a QR identifier locally as an inline SVG data URI."""
    image = qrcode.make(
        payload,
        image_factory=qrcode.image.svg.SvgPathImage,
        box_size=10,
        border=2,
    )
    stream = io.BytesIO()
    image.save(stream)
    encoded = base64.b64encode(stream.getvalue()).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"
