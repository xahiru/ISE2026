"""The ride state machine (FR-23). Every status change goes through change_state().

Allowed moves:
 REQUESTED -> MATCHED -> DRIVER_ARRIVING -> IN_PROGRESS -> COMPLETED
 REQUESTED / MATCHED / DRIVER_ARRIVING -> CANCELLED"""

ALLOWED = {
    "REQUESTED": {"MATCHED", "CANCELLED"},
    "MATCHED": {"DRIVER_ARRIVING", "CANCELLED"},
    "DRIVER_ARRIVING": {"IN_PROGRESS", "CANCELLED"},
    "IN_PROGRESS": {"COMPLETED"},
    "COMPLETED": set(),
    "CANCELLED": set(),
}

ACTIVE_STATES = ("REQUESTED", "MATCHED", "DRIVER_ARRIVING", "IN_PROGRESS")   # BR-09
CANCELLABLE_STATES = ("REQUESTED", "MATCHED", "DRIVER_ARRIVING")             # BR-05

# Columns that change_state() may set together with the status (a whitelist, so
# no outside text can ever become a column name).
SETTABLE_COLUMNS = {"driver_id", "matched_at", "started_at", "completed_at",
                    "final_fare", "cancel_reason", "cancellation_fee"}

NOW = object()   # marker meaning "use the database clock: NOW()"


class InvalidTransition(Exception):
    """Raised when someone tries a status change that is not allowed."""


def can_transition(old_status, new_status):
    return new_status in ALLOWED.get(old_status, set())


def change_state(cur, ride_id, new_status, **fields):
    """Lock the ride row, check the move is allowed, update it, and write the log row.
    `cur` must belong to an open transaction (see app.db.transaction)."""
    cur.execute("SELECT status FROM rides WHERE id = %s FOR UPDATE", (ride_id,))
    row = cur.fetchone()
    if row is None:
        raise LookupError("Ride not found.")
    old_status = row["status"]
    if not can_transition(old_status, new_status):
        raise InvalidTransition(f"Cannot change a ride from {old_status} to {new_status}.")

    assignments, params = ["status = %s"], [new_status]
    for column, value in fields.items():
        if column not in SETTABLE_COLUMNS:
            raise ValueError(f"Column not allowed: {column}")
        if value is NOW:
            assignments.append(f"{column} = NOW()")
        else:
            assignments.append(f"{column} = %s")
            params.append(value)
    params.append(ride_id)
    cur.execute(f"UPDATE rides SET {', '.join(assignments)} WHERE id = %s", params)
    cur.execute("INSERT INTO ride_status_log (ride_id, old_status, new_status) "
                "VALUES (%s, %s, %s)", (ride_id, old_status, new_status))
