"""Check required configuration and connectivity before starting FINN."""

from sqlalchemy import text
from app.config import get_settings
from app.database import engine


def main() -> None:
    settings = get_settings()
    with engine.connect() as connection:
        version = connection.execute(text("SELECT version()")).scalar_one()
    print("FINN preflight: OK")
    print("Environment:", settings.app_env)
    print("Database:", "PostgreSQL")
    print("Server:", version.split(",")[0])
    if settings.app_env == "production" and not settings.firebase_project_id:
        raise SystemExit("FIREBASE_PROJECT_ID is required in production")


if __name__ == "__main__":
    main()