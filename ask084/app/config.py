"""Settings for YunRide. All business-rule numbers live here, in one place."""
import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()  # reads the .env file


class Config:
    # --- Flask and database settings (from .env, never hard-coded) ---
    SECRET_KEY = os.getenv("YUNRIDE_SECRET_KEY", "dev-only-change-me")
    DB_HOST = os.getenv("YUNRIDE_DB_HOST", "localhost")
    DB_USER = os.getenv("YUNRIDE_DB_USER", "yunride_user")
    DB_PASSWORD = os.getenv("YUNRIDE_DB_PASSWORD", "")
    DB_NAME = os.getenv("YUNRIDE_DB_NAME", "yunride")

    # --- NFR-06: session expires after 30 minutes of inactivity ---
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)

    # --- Account rules (FR-01, FR-02) ---
    MIN_PASSWORD_LENGTH = 8
    MAX_FAILED_LOGINS = 5
    LOCK_MINUTES = 10

    # --- Ride business rules (used in later steps) ---
    MATCH_RADIUS_KM = 5            # BR-02
    OFFER_TIMEOUT_SECONDS = 20     # BR-03
    MAX_OFFERS = 3                 # BR-04
    FREE_CANCEL_MINUTES = 2        # BR-05
    CANCELLATION_FEE = 5.00        # BR-05
    DRIVER_SHARE = 0.80            # BR-06
    MAX_PAYMENT_ATTEMPTS = 3       # BR-07
    MIN_STARS = 1                  # BR-08
    MAX_STARS = 5                  # BR-08

    # --- Simulation and page settings ---
    SIM_ARRIVAL_SECONDS = 30       # FR-08: simulated time for a driver to reach pickup
    PAGE_REFRESH_SECONDS = 3       # FR-08: live pages reload every 3 seconds
    MAX_BASE_FEE = 200.00          # FR-22: sanity limits for admin fare settings
    MAX_RATE_PER_KM = 50.00
