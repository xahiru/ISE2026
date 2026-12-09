# SathiPay

SathiPay is my final project for Introduction to Software Engineering. It is a simple digital wallet for Nepal. The working app uses Django, MySQL and plain HTML/CSS. Every balance and payment is simulated.

## What is in this folder

- A working Django wallet app with sign-in, registration, logout, dashboard, add funds, send money, transaction history, account details and a simulated QR page.
- A MySQL database setup file.
- Django templates, CSS, fonts and the SathiPay logo.
- Automated tests for the main wallet rules.

## Demo accounts

| Customer | Phone | Password |
|---|---|---|
| Aarav Shrestha | 9800000001 | Sathi@123 |
| Nima Gurung | 9800000002 | Sathi@456 |

## Running it

You need Python and MySQL 8.0.

1. Open `database/setup_mysql.sql`, change the database password, and run it in MySQL as an administrator.
2. Copy `.env.example` to `.env` and use the same database password. For local development, set `DJANGO_DEBUG=1` so Django serves the CSS and logo.
3. Create and activate a virtual environment.
4. Install the packages:

```powershell
python -m pip install -r requirements.txt
```

5. Create the tables and demo data:

```powershell
python manage.py migrate
python manage.py seed_demo
```

6. Start the app:

```powershell
python manage.py runserver
```

Then open `http://127.0.0.1:8000/login/`. New customers can choose **Create a wallet** on the sign-in page. A new wallet starts with a zero balance and can use the simulated add-funds flow.

## Tests

```powershell
python manage.py test
```

The project has tests for registration, successful transfers, insufficient funds, invalid amounts, duplicate submissions, add funds, QR simulation, login and CSRF protection.

## Notes

No database or `.env` file is included in this repository. The database should be recreated with the migrations and seed command above.

All money in this project is simulated. No real bank, card, payment gateway or live QR service is connected.

The interface is server-rendered with Django templates and plain forms. No JavaScript file is required.
