"""Business logic for money movement and ledger presentation.

Keeping this logic outside the views makes the rules easier to test and explain:
validation belongs to forms; atomic balance changes and ledger writes live here.
"""

from django.db import IntegrityError, transaction
from django.db.models import F, Q

from .models import Transaction, Wallet
from .utils import generate_reference


class InsufficientFundsError(Exception):
    """The sender's balance became too low before the debit completed."""


class DuplicateRequestError(Exception):
    """This request token has already produced a transaction."""


def top_up_wallet(user, amount_paisa, note, request_id):
    """Add simulated funds and save a top-up ledger row in one transaction."""
    _ensure_positive_integer(amount_paisa, "top-up amount")
    reference = generate_reference()

    try:
        with transaction.atomic():
            ledger_entry = Transaction.objects.create(
                reference=reference,
                request_id=request_id,
                kind=Transaction.Kind.TOPUP,
                sender=None,
                receiver=user,
                amount_paisa=amount_paisa,
                note=note,
            )

            updated = Wallet.objects.filter(user=user).update(
                balance_paisa=F("balance_paisa") + amount_paisa
            )
            if updated != 1:
                raise RuntimeError("The customer's wallet could not be updated.")
    except IntegrityError as error:
        if Transaction.objects.filter(request_id=request_id).exists():
            raise DuplicateRequestError() from error
        raise

    return ledger_entry


def transfer_money(
    sender,
    recipient,
    amount_paisa,
    note,
    request_id,
    kind=Transaction.Kind.TRANSFER,
):
    """Move simulated money atomically and save one shared ledger record.

    The conditional UPDATE checks the balance and subtracts money in a single
    SQL statement. If either wallet update fails, Django rolls back both the
    balance changes and the transaction row.
    """
    _ensure_positive_integer(amount_paisa, "transfer amount")

    if sender.pk == recipient.pk:
        raise ValueError("Sender and recipient must be different users.")
    if kind not in {Transaction.Kind.TRANSFER, Transaction.Kind.QR}:
        raise ValueError("A transfer must be a transfer or QR payment.")

    reference = generate_reference()

    try:
        with transaction.atomic():
            ledger_entry = Transaction.objects.create(
                reference=reference,
                request_id=request_id,
                kind=kind,
                sender=sender,
                receiver=recipient,
                amount_paisa=amount_paisa,
                note=note,
            )

            debited = Wallet.objects.filter(
                user=sender,
                balance_paisa__gte=amount_paisa,
            ).update(balance_paisa=F("balance_paisa") - amount_paisa)

            if debited != 1:
                raise InsufficientFundsError()

            credited = Wallet.objects.filter(user=recipient).update(
                balance_paisa=F("balance_paisa") + amount_paisa
            )
            if credited != 1:
                raise RuntimeError("The recipient's wallet could not be updated.")
    except IntegrityError as error:
        if Transaction.objects.filter(request_id=request_id).exists():
            raise DuplicateRequestError() from error
        raise

    return ledger_entry


def transaction_history(user, limit=None, direction=None):
    """Return display-ready ledger items for one customer.

    Each transfer appears once in the database and is shown from the correct
    perspective for the signed-in sender or receiver.
    """
    entries = (
        Transaction.objects.filter(Q(sender=user) | Q(receiver=user))
        .select_related("sender", "receiver")
        .order_by("-created_at", "-id")
    )

    if direction == "sent":
        entries = entries.filter(sender=user)
    elif direction == "received":
        entries = entries.filter(receiver=user)

    if limit is not None:
        entries = entries[:limit]

    return [_display_entry(entry, user) for entry in entries]


def _display_entry(entry, current_user):
    is_receiver = entry.receiver_id == current_user.pk

    if entry.kind == Transaction.Kind.TOPUP:
        direction = "in"
        direction_label = "Added"
        type_label = "Top-up"
        other_party = "SathiPay demo bank"
        icon = "wallet"
    else:
        direction = "in" if is_receiver else "out"
        direction_label = "Received" if is_receiver else "Sent"
        type_label = (
            "QR payment" if entry.kind == Transaction.Kind.QR else "Transfer"
        )
        other_user = entry.sender if is_receiver else entry.receiver
        other_party = other_user.get_full_name() or other_user.username
        if entry.kind == Transaction.Kind.QR:
            icon = "scan"
        else:
            icon = "arrow-down-left" if is_receiver else "arrow-up-right"

    return {
        "id": entry.pk,
        "reference": entry.reference,
        "kind": entry.kind,
        "other_party": other_party,
        "amount_paisa": entry.amount_paisa,
        "note": entry.note,
        "created_at": entry.created_at,
        "direction": direction,
        "direction_label": direction_label,
        "type_label": type_label,
        "icon": icon,
    }


def _ensure_positive_integer(value, label):
    if not isinstance(value, int) or value <= 0:
        raise ValueError(f"The {label} must be a positive whole number of paisa.")
