"""A pretend payment service. The brief allows simulated payment, so no real
money moves and the card number is never stored (only its last 4 digits).

Four ways to pay:
  WECHAT  WeChat Pay  -> the customer confirms or cancels on a pretend phone screen
  ALIPAY  Alipay      -> the same idea as WeChat Pay
  CARD    Credit card -> the number, expiry date and security code are checked
  CASH    Cash        -> nothing to charge now; staff take the money at hand-over

Test cards:
  4242 4242 4242 4242  -> approved
  4000 0000 0000 0002  -> declined by the bank
  any other valid 16-digit card number -> approved
"""
import re
import secrets
from datetime import date

METHODS = {
    "WECHAT": "WeChat Pay",
    "ALIPAY": "Alipay",
    "CARD": "Credit card",
    "CASH": "Cash",
}
WALLETS = ("WECHAT", "ALIPAY")  # the two methods that use a QR code
DECLINED_CARD = "4000000000000002"


def luhn_valid(number):
    """The Luhn check that real card numbers pass. It catches most typing mistakes.

    From the right, double every second digit (subtract 9 if it goes over 9),
    add everything up, and the total must end in 0.
    """
    total = 0
    for position, char in enumerate(reversed(number)):
        digit = int(char)
        if position % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def expiry_valid(expiry, today=None):
    """Expiry is 'MM/YY'. A card works until the end of its expiry month."""
    today = today or date.today()
    match = re.fullmatch(r"(\d{2})/(\d{2})", expiry or "")
    if not match:
        return False
    month, year = int(match.group(1)), 2000 + int(match.group(2))
    if not 1 <= month <= 12:
        return False
    return (year, month) >= (today.year, today.month)


def charge(method, amount, card_number="", expiry="", cvv="", today=None, confirmed=False):
    """Try to take a payment. Always returns a dict, either
    {"approved": True, "paid": ..., "label": ..., "reference": ...} or
    {"approved": False, "reason": ...}

    "paid" is False only for cash, because that money arrives later.
    """
    if amount <= 0:
        return refuse("Amount must be greater than zero.")
    if method == "CARD":
        return charge_card(card_number, expiry, cvv, today)
    if method in WALLETS:
        return charge_wallet(method, confirmed)
    if method == "CASH":
        return {"approved": True, "paid": False, "label": METHODS["CASH"], "reference": new_reference("CASH")}
    return refuse("Choose WeChat Pay, Alipay, credit card or cash.")


def charge_card(card_number, expiry, cvv, today=None):
    number = re.sub(r"\s+", "", card_number or "")
    if not re.fullmatch(r"[0-9]{16}", number) or not luhn_valid(number):
        return refuse("Card number is not valid. Check the 16 digits.")
    if not expiry_valid(expiry, today):
        return refuse("Card has expired or the date is not in MM/YY format.")
    if not re.fullmatch(r"[0-9]{3}", cvv or ""):
        return refuse("Security code must be 3 digits.")
    if number == DECLINED_CARD:
        return refuse("Card declined by the bank. Try another card or another payment method.")
    return {"approved": True, "paid": True, "label": f"Credit card ending {number[-4:]}",
            "reference": new_reference("CARD")}


def charge_wallet(method, confirmed):
    """confirmed is True when the customer pressed Confirm on the pretend wallet screen."""
    if not confirmed:
        return refuse(f"{METHODS[method]} payment was cancelled on the phone.")
    return {"approved": True, "paid": True, "label": METHODS[method], "reference": new_reference(method)}


def refuse(reason):
    return {"approved": False, "reason": reason}


def new_reference(prefix):
    """A made-up transaction number, like SIM-WECHAT-3F9A1C2B."""
    return f"SIM-{prefix}-{secrets.token_hex(4).upper()}"
