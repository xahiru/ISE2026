"""Destructively recreate the demo schema. Never use against production data."""

import os
import subprocess
import sys
from app.config import get_settings


def main() -> None:
    if get_settings().app_env.lower() == "production":
        raise SystemExit("Refusing to reset a production database")
    if os.getenv("ALLOW_DESTRUCTIVE_RESET") != "YES":
        raise SystemExit("Set ALLOW_DESTRUCTIVE_RESET=YES to confirm this destructive action")
    subprocess.run([sys.executable, "-m", "alembic", "downgrade", "base"], check=True)
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True)
    subprocess.run([sys.executable, "-m", "scripts.seed_demo"], check=True)


if __name__ == "__main__":
    main()