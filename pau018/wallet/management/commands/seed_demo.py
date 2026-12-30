"""Create the two documented SathiPay demo accounts and sample activity."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from wallet.models import Transaction, Wallet
from wallet.utils import format_npr


DEMO_PHONES = ["9800000001", "9800000002"]


class Command(BaseCommand):
    help = "Create the two demo customers, their wallets, and sample transactions."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()

        if User.objects.filter(username__in=DEMO_PHONES).exists():
            self.stdout.write(
                self.style.WARNING(
                    "Demo accounts already exist. No data was changed."
                )
            )
            return

        now = timezone.now()

        aarav = User.objects.create_user(
            username="9800000001",
            password="Sathi@123",
            first_name="Aarav",
            last_name="Shrestha",
        )
        aarav_wallet = Wallet.objects.create(
            user=aarav,
            wallet_id="SP-1001",
            balance_paisa=1_250_000,  # NPR 12,500.00
            created_at=now - timedelta(days=95),
        )

        nima = User.objects.create_user(
            username="9800000002",
            password="Sathi@456",
            first_name="Nima",
            last_name="Gurung",
        )
        nima_wallet = Wallet.objects.create(
            user=nima,
            wallet_id="SP-1002",
            balance_paisa=650_000,  # NPR 6,500.00
            created_at=now - timedelta(days=92),
        )

        # The sample ledger below produces the two starting balances:
        # Aarav: +10,000 - 2,000 + 5,000 + 1,500 - 2,000 = NPR 12,500
        # Nima:   +4,000 + 2,000 - 1,500 + 2,000        = NPR 6,500
        samples = [
            {
                "reference": "SP-DEMO-0001",
                "request_id": "seed-request-0001",
                "kind": Transaction.Kind.TOPUP,
                "sender": None,
                "receiver": aarav,
                "amount_paisa": 1_000_000,
                "note": "Opening demo funds",
                "created_at": now - timedelta(days=12),
            },
            {
                "reference": "SP-DEMO-0002",
                "request_id": "seed-request-0002",
                "kind": Transaction.Kind.TOPUP,
                "sender": None,
                "receiver": nima,
                "amount_paisa": 400_000,
                "note": "Opening demo funds",
                "created_at": now - timedelta(days=11),
            },
            {
                "reference": "SP-DEMO-0003",
                "request_id": "seed-request-0003",
                "kind": Transaction.Kind.TRANSFER,
                "sender": aarav,
                "receiver": nima,
                "amount_paisa": 200_000,
                "note": "Dinner split",
                "created_at": now - timedelta(days=9),
            },
            {
                "reference": "SP-DEMO-0004",
                "request_id": "seed-request-0004",
                "kind": Transaction.Kind.TOPUP,
                "sender": None,
                "receiver": aarav,
                "amount_paisa": 500_000,
                "note": "Monthly top-up",
                "created_at": now - timedelta(days=5),
            },
            {
                "reference": "SP-DEMO-0005",
                "request_id": "seed-request-0005",
                "kind": Transaction.Kind.TRANSFER,
                "sender": nima,
                "receiver": aarav,
                "amount_paisa": 150_000,
                "note": "Concert ticket",
                "created_at": now - timedelta(days=3),
            },
            {
                "reference": "SP-DEMO-0006",
                "request_id": "seed-request-0006",
                "kind": Transaction.Kind.QR,
                "sender": aarav,
                "receiver": nima,
                "amount_paisa": 200_000,
                "note": "Café QR payment",
                "created_at": now - timedelta(days=1),
            },
        ]

        for sample in samples:
            Transaction.objects.create(**sample)

        self.stdout.write(self.style.SUCCESS("SathiPay demo data created."))
        self.stdout.write("  Aarav Shrestha · 9800000001 · Sathi@123 · wallet SP-1001")
        self.stdout.write("  Nima Gurung    · 9800000002 · Sathi@456 · wallet SP-1002")
        self.stdout.write(
            f"  Wallets: NPR {format_npr(aarav_wallet.balance_paisa)} and "
            f"NPR {format_npr(nima_wallet.balance_paisa)}"
        )
