"""Simulated payment service - no real money is moved.

It plays the role of the external 'Payment Service' actor in the use case diagram (UC-03).
"""
import uuid

METHODS = {
    "cash": "Cash",
    "card": "Card",
    "card_declined": "Card (simulate a declined payment)",
}


def process_payment(amount, method):
    """Return (success, reference, message)."""
    if method not in METHODS:
        return False, None, "Unknown payment method."
    if amount <= 0:
        return False, None, "There is nothing to pay."
    if method == "card_declined":
        return False, None, "Payment declined by the bank (simulated)."
    return True, "PAY-" + uuid.uuid4().hex[:10].upper(), "Payment accepted."
