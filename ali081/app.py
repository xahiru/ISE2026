"""Entry point: `flask run` and WSGI servers import `app` from here."""

from config import ConfigurationError
from mediflow import create_app

try:
    app = create_app()
except ConfigurationError as exc:  # fail clearly, without a stack trace or secrets
    raise SystemExit(f"\nMediFlow configuration error: {exc}\n")

if __name__ == "__main__":
    app.run()
