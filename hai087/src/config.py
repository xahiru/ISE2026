"""Business rules for the Power Bank Rental System (see requirements and project plan)."""
RATE_PER_BLOCK = 2.5      # CNY per block
BLOCK_MINUTES = 20        # block length
DAILY_CAP = 20.0          # CNY per 24-hour period
OVERDUE_HOURS = 24        # rental is overdue after this
OVERDUE_PENALTY = 10.0    # one-time penalty
LOST_HOURS = 72           # power bank is lost after this
LOST_COMPENSATION = 99.0  # compensation fee for a lost power bank
SESSION_MINUTES = 15      # NFR2: inactivity timeout
