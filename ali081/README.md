# MediFlow — Smart Hospital Management and Patient Care System

**Course:** Introduction to Software and Engineering  
**University:** Yunnan University, School of Software  
**Student:** Alizada Mohammad (20243120081)

MediFlow is a web-based hospital management system built with Python, Flask and MySQL. It connects appointment scheduling, patient records, staff management and billing in one application.

This is a university demonstration project. Use fictional patient information only. Payments are simulated; no real payment service is connected.

## 1. Features

| Role | Functions |
| --- | --- |
| Administrator | View dashboard statistics, create doctor and receptionist accounts, search/filter staff, edit staff details, activate/deactivate staff, reset staff passwords, manage departments, doctor profiles and availability, view billing. |
| Doctor | Manage own availability, view assigned appointments, record consultations and optional prescriptions, complete visits. |
| Receptionist | Register walk-in patients, book or cancel appointments, check patients in, record simulated payments. |
| Patient | Register and sign in, create or update own patient profile, book or cancel appointments, view own clinical records and invoices, record simulated payments. |

All roles use the same login page. Public registration only creates patient accounts. The first administrator is created using the local terminal. Administrators can then create staff through the application's **Staff Management** page.

## 2. Technologies and project structure

- Backend: Python 3.12 or 3.13, Flask, Flask-Login, Flask-WTF
- Database: MySQL 8, SQLAlchemy ORM, PyMySQL
- Database migrations: Alembic / Flask-Migrate
- Frontend: HTML, Jinja templates, CSS, vanilla JavaScript
- Tests: pytest; isolated SQLite databases for the included acceptance tests

```text
MediFlow/
├── app.py                 Application entry point
├── config.py              Environment and database configuration
├── mediflow/
│   ├── __init__.py        Flask application factory
│   ├── routes/            Request handling, business rules, access control
│   ├── models/            Database table definitions and relationships
│   ├── services/          Database connection and consistency checks
│   ├── utils/             Password hashing, time conversion and logging
│   ├── cli.py             Local administration commands
│   ├── dashboard.py       Role-specific dashboard statistics
│   ├── constants.py       Shared roles and appointment duration
│   ├── extensions.py      Database, migration, login and CSRF setup
│   ├── errors.py          Safe error responses
│   ├── security.py        HTTP security headers
│   └── templating.py      Navigation and template helpers
├── templates/             HTML pages and shared layouts
├── static/                CSS, JavaScript and branding assets
├── migrations/            Six database schema revisions
├── database/              MySQL setup instructions
├── tests/                 Isolated acceptance tests
├── .env.example           Safe configuration template
├── .gitignore             Excludes local secrets and generated files
├── requirements.txt       Runtime dependencies
├── requirements-dev.txt   Test dependencies
└── README.md              Setup and usage guide
```

### Main Python files

| File in `mediflow/routes/` | Responsibility |
| --- | --- |
| `main.py` | Public homepage |
| `auth.py` | Login, registration, account validation, role authorization, dashboard routes |
| `hospital.py` | Staff accounts, staff editing/password reset, departments, doctors, patients, availability |
| `appointments.py` | Booking, cancellation and patient check-in |
| `clinical.py` | Consultation, prescriptions, appointment completion and invoice creation |
| `billing.py` | Invoice viewing and payment recording |
| `health.py` | Application/database status endpoint |
| `__init__.py` | Register all route blueprints |

### Database models

| File in `mediflow/models/` | Tables |
| --- | --- |
| `role.py` | roles |
| `user.py` | users |
| `hospital.py` | departments, doctor_profiles, patient_profiles, doctor_slots |
| `appointment.py` | appointments |
| `clinical.py` | consultations, prescriptions |
| `billing.py` | invoices, payments |
| `base.py` | Shared timestamps and MySQL table options |
| `__init__.py` | Imports model classes for SQLAlchemy |

### Frontend files

| File or folder | Purpose |
| --- | --- |
| `templates/index.html` | Landing page |
| `templates/base.html`, `layout_public.html`, `layout_app.html` | Shared document structure, navigation and page layouts |
| `templates/auth/` | Sign-in, registration and dashboards |
| `templates/hospital/` | Staff directory, staff edit form, hospital lists, appointments, availability |
| `templates/clinical/`, `templates/billing/` | Clinical records and billing pages |
| `templates/components/macros.html` | Reusable interface elements |
| `static/css/mediflow.css` | Page styling, responsive layout and light/dark themes |
| `static/js/app.js` | Sidebar, theme, working-hours picker, prescription entries, record filtering and staff controls |
| `static/js/appointment-picker.js` | Filter available appointment slots by doctor and date |
| `static/js/theme-init.js` | Apply the selected theme before displaying a page |

## 3. How the system works

The browser sends a request to a Flask route. The route validates the current user and submitted data, uses SQLAlchemy models to read or update the database, and renders a Jinja HTML template or redirects to the next page.

The normal appointment workflow is:

```text
Book appointment → Receptionist checks in → Doctor completes consultation
     → Invoice created automatically → Simulated payment recorded
```

A booking reserves a 30-minute doctor slot. Unique database constraints prevent duplicate reservations and multiple payments for one invoice. Cancelling a future appointment releases its slot. Completing a consultation creates one CNY 100.00 invoice in the same transaction.

Security includes password hashing, CSRF tokens on forms, server-side role and ownership checks, input validation and response security headers. Database migrations must remain in the project to reproduce the schema.

## 4. Installation on Windows

### Prerequisites

Install Python 3.12 or 3.13 and MySQL Server 8.0 (or compatible MySQL 8.x). Use MySQL Workbench or the MySQL command line for database administration.

Extract the ZIP to a new folder; open PowerShell in its **MediFlow** directory (the folder containing `app.py`). Do not overwrite your working copy.

```powershell
py -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Option A — Use an existing MediFlow database

Keep your existing database. Privately copy your own working `.env` from the previous project into this directory. Do not run the SQL setup again or recreate the database.

### Option B — Create a fresh database

1. Start MySQL Server. Open MySQL Workbench as a database administrator, or use `mysql -u root -p`.
2. Open `database/setup_mysql.sql`. Replace both example password placeholders privately with different strong passwords, then execute the SQL statements. Do not save those passwords into the submitted SQL file.
3. Copy the example configuration:

   ```powershell
   Copy-Item .env.example .env
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

4. Open `.env` in your editor. Paste the generated value into `SECRET_KEY`. Replace the passwords in `DATABASE_URL` and `TEST_DATABASE_URL` with the matching database-user passwords. URL-encode special characters in the passwords.
5. Keep `MEDIFLOW_ENV=development` for the local demonstration.

### Start the application

```powershell
python -m flask --app app.py check-db
python -m flask --app app.py db upgrade
python -m flask --app app.py db current
python -m flask --app app.py audit-data
```

The migration head should be `0006_billing`. The audit should report zero inconsistencies. The audit does not modify records.

For a fresh database, create the initial administrator:

```powershell
python -m flask --app app.py create-account --role administrator
```

Enter a name, email and password when prompted. Passwords must be 15–128 characters. There are no shared or hard-coded login credentials.

```powershell
python -m flask --app app.py run
```

Open **http://127.0.0.1:5000/**. Sign in as the administrator. To create doctors, first add a department, then use Staff Management. Receptionists can also be created from Staff Management. Patients register through the public page.

For local password recovery, use `python -m flask --app app.py reset-password`. Stop the server with Ctrl+C.

## 5. Demonstration checklist

1. Administrator: add a department, create a doctor and receptionist, search for staff, edit or update a staff account.
2. Doctor: create future availability for a selected date.
3. Patient: register, create a patient profile and book a visit.
4. Receptionist: check the patient in.
5. Doctor: enter fictional consultation details and optionally add a prescription; save and complete the visit.
6. Patient: view the completed clinical record and invoice; record a simulated payment.
7. Administrator: view dashboard metrics and billing. Run the data audit after the demonstration.

## 6. Verification

Run the included acceptance tests from the project directory:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m compileall -q mediflow migrations tests
python -m flask --app app.py routes
python -m flask --app app.py check-db
python -m flask --app app.py audit-data
```

The three included tests create independent temporary SQLite databases and apply all six migrations. They do not use or modify the existing MySQL database.

| Check performed on this submission copy | Result |
| --- | --- |
| Python compilation and unused-import check | Passed |
| JavaScript syntax check | Passed |
| Application startup and route registration (20 routes, including static) | Passed |
| Public pages, registration restrictions, CSRF and security headers | Passed |
| Staff creation, filtering, editing, password reset and deactivation | Passed |
| Complete hospital workflow, duplicate/unauthorized actions, clinical ownership and data integrity | Passed |

**Test result:** 3 acceptance tests passed with Python 3.12 and SQLite. These tests are new submission-level checks, not the earlier full development suite. MySQL connectivity, concurrency behavior on MySQL and a visual browser walkthrough must be verified on the target computer.

## 7. Final submission notes

The package contains the application source, all six migrations, database setup script, required dependencies, README and acceptance tests. Python caches, CSS backup files and unused preview components were removed. Python formatting was standardized, duplicate account validation/creation was consolidated, and shared time helpers were reused. The database schema and existing application routes were retained.

Do not include your personal `.env`, passwords, virtual environment, database dumps or actual patient information in a submitted copy.

Limitations: this is a local academic prototype, not production hospital software. Real payment processing and comprehensive production audit logging are not implemented. Login throttling is process-local; resetting a password does not revoke existing sessions.

AI assistance: ChatGPT assisted with development, tests, cleanup and documentation. The student should verify all results, understand the implementation and explain it during the presentation. Disclose any additional AI-assisted work according to course requirements.
