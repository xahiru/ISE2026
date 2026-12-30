
from getpass import getpass

from app import app
from extensions import db
from models import User

with app.app_context():

    username = input("Enter admin username: ").strip()

    admin = User.query.filter_by(
        username=username,
        role="Admin"
    ).first()

    if admin is None:
        print("Admin account not found.")

    else:
        password = getpass("Enter your new password: ")
        confirm = getpass("Confirm your new password: ")

        if len(password) < 8:
            print("Password must contain at least 8 characters.")

        elif password != confirm:
            print("Passwords do not match.")

        else:
            admin.set_password(password)
            db.session.commit()

            print("Admin password reset successfully!")
