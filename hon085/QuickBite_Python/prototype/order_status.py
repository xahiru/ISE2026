"""The order life cycle as a small state machine.

Every status change goes through can_change(), so an order can never
skip a step (for example jump from RECEIVED straight to COMPLETED).
This file is the code version of the state diagram in the report.
"""

# For each status: the statuses it is allowed to move to next.
TRANSITIONS = {
    "PICKUP": {
        "PENDING_PAYMENT": ["RECEIVED", "CANCELLED"],
        "RECEIVED": ["PREPARING", "CANCELLED"],
        "PREPARING": ["READY"],
        "READY": ["COMPLETED"],
        "COMPLETED": [],
        "CANCELLED": [],
    },
    "DELIVERY": {
        "PENDING_PAYMENT": ["RECEIVED", "CANCELLED"],
        "RECEIVED": ["PREPARING", "CANCELLED"],
        "PREPARING": ["READY"],
        "READY": ["OUT_FOR_DELIVERY"],
        "OUT_FOR_DELIVERY": ["COMPLETED"],
        "COMPLETED": [],
        "CANCELLED": [],
    },
}

# Friendly names shown on the pages.
LABELS = {
    "PENDING_PAYMENT": "Waiting for payment",
    "RECEIVED": "Order received",
    "PREPARING": "Being prepared",
    "READY": "Ready",
    "OUT_FOR_DELIVERY": "Out for delivery",
    "COMPLETED": "Completed",
    "CANCELLED": "Cancelled",
}

# Orders the kitchen still has to deal with.
ACTIVE = ["RECEIVED", "PREPARING", "READY", "OUT_FOR_DELIVERY"]


def next_statuses(fulfilment, current):
    """List the statuses an order can move to from where it is now."""
    return TRANSITIONS.get(fulfilment, {}).get(current, [])


def can_change(fulfilment, current, new):
    """True if the order is allowed to move from current to new."""
    return new in next_statuses(fulfilment, current)


def tracking_steps(fulfilment):
    """The steps shown on the customer's tracking page."""
    if fulfilment == "DELIVERY":
        return ["RECEIVED", "PREPARING", "READY", "OUT_FOR_DELIVERY", "COMPLETED"]
    return ["RECEIVED", "PREPARING", "READY", "COMPLETED"]
