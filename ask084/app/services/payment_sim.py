"""Simulated Payment Service (external actor). It never contacts a real bank.
For demos and tests the caller can force a decline."""


def charge(ride_id, amount, attempt_no, force_decline=False):
    """Return 'SUCCESS' or 'FAILED'."""
    if force_decline:
        return "FAILED"
    return "SUCCESS"
