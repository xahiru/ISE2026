"""Database models for a SathiPay customer wallet and its shared ledger."""

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Wallet(models.Model):
    """Wallet information that belongs to one Django auth user.

    The customer's phone number is stored in Django's built-in User.username
    field. Using the standard user model gives us tested password hashing,
    sessions, and authentication without writing custom auth code.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wallet",
    )
    wallet_id = models.CharField(max_length=16, unique=True)
    balance_paisa = models.PositiveBigIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Balance in paisa; 1 NPR = 100 paisa.",
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["wallet_id"]

    def __str__(self):
        return f"{self.wallet_id} · {self.user.get_full_name() or self.user.username}"

    @property
    def phone(self):
        return self.user.username

    @property
    def full_name(self):
        return self.user.get_full_name() or self.user.username


class Transaction(models.Model):
    """A single ledger row shared by the sender and receiver.

    One row is created for each transfer, QR payment, or top-up. A customer's
    history is built by finding rows where that customer is the sender or the
    receiver. This avoids saving two separate and potentially inconsistent
    copies of the same transfer.
    """

    class Kind(models.TextChoices):
        TOPUP = "topup", "Top-up"
        TRANSFER = "transfer", "Transfer"
        QR = "qr", "QR payment"

    reference = models.CharField(max_length=32, unique=True)
    request_id = models.CharField(max_length=64, unique=True)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="sent_transactions",
        null=True,
        blank=True,
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="received_transactions",
    )
    amount_paisa = models.PositiveBigIntegerField(
        validators=[MinValueValidator(1)],
        help_text="Amount in paisa; 1 NPR = 100 paisa.",
    )
    note = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["sender", "-created_at"]),
            models.Index(fields=["receiver", "-created_at"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount_paisa__gt=0),
                name="transaction_amount_must_be_positive",
            ),
            models.CheckConstraint(
                condition=(
                    Q(kind="topup", sender__isnull=True)
                    | Q(kind__in=["transfer", "qr"], sender__isnull=False)
                ),
                name="transaction_sender_matches_kind",
            ),
        ]

    def __str__(self):
        sender = self.sender.username if self.sender else "Demo bank"
        return f"{self.reference}: {sender} → {self.receiver.username}"
