# Online Banking System

A simplified online banking prototype built for the Introduction to Software Engineering final project at Yunnan University.

The application uses Python, Flask, SQLite, and Jinja2. It demonstrates registration, simulated OTP authentication, account dashboards, transaction history, beneficiary management, transfers, and deposits.

## Features

- Customer registration with hashed passwords
- Login with a simulated one-time password (OTP)
- Session-based access control for protected pages
- Dashboard with account number, balance, and recent activity
- Transaction history
- Add, list, and remove beneficiaries
- Transfers to saved beneficiaries
- Direct transfers by account number
- Deposits into the signed-in account
- Atomic balance updates and transaction records for transfers and deposits
- Automated tests for transfer and deposit workflows

## Technologies

- Python
- Flask
- SQLite
- Jinja2
- Werkzeug password hashing
- Pytest

## Project structure

```text
mag001/
├── app/
│   ├── __init__.py
│   ├── auth.py
│   ├── banking.py
│   ├── db.py
│   ├── models.py
│   ├── schema.sql
│   ├── static/
│   └── templates/
├── tests/
│   ├── conftest.py
│   ├── test_transfer.py
│   └── test_deposit.py
├── run.py
├── requirements.txt
└── README.md
```

## Setup

Create and activate a virtual environment, then install the dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run the application

```bash
python run.py
```

Open:

```text
http://127.0.0.1:5000
```

The SQLite database is created automatically in `instance/bank.db` on first run.

## Run the tests

```bash
python -m pytest -q
```

Expected result:

```text
13 passed
```

## Notes

- The OTP is simulated and displayed on screen for demonstration purposes.
- No real payment gateway or external banking service is used.
- The report and presentation slides are submitted separately and are not stored in this repository.
