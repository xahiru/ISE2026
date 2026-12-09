"""SathiPay page views.

Views handle HTTP concerns only: read the form, ask services to move money,
then redirect with a success/error message. The important database work is in
services.py, where it can be explained and tested independently.
"""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AddFundsForm, LoginForm, RegisterForm, TransferForm
from .models import Transaction, Wallet
from .services import (
    DuplicateRequestError,
    InsufficientFundsError,
    top_up_wallet,
    transaction_history,
    transfer_money,
)
from .tokens import consume_form_token, issue_form_token
from .utils import format_npr, generate_wallet_id, make_qr_data_uri


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form = LoginForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        login(request, form.user)
        first_name = request.user.first_name or request.user.username
        messages.success(request, f"Welcome back, {first_name}.")
        return redirect("dashboard")

    return render(request, "auth/login.html", {"form": form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form = RegisterForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                user = get_user_model().objects.create_user(
                    username=form.cleaned_data["phone"],
                    password=form.cleaned_data["password1"],
                    first_name=form.first_name,
                    last_name=form.last_name,
                )
                Wallet.objects.create(
                    user=user,
                    wallet_id=generate_wallet_id(),
                    balance_paisa=0,
                )
        except IntegrityError:
            form.add_error(
                "phone",
                "A SathiPay wallet is already registered with this number.",
            )
        else:
            login(request, user)
            messages.success(
                request,
                "Your SathiPay wallet is ready. "
                "Add simulated funds to get started.",
            )
            return redirect("dashboard")

    return render(request, "auth/register.html", {"form": form})


@login_required
@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have signed out of SathiPay.")
    return redirect("login")


@login_required
def dashboard(request):
    now = timezone.localtime()
    return render(
        request,
        "dashboard.html",
        {
            "transactions": transaction_history(request.user, limit=4),
            "today_label": f"{now:%A}, {now.day} {now:%B}",
        },
    )


@login_required
def add_funds(request):
    if request.method == "POST":
        request_id = request.POST.get("request_id", "")

        # This is separate from Django's CSRF token. It stops a double-click
        # from applying the same top-up twice.
        if not consume_form_token(request, "add-funds", request_id):
            messages.error(
                request,
                "That top-up form was already used or has expired. "
                "No money was added.",
            )
            return redirect("add_funds")

        form = AddFundsForm(request.POST)

        if form.is_valid():
            try:
                ledger_entry = top_up_wallet(
                    request.user,
                    form.amount_paisa,
                    form.cleaned_data["note"],
                    request_id,
                )
            except DuplicateRequestError:
                messages.error(
                    request,
                    "This top-up was already processed. "
                    "Your balance was not changed twice.",
                )
                return redirect("add_funds")

            messages.success(
                request,
                f"NPR {format_npr(form.amount_paisa)} added to your demo wallet. "
                f"Reference {ledger_entry.reference}.",
            )
            return redirect("dashboard")

        return render(
            request,
            "add_funds.html",
            {
                "form": form,
                "request_token": issue_form_token(request, "add-funds"),
                "max_topup_paisa": settings.MAX_TOPUP_PAISA,
            },
            status=422,
        )

    return render(
        request,
        "add_funds.html",
        {
            "form": AddFundsForm(),
            "request_token": issue_form_token(request, "add-funds"),
            "max_topup_paisa": settings.MAX_TOPUP_PAISA,
        },
    )


@login_required
def send_money(request):
    via_qr = (
        request.GET.get("via") == "qr"
        if request.method == "GET"
        else request.POST.get("source") == "qr"
    )

    if request.method == "POST":
        request_id = request.POST.get("request_id", "")

        if not consume_form_token(request, "send-money", request_id):
            messages.error(
                request,
                "That transfer form was already used or has expired. "
                "Check your history before trying again.",
            )
            return redirect("send_money")

        form = TransferForm(request.POST, user=request.user)

        if form.is_valid():
            kind = (
                Transaction.Kind.QR
                if form.cleaned_data["source"] == "qr"
                else Transaction.Kind.TRANSFER
            )

            try:
                ledger_entry = transfer_money(
                    request.user,
                    form.recipient,
                    form.amount_paisa,
                    form.cleaned_data["note"],
                    request_id,
                    kind=kind,
                )
            except InsufficientFundsError:
                form.add_error(
                    "amount",
                    "Your balance changed before the transfer completed. "
                    "Please check your available balance and try again.",
                )
                return render(
                    request,
                    "send_money.html",
                    {
                        "form": form,
                        "request_token": issue_form_token(request, "send-money"),
                        "via_qr": via_qr,
                        "contacts": _other_customers(request.user),
                    },
                    status=422,
                )
            except DuplicateRequestError:
                messages.error(
                    request,
                    "This transfer was already processed. "
                    "No extra money was moved.",
                )
                return redirect("send_money")

            action = "QR payment" if via_qr else "Transfer"
            messages.success(
                request,
                f"{action} complete. NPR {format_npr(form.amount_paisa)} sent to "
                f"{form.recipient.get_full_name()}. "
                f"Reference {ledger_entry.reference}.",
            )
            return redirect("history")

        return render(
            request,
            "send_money.html",
            {
                "form": form,
                "request_token": issue_form_token(request, "send-money"),
                "via_qr": via_qr,
                "contacts": _other_customers(request.user),
            },
            status=422,
        )

    initial = {
        "phone": request.GET.get("to", "").strip()[:20],
        "source": "qr" if via_qr else "transfer",
    }
    return render(
        request,
        "send_money.html",
        {
            "form": TransferForm(user=request.user, initial=initial),
            "request_token": issue_form_token(request, "send-money"),
            "via_qr": via_qr,
            "contacts": _other_customers(request.user),
        },
    )


@login_required
def history(request):
    selected_filter = request.GET.get("filter", "all")
    if selected_filter not in {"all", "sent", "received"}:
        selected_filter = "all"

    entries = transaction_history(
        request.user,
        direction=None if selected_filter == "all" else selected_filter,
    )

    return render(
        request,
        "history.html",
        {
            "transactions": entries,
            "selected_filter": selected_filter,
        },
    )


@login_required
def account(request):
    return render(request, "account.html")


@login_required
def qr_pay(request):
    payload = f"SATHIPAY-DEMO|{request.user.wallet.wallet_id}"

    return render(
        request,
        "qr.html",
        {
            "qr_data_uri": make_qr_data_uri(payload),
            "qr_payload": payload,
            "contacts": _other_customers(request.user),
        },
    )


def _other_customers(user):
    """Registered demo customers, used only for quick-fill and QR simulation."""
    return (
        get_user_model()
        .objects.filter(is_active=True, wallet__isnull=False)
        .exclude(pk=user.pk)
        .select_related("wallet")
        .order_by("first_name", "last_name")
    )
