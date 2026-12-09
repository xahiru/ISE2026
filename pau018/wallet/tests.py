"""Meaningful customer-flow tests for the SathiPay prototype.

Covers registration, authentication, top-ups, transfers, and history.

Run with:
    python manage.py test
"""

import re

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import Transaction, Wallet
from .services import (
    DuplicateRequestError,
    InsufficientFundsError,
    transfer_money,
)


def _hidden_value(html, name):
    """Extract a hidden input value from a rendered Django form."""
    match = re.search(
        rf'<input[^>]+name="{re.escape(name)}"[^>]+value="([^"]+)"',
        html,
    )
    if match is None:
        # CSRF middleware often emits attributes in a different order.
        match = re.search(
            rf'<input[^>]+value="([^"]+)"[^>]+name="{re.escape(name)}"',
            html,
        )
    return match.group(1) if match else ""


class WalletFlowTests(TestCase):
    password = "SathiTest@2026"

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.aarav = User.objects.create_user(
            username="9811111111",
            password=cls.password,
            first_name="Aarav",
            last_name="Shrestha",
        )
        cls.nima = User.objects.create_user(
            username="9822222222",
            password=cls.password,
            first_name="Nima",
            last_name="Gurung",
        )
        cls.aarav_wallet = Wallet.objects.create(
            user=cls.aarav,
            wallet_id="SP-2001",
            balance_paisa=1_000_000,  # NPR 10,000.00
        )
        cls.nima_wallet = Wallet.objects.create(
            user=cls.nima,
            wallet_id="SP-2002",
            balance_paisa=500_000,  # NPR 5,000.00
        )

    def setUp(self):
        self.client.force_login(self.aarav)

    def _tokens(self, url_name):
        response = self.client.get(reverse(url_name))
        html = response.content.decode()
        return (
            _hidden_value(html, "csrfmiddlewaretoken"),
            _hidden_value(html, "request_id"),
        )

    def _transfer_data(self, csrf, request_id, **overrides):
        data = {
            "csrfmiddlewaretoken": csrf,
            "request_id": request_id,
            "phone": "9822222222",
            "amount": "250.75",
            "note": "Lunch split",
            "source": "transfer",
            "confirm": "on",
        }
        data.update(overrides)
        return data

    def _balances(self):
        self.aarav_wallet.refresh_from_db()
        self.nima_wallet.refresh_from_db()
        return self.aarav_wallet.balance_paisa, self.nima_wallet.balance_paisa

    def _post_transfer(self, **overrides):
        csrf, request_id = self._tokens("send_money")
        data = self._transfer_data(csrf, request_id, **overrides)
        response = self.client.post(reverse("send_money"), data)
        return response, request_id

    def test_successful_transfer_updates_both_balances_and_shared_ledger(self):
        response, request_id = self._post_transfer()

        self.assertRedirects(response, reverse("history"))
        self.assertEqual(self._balances(), (974_925, 525_075))
        self.assertEqual(Transaction.objects.count(), 1)

        transfer = Transaction.objects.get()
        self.assertEqual(transfer.kind, Transaction.Kind.TRANSFER)
        self.assertEqual(transfer.sender, self.aarav)
        self.assertEqual(transfer.receiver, self.nima)
        self.assertEqual(transfer.amount_paisa, 25_075)
        self.assertEqual(transfer.note, "Lunch split")
        self.assertEqual(transfer.request_id, request_id)
        self.assertTrue(transfer.reference.startswith("SP-"))

        # The same single row should appear in the recipient's history.
        self.client.force_login(self.nima)
        recipient_history = self.client.get(reverse("history"))
        self.assertContains(recipient_history, "Aarav Shrestha")
        self.assertContains(recipient_history, "250.75")
        self.assertContains(recipient_history, "Received")

    def test_insufficient_balance_changes_neither_wallet(self):
        response, _ = self._post_transfer(amount="10000.01")

        self.assertEqual(response.status_code, 422)
        self.assertContains(
            response,
            "more than your available balance",
            status_code=422,
        )
        self.assertEqual(self._balances(), (1_000_000, 500_000))
        self.assertEqual(Transaction.objects.count(), 0)

    def test_invalid_amounts_are_rejected_without_moving_money(self):
        invalid_amounts = ["0", "-5", "abc", "12.345"]

        for amount in invalid_amounts:
            with self.subTest(amount=amount):
                response, _ = self._post_transfer(amount=amount)
                self.assertEqual(response.status_code, 422)
                self.assertEqual(self._balances(), (1_000_000, 500_000))
                self.assertEqual(Transaction.objects.count(), 0)

    def test_duplicate_submission_is_not_applied_twice(self):
        csrf, request_id = self._tokens("send_money")
        data = self._transfer_data(csrf, request_id)

        first_response = self.client.post(reverse("send_money"), data)
        self.assertRedirects(first_response, reverse("history"))

        second_response = self.client.post(reverse("send_money"), data)
        self.assertRedirects(second_response, reverse("send_money"))

        self.assertEqual(self._balances(), (974_925, 525_075))
        self.assertEqual(Transaction.objects.count(), 1)

    def test_unknown_and_self_recipients_are_rejected(self):
        response, _ = self._post_transfer(phone="9899999999")
        self.assertEqual(response.status_code, 422)
        self.assertContains(response, "No SathiPay wallet is registered", status_code=422)

        response, _ = self._post_transfer(phone=self.aarav.username)
        self.assertEqual(response.status_code, 422)
        self.assertContains(response, "cannot send money to your own wallet", status_code=422)

        self.assertEqual(self._balances(), (1_000_000, 500_000))
        self.assertEqual(Transaction.objects.count(), 0)

    def test_add_funds_updates_wallet_and_saves_top_up(self):
        csrf, request_id = self._tokens("add_funds")
        response = self.client.post(
            reverse("add_funds"),
            {
                "csrfmiddlewaretoken": csrf,
                "request_id": request_id,
                "amount": "500.50",
                "note": "Monthly practice top-up",
            },
        )

        self.assertRedirects(response, reverse("dashboard"))
        self.aarav_wallet.refresh_from_db()
        self.assertEqual(self.aarav_wallet.balance_paisa, 1_050_050)

        top_up = Transaction.objects.get()
        self.assertEqual(top_up.kind, Transaction.Kind.TOPUP)
        self.assertIsNone(top_up.sender)
        self.assertEqual(top_up.receiver, self.aarav)
        self.assertEqual(top_up.amount_paisa, 50_050)
        self.assertEqual(top_up.request_id, request_id)

    def test_qr_simulation_uses_the_same_validated_transfer_flow(self):
        response, _ = self._post_transfer(amount="100", source="qr")

        self.assertRedirects(response, reverse("history"))
        self.assertEqual(self._balances(), (990_000, 510_000))
        transfer = Transaction.objects.get()
        self.assertEqual(transfer.kind, Transaction.Kind.QR)

    def test_service_rolls_back_insert_when_atomic_debit_fails(self):
        with self.assertRaises(InsufficientFundsError):
            transfer_money(
                self.aarav,
                self.nima,
                2_000_000,
                "Should roll back",
                "service-oversized-request",
            )

        self.assertEqual(self._balances(), (1_000_000, 500_000))
        self.assertEqual(Transaction.objects.count(), 0)

    def test_database_rejects_a_reused_request_id(self):
        transfer_money(
            self.aarav,
            self.nima,
            100_000,
            "First service call",
            "service-once-only",
        )
        self.assertEqual(self._balances(), (900_000, 600_000))

        with self.assertRaises(DuplicateRequestError):
            transfer_money(
                self.aarav,
                self.nima,
                200_000,
                "Second service call",
                "service-once-only",
            )

        self.assertEqual(self._balances(), (900_000, 600_000))
        self.assertEqual(Transaction.objects.count(), 1)

    def test_empty_history_has_a_helpful_empty_state(self):
        response = self.client.get(reverse("history"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your history starts here")
        self.assertContains(response, "Add funds")


class AuthenticationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user = User.objects.create_user(
            username="9833333333",
            password="SathiAuth@2026",
            first_name="Aarav",
            last_name="Shrestha",
        )
        Wallet.objects.create(
            user=cls.user,
            wallet_id="SP-2003",
            balance_paisa=100_000,
        )

    def test_password_is_hashed_and_sign_in_log_out_work(self):
        self.assertNotEqual(self.user.password, "SathiAuth@2026")
        self.assertTrue(self.user.check_password("SathiAuth@2026"))

        response = self.client.post(
            reverse("login"),
            {"phone": "9833333333", "password": "SathiAuth@2026"},
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(self.client.session["_auth_user_id"], str(self.user.pk))

        # GET must not be accepted for logout.
        get_response = self.client.get(reverse("logout"))
        self.assertEqual(get_response.status_code, 405)

        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_wrong_password_gets_a_generic_error(self):
        response = self.client.post(
            reverse("login"),
            {"phone": "9833333333", "password": "wrong-password"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "phone number or password is not correct")

    def test_csrf_protection_rejects_a_post_without_a_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.user)
        response = csrf_client.post(reverse("add_funds"), {"amount": "100"})
        self.assertEqual(response.status_code, 403)


class RegistrationTests(TestCase):
    password = "Himalayan@2026"

    def _registration_data(self, **overrides):
        data = {
            "full_name": "Sita Sharma",
            "phone": "9841234567",
            "password1": self.password,
            "password2": self.password,
        }
        data.update(overrides)
        return data

    def test_login_page_links_to_registration(self):
        response = self.client.get(reverse("login"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("register"))
        self.assertContains(response, "Create a wallet")

    def test_registration_creates_customer_wallet_and_signs_them_in(self):
        response = self.client.post(
            reverse("register"),
            self._registration_data(phone="+977 984-123-4567"),
        )

        self.assertRedirects(response, reverse("dashboard"))

        User = get_user_model()
        user = User.objects.get(username="9841234567")
        self.assertEqual(user.first_name, "Sita")
        self.assertEqual(user.last_name, "Sharma")
        self.assertTrue(user.check_password(self.password))
        self.assertEqual(user.wallet.balance_paisa, 0)
        self.assertRegex(user.wallet.wallet_id, r"^SP-[0-9A-F]{8}$")
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))

        dashboard = self.client.get(reverse("dashboard"))
        self.assertContains(dashboard, "Sita")

    def test_duplicate_phone_number_is_rejected(self):
        User = get_user_model()
        User.objects.create_user(
            username="9841234567",
            password=self.password,
            first_name="Existing",
            last_name="Customer",
        )

        response = self.client.post(
            reverse("register"),
            self._registration_data(),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already registered with this number")
        self.assertEqual(User.objects.filter(username="9841234567").count(), 1)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_password_mismatch_is_rejected(self):
        response = self.client.post(
            reverse("register"),
            self._registration_data(password2="Different@2026"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The two passwords do not match")
        self.assertFalse(
            get_user_model().objects.filter(username="9841234567").exists()
        )

    def test_signed_in_customer_cannot_open_registration_page(self):
        User = get_user_model()
        user = User.objects.create_user(
            username="9855555555",
            password=self.password,
        )
        Wallet.objects.create(
            user=user,
            wallet_id="SP-REGISTER-TEST",
            balance_paisa=0,
        )
        self.client.force_login(user)

        response = self.client.get(reverse("register"))

        self.assertRedirects(response, reverse("dashboard"))
