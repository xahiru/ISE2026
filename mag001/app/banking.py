from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from .auth import login_required
from .models import (
    get_account_by_user_id,
    get_transactions_for_account,
    get_beneficiaries,
    add_beneficiary,
    remove_beneficiary,
    get_beneficiary_for_user,
    get_account_by_number,
    transfer_funds as model_transfer_funds,
    transfer_to_account as model_transfer_to_account,
    deposit_funds as model_deposit_funds,
)

bp = Blueprint("banking", __name__)


def _parse_amount(raw):
    if not raw:
        return None, "Amount is required."
    try:
        amount = float(raw)
    except ValueError:
        return None, "Amount must be a valid number."
    if amount <= 0:
        return None, "Amount must be greater than zero."
    return amount, None


@bp.route("/dashboard")
@login_required
def dashboard():
    account = get_account_by_user_id(g.user["id"])
    recent = get_transactions_for_account(account["id"], limit=5) if account else []
    return render_template("dashboard.html", account=account, recent_transactions=recent)


@bp.route("/history")
@login_required
def history():
    account = get_account_by_user_id(g.user["id"])
    transactions = get_transactions_for_account(account["id"]) if account else []
    return render_template("history.html", account=account, transactions=transactions)


@bp.route("/beneficiaries", methods=("GET", "POST"))
@login_required
def beneficiaries():
    account = get_account_by_user_id(g.user["id"])
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            name = request.form.get("beneficiary_name", "").strip()
            account_number = request.form.get("beneficiary_account_number", "").strip()
            error = None
            if not name:
                error = "Beneficiary name is required."
            elif not account_number:
                error = "Beneficiary account number is required."
            elif not account_number.isdigit() or len(account_number) < 8:
                error = "Beneficiary account number must be numeric (at least 8 digits)."
            elif account and account_number == account["account_number"]:
                error = "You cannot add your own account as a beneficiary."
            else:
                target = get_account_by_number(account_number)
                if target is None:
                    error = "No account found with that account number in this system."
            if error:
                flash(error, "error")
            else:
                try:
                    add_beneficiary(g.user["id"], name, account_number)
                    flash("Beneficiary added successfully.", "success")
                except Exception:
                    flash("Could not add beneficiary (it may already exist).", "error")
            return redirect(url_for("banking.beneficiaries"))

        if action == "remove":
            beneficiary_id = request.form.get("beneficiary_id")
            if not beneficiary_id:
                flash("Invalid beneficiary selection.", "error")
            else:
                owned = get_beneficiary_for_user(g.user["id"], beneficiary_id)
                if not owned:
                    flash("Beneficiary not found.", "error")
                else:
                    remove_beneficiary(g.user["id"], beneficiary_id)
                    flash("Beneficiary removed.", "success")
            return redirect(url_for("banking.beneficiaries"))

    items = get_beneficiaries(g.user["id"])
    return render_template("beneficiaries.html", beneficiaries=items, account=account)


@bp.route("/transfer", methods=("GET", "POST"))
@login_required
def transfer():
    account = get_account_by_user_id(g.user["id"])
    beneficiary_items = get_beneficiaries(g.user["id"])

    if request.method == "POST":
        mode = request.form.get("mode", "beneficiary")
        amount_raw = request.form.get("amount", "").strip()
        error = None
        amount = None

        if mode == "account":
            account_number = request.form.get("account_number", "").strip()
            if not account_number:
                error = "Recipient account number is required."
            elif not account_number.isdigit() or len(account_number) < 8:
                error = "Account number must be numeric (at least 8 digits)."
            else:
                amount, error = _parse_amount(amount_raw)

            if error is None:
                try:
                    ok, message = model_transfer_to_account(
                        g.user["id"], account_number, amount
                    )
                except Exception:
                    ok, message = False, "Transfer failed due to a system error. Please try again."
                if ok:
                    flash(message, "success")
                    return redirect(url_for("banking.dashboard"))
                error = message
        else:
            beneficiary_id = request.form.get("beneficiary_id", "").strip()
            if not beneficiary_id:
                error = "Please select a beneficiary."
            else:
                amount, error = _parse_amount(amount_raw)

            if error is None:
                owned = get_beneficiary_for_user(g.user["id"], beneficiary_id)
                if not owned:
                    error = "Beneficiary not found."
                else:
                    try:
                        ok, message = model_transfer_funds(
                            g.user["id"], int(beneficiary_id), amount
                        )
                    except Exception:
                        ok, message = False, "Transfer failed due to a system error. Please try again."
                    if ok:
                        flash(message, "success")
                        return redirect(url_for("banking.dashboard"))
                    error = message

        flash(error, "error")

    return render_template("transfer.html", account=account, beneficiaries=beneficiary_items)


@bp.route("/deposit", methods=("GET", "POST"))
@login_required
def deposit():
    account = get_account_by_user_id(g.user["id"])
    if request.method == "POST":
        amount, error = _parse_amount(request.form.get("amount", "").strip())
        if error:
            flash(error, "error")
        else:
            try:
                ok, message = model_deposit_funds(g.user["id"], amount)
            except Exception:
                ok, message = False, "Deposit failed due to a system error. Please try again."
            if ok:
                flash(message, "success")
                return redirect(url_for("banking.dashboard"))
            flash(message, "error")

    return render_template("deposit.html", account=account)
