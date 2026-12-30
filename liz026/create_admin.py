
from getpass import getpass

from app import app
from extensions import db
from models import User


def create_admin():

    with app.app_context():

        print("\n===== CREATE ADMIN ACCOUNT =====\n")

        username = input("Enter admin username: ").strip()
        email = input("Enter admin email: ").strip()
        password = getpass("Enter admin password: ")
        confirm_password = getpass("Confirm admin password: ")

        if not username or not email or not password:
            print("\nError: All fields are required.")
            return

        if password != confirm_password:
            print("\nError: Passwords do not match.")
            return

        if len(password) < 8:
            print("\nError: Password must be at least 8 characters.")
            return

        existing_user = User.query.filter(
            (User.username == username) |
            (User.email == email)
        ).first()

        if existing_user:
            print("\nError: Username or email already exists.")
            return

        admin = User(
            username=username,
            email=email,
            role="Admin"
        )

        admin.set_password(password)

        db.session.add(admin)
        db.session.commit()

        print("\nAdmin account created successfully!")


if __name__ == "__main__":
    create_admin()
