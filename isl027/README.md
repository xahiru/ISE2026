# LabReserve Academic

University Laboratory Equipment Reservation and Maintenance Management System

LabReserve Academic is a Software Engineering Final Project for a university laboratory environment. It centralizes equipment reservations, approval decisions, checkout, return, maintenance records and notifications through a role-based web interface.

## Objectives

- Simplify equipment booking and prevent conflicting reservation schedules.
- Improve coordination between borrowers, laboratory staff and administrators.
- Maintain traceable reservation, circulation and maintenance records.

## User Roles

| Role | Responsibilities |
| --- | --- |
| Student | Reserve equipment, view personal reservations and history, cancel eligible bookings and report equipment issues. |
| Teacher | Reserve equipment for academic activities and manage personal bookings and equipment issue reports. |
| Lab Staff | Manage equipment and maintenance, review eligible requests, record checkout and return, and submit personal reservations. |
| Admin | Manage user access and equipment, review reservations, record checkout and return, and supervise maintenance. |

Student accounts are activated at registration; Teacher and Lab Staff accounts require administrator approval. Lab Staff reservation requests require Admin approval. Administrators cannot remove their own administrator access.

## Core Features

- Role-based authentication using a registered email or university ID, profile identity binding and account management.
- Equipment catalogue with name, category, laboratory and current availability filters.
- Reservation scheduling, overlap prevention, approval, rejection and cancellation.
- Reservation details with reviewer information, scheduled times and recorded circulation timestamps when available.
- Checkout eligibility checks, equipment return and maintenance restrictions.
- Maintenance issue reporting, resolution and user-specific notifications.
- Completed reservation history with a 30-day visibility window (undated legacy records are retained).
- Light, Dark, Ocean Blue and Midnight Violet themes with saved browser preferences.

## Technology and Architecture

| Layer | Technology |
| --- | --- |
| Presentation | HTML, CSS, JavaScript, Jinja2 |
| Application | Python 3.11, Flask, Flask-Login, Flask-WTF |
| Data access | Flask-SQLAlchemy, PyMySQL |
| Database | MySQL 8 |
| Development and modelling | Git, GitHub, Draw.io |

The application uses modular Flask routes and SQLAlchemy models. Passwords are hashed, forms are protected against CSRF, and access permissions are enforced on the server. Database transactions and equipment row locks support consistent reservation and circulation operations.

## Database

| Table | Purpose |
| --- | --- |
| `users` | Account identities, roles and credentials |
| `laboratories` | Laboratory names and locations |
| `equipment` | Equipment information and operational status |
| `reservations` | Booking schedules, decisions and circulation timestamps |
| `maintenance` | Equipment issue reports and resolution records |
| `notifications` | User-specific messages and read status |

## Repository Structure

```text
isl027/
|-- app/                  # Models, routes and application initialization
|   |-- static/           # Frontend assets
|   `-- templates/        # Jinja2 pages
|-- docs/
|   |-- screenshots/      # 14 application screenshots
|   |-- uml/              # Editable UML and ER models and exports
|   `-- *.md              # Technical documentation
|-- scripts/              # SQL upgrade scripts
|-- visualizations/
|   |-- exports/          # Four generated technical figures
|   |-- generate_charts.py
|   `-- requirements.txt  # Visualization dependencies only
|-- .env.example
|-- .gitignore
|-- config.py
|-- requirements.txt      # Application dependencies
|-- run.py
`-- README.md
```

## Local Setup (Windows)

Prerequisites: Python 3.11, a running MySQL 8 server, and a modern browser. Run the PowerShell commands from the `isl027` directory.

**1. Create the virtual environment and install dependencies.**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**2. Create the database in MySQL Workbench or the MySQL client.**

```sql
CREATE DATABASE IF NOT EXISTS labreserve_academic
CHARACTER SET utf8mb4;
```

Use a local MySQL account with the necessary privileges on this database.

**3. Configure the environment.**

For a new installation, copy the template and open it for editing:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
notepad .env
```

Set `DATABASE_URL` using your local MySQL credentials and `SECRET_KEY` using a randomly generated value:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

URL-encode special characters in database credentials when necessary. Keep `.env` private. Do not overwrite an existing working configuration.

**4. Initialize a fresh database.**

```powershell
python -m flask --app run:app init-db
```

The command creates the tables, prompts for administrator credentials if no active administrator exists, and seeds three laboratories with 15 equipment records if the laboratory table is empty. Existing databases may require the appropriate SQL upgrade scripts; initialization alone does not migrate an older schema.

**5. Start the application.**

```powershell
python run.py
```

Open <http://127.0.0.1:5000/>. Sign in with the administrator account created during initialization, or register a borrower account. Server restart invalidates existing login sessions.

## Verification

The local verification completed on 12 December 2026 recorded **72/72 documented test cases passed**. The test catalogue combines automated and manual verification; this is not source-code coverage.

| Verification | Recorded result |
| --- | --- |
| Test catalogue | 72 passed, 0 partial, 0 not tested |
| MySQL schema | 6 tables, 41 columns, 7 foreign keys |
| Concurrent overlapping reservations | HTTP 302 and 409; one reservation committed |
| Dashboard response time | Mean 13.32 ms; maximum 71.77 ms |
| Equipment catalogue response time | Mean 8.50 ms; maximum 22.63 ms |
| Persistence | Identical database fingerprints before and after application restart |

Functional regression tests used isolated SQLite databases. The concurrency scenario used a separate MySQL schema with InnoDB and READ COMMITTED isolation. Response times were measured using ten local Flask test-client requests per page against a 2,000 ms target; they do not represent browser loading time or production load performance.

See [Test Cases](docs/TEST_CASES.md) and [Traceability](docs/TRACEABILITY.md) for evidence and verification scope.

## Documentation

| Document | Content |
| --- | --- |
| [Requirements](docs/REQUIREMENTS.md) | Functional and non-functional requirements, business rules |
| [Project Management](docs/PROJECT_MANAGEMENT.md) | Work breakdown, schedule and risks |
| [Use Cases](docs/USE_CASES.md) | Use cases and user stories |
| [Database Setup](docs/DATABASE_SETUP.md) | Configuration, schema and migration guidance |
| [Test Cases](docs/TEST_CASES.md) | Verification scenarios and recorded results |
| [Traceability](docs/TRACEABILITY.md) | Requirements, design and test mappings |
| [AI Disclosure](docs/AI_DISCLOSURE.md) | Development assistance and student responsibility |

### Design Models and Figures

- [Editable UML models](docs/uml/LabReserve_Design.Drawio) and [diagram exports](docs/uml/exports/).
- [Editable MySQL Workbench ER model](docs/uml/LabReserve_ER_Diagram.mwb) and [ER diagram](docs/uml/exports/LabReserve_ER_Diagram.svg).
- [Gantt chart](visualizations/exports/gantt_chart.png), [WBS](visualizations/exports/wbs_hierarchy.png), [system architecture](visualizations/exports/system_architecture.png) and [testing results](visualizations/exports/testing_results.png).

### Application Screenshots

The [screenshot collection](docs/screenshots/) contains 14 views of authentication, role-specific dashboards, equipment management, reservation workflows, maintenance, user management, notifications and history. The screenshots illustrate the local demonstration environment.

## Scope and Limitations

This prototype is intended for local academic demonstration. Password recovery allows eligible active non-Admin accounts to reset passwords using a registered email or university ID without OTP or identity-ownership verification. It is restricted to loopback requests but is not secure for production use. Use demonstration accounts rather than real institutional credentials. No external email service or university system integration is required.

Full fresh-install reproduction, backup restoration and production-scale load testing are outside the recorded verification evidence. The concurrent reservation result applies to the tested scenario, not all possible concurrent operations.

Potential future improvements include verified account recovery, university single sign-on, automated reminders, preventive maintenance scheduling and expanded production security and concurrency testing.
