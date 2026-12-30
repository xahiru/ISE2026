"""Command-line helpers: `flask check-db`."""

import click


def register_cli(app):
    @app.cli.command("check-db")
    def check_db():
        """Verify that the application can connect to its database."""
        from .services.database_check import check_database

        result = check_database()
        if result.ok:
            click.echo(f"OK: connected ({result.dialect} {result.server_version}).")
            return
        click.echo(f"FAILED ({result.category}): {result.hint}", err=True)
        raise SystemExit(1)

    @app.cli.command("create-account")
    @click.option(
        "--role",
        type=click.Choice(["administrator", "doctor", "receptionist", "patient"]),
        required=True,
    )
    @click.option("--name", prompt="Full name")
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_account_command(role, name, email, password):
        """Provision a fictional account from an authorized local console."""
        from .routes.auth import create_account

        try:
            create_account(name, email, password, role)
        except ValueError as exc:
            raise click.ClickException(str(exc)) from None
        click.echo("Account created successfully.")

    @app.cli.command("reset-password")
    @click.option("--email", prompt=True)
    def reset_password(email):
        """Reset an existing account password from the trusted local console."""
        from .extensions import db
        from .models import User
        from .routes.auth import validate_password

        email = email.strip().lower()
        user = User.query.filter_by(email=email).one_or_none()
        if user is None:
            raise click.ClickException("Account not found.")
        password = click.prompt("New password", hide_input=True, confirmation_prompt=True)
        try:
            validate_password(password)
        except ValueError as exc:
            raise click.ClickException(str(exc)) from None
        user.set_password(password)
        db.session.commit()
        click.echo("Password reset successfully. Existing sessions are not revoked.")

    @app.cli.command("audit-data")
    def audit_data():
        """Check workflow consistency without changing records or exposing personal data."""
        from .constants import ROLES
        from .models import Role
        from .services.integrity import integrity_counts

        missing = set(ROLES) - {role.name for role in Role.query.all()}
        counts = {"missing required roles": len(missing), **integrity_counts()}
        for label, count in counts.items():
            click.echo(f"{label}: {count}")
        if any(counts.values()):
            raise click.ClickException("Consistency issues found. No records changed.")
        click.echo("PASS: All data integrity checks passed. No records changed.")
