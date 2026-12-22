
from getpass import getpass

from app import app
from models import User

with app.app_context():

    username = input("Enter admin username: ").strip()
    password = getpass("Enter your password: ")

    user = User.query.filter_by(
        username=username,
        role="Admin"
    ).first()

    if user is None:
        print("Admin account not found.")

    elif user.check_password(password):
        print("SUCCESS: Password is correct.")

    else:
        print("FAILED: Password does not match.")
