# SathiPay

SathiPay is a digital wallet prototype that I built for my individual final project in **Introduction to Software Engineering** at Yunnan University.

The application uses Django, MySQL and server-rendered HTML/CSS. It covers registration, sign-in, a balance dashboard, simulated add funds, person-to-person transfers, transaction history, account details and a simulated QR flow.

This is an academic project. All balances, top-ups, transfers and QR actions are simulated. No bank, payment gateway, merchant or live QR service is connected.

## Demo accounts

| Customer | Phone | Password | Wallet |
|---|---|---|---|
| Aarav Shrestha | `9800000001` | `Sathi@123` | `SP-1001` |
| Nima Gurung | `9800000002` | `Sathi@456` | `SP-1002` |

The demo data is created with:

```powershell
python manage.py seed_demo
```

## Main features

- Customer registration with a zero-balance wallet
- Phone/password sign-in and session-based logout
- Dashboard with balance, wallet ID, quick actions and recent activity
- Simulated add funds with validation
- Transfer to another registered customer
- One shared transaction record visible to both sides
- Atomic debit/credit updates with rollback
- One-use form token and unique request ID to reject duplicate submissions
- Transaction history with all, sent and received filters
- Account details page
- Local QR demo that prefills a transfer; it never charges automatically

## Tech stack

- Python 3.15.2 in the tested environment
- Django 5.2.20
- MySQL 8.0 with PyMySQL
- Server-rendered Django templates
- Plain HTML and CSS, with no JavaScript dependency for the main flows
- Local QR SVG generation with `qrcode`
- Django’s test runner

## Project layout

```text
manage.py
requirements.txt
.env.example
database/setup_mysql.sql
sathipay_project/
wallet/
templates/
static/
docs/
  diagrams/
  screenshots/
```

`wallet/` contains the models, forms, views, services, tokens, utilities, migrations, demo seed command and tests.

## Running locally

1. Create and activate a virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install the dependencies.

```powershell
python -m pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and fill in your own MySQL details and secret key.

```powershell
Copy-Item .env.example .env
```

4. Create the local database and application user. Run the SQL in `database/setup_mysql.sql` using MySQL Workbench or the MySQL command line.

5. Run the migrations and load the demo accounts.

```powershell
python manage.py migrate
python manage.py seed_demo
```

6. Start the development server.

```powershell
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

## Tests

```powershell
python manage.py test wallet -v 2
```

The suite contains 18 tests covering authentication, registration, add funds, transfers, duplicate protection, QR simulation, history and transaction rollback. The recorded final run reported 18 passing tests and no failures or errors.

## Diagrams and screenshots

The diagrams used in the report are kept in:

- `docs/diagrams/drawio/` — editable draw.io sources
- `docs/diagrams/plantuml/` — editable PlantUML sources
- `docs/diagrams/png/` — PNG exports
- `docs/diagrams/svg/` — SVG exports

The actual application screenshots are in:

- `docs/screenshots/desktop/`
- `docs/screenshots/mobile/`

The final report and presentation are submitted separately.

## Limitations

- All money and QR actions are simulated.
- There is no KYC, bank integration, merchant settlement, live QR payment, password reset or multi-factor authentication.
- The app has been tested on a local Windows/MySQL setup, not a production server.
- The project does not claim a formal security, performance or usability audit.

## Academic note

This project was completed as part of the Yunnan University Introduction to Software Engineering course. The source code, diagrams and test evidence are my own work, with AI tools used only as supporting resources as described in the final report.
