import os
from pathlib import Path
from dotenv import load_dotenv

# Keep local connection details outside the source code.
load_dotenv(Path(__file__).with_name(".env"))


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # After waiting for an equipment lock, read the latest committed bookings.
    SQLALCHEMY_ENGINE_OPTIONS = {"isolation_level": "READ COMMITTED"}
    # Lax limits when browsers send the session cookie with requests originating from another site.
    SESSION_COOKIE_SAMESITE = "Lax"
