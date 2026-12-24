# Hospital Management System

**Student:** Fatima - 20243120080  **Course:** Introduction to Software Engineering (Yunnan University)

A web-based Hospital Management System with a patient-centred design. Patients can register their
own account, book and manage appointments and see their records, prescriptions and bills.
Doctors, receptionists and administrators each get their own screens. Access is controlled by role.

## Features by role

| Role | What they can do |
|---|---|
| **Patient** | Register an account, log in, dashboard (appointments, prescriptions, unpaid bills), edit profile, browse doctors by specialty, book / reschedule / cancel appointments, view own medical records, prescriptions and bills, print a bill or receipt |
| **Doctor** | See today's and upcoming appointments, search patients, view full patient history, record diagnosis and prescriptions for a visit |
| **Receptionist** | Register and edit patients, search patients, book / reschedule / cancel appointments for patients, review and edit bills, take (simulated) payment, print receipts |
| **Administrator** | Overview report (patients, appointments, revenue), create staff accounts, activate / deactivate / unlock accounts, reset passwords, add and edit doctors, view the audit log |

## Technology
Python 3.11, Flask, SQLite, HTML/CSS (no JavaScript framework). Tests with pytest.

## Quick start (Windows PowerShell)
```powershell
cd ali080
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r src\requirements-dev.txt
cd src
python seed.py        # creates the database with demo data (run once; running it again resets the data)
python app.py         # open http://127.0.0.1:5000
```

## Demo accounts
| Role | Username | Password |
|---|---|---|
| Patient | `patient1` (also `patient2`) | `Patient@123` |
| Doctor | `dr.sara` (also `dr.ali`, `dr.lina`) | `Doctor@123` |
| Receptionist | `reception` | `Reception@123` |
| Administrator | `admin` | `Admin@123` |

A suggested demo path: log in as `dr.sara` and record today's visit for Demo Patient, then log in as
`reception` and take payment for the new bill, then log in as `patient1` and look at the records,
prescriptions and bills. Finish as `admin` with the overview report and the audit log.

## Tests
```powershell
cd ali080
pytest
```
102 automated test cases cover registration and login, appointments, doctor and receptionist workflows,
billing and payment, administration, and security. Each test names the requirement it checks.

## Project structure
```
ali080/
├── README.md
├── Dockerfile, docker-compose.yml, Procfile     deployment files
├── src/                                          the application
│   ├── app.py, wsgi.py                           start-up (development / production)
│   ├── auth.py, security.py                      login, roles, CSRF protection
│   ├── patient.py, appointments.py               patient portal, doctors and appointments
│   ├── doctor.py, clinical.py                    doctor screens, medical records, audit log
│   ├── reception.py, billing.py, payment_service.py   reception, billing, simulated payment
│   ├── admin.py                                  administrator screens
│   ├── db.py, schema.sql, seed.py                database
│   └── templates/, static/                       pages and styles
├── tests/                                        automated test cases
└── docs/
    ├── requirements/       system overview, stakeholders, functional and non-functional requirements
    ├── project-management/ project plan, WBS, Gantt chart, risks
    ├── use-cases/          use cases, user stories, use case diagram
    ├── uml/                activity diagrams, sequence diagrams, database design
    ├── testing/            test cases
    ├── deployment/         deployment guide
    └── report/             report and presentation
```

## Deployment
See [docs/deployment/deployment-guide.md](docs/deployment/deployment-guide.md): local, production
server, Docker, and online hosting.

## Security features
- Passwords stored hashed; login locks for 5 minutes after 3 failed attempts
- Role-based access control on every page; patients can only see their own data
- CSRF token on every form, HttpOnly and SameSite cookies, 30-minute idle session timeout
- Audit log of record access and administrator actions
- Production mode refuses to start without a secret key

## Limitations of this prototype
- Payment is simulated; no real money is handled
- Patients registered at the reception desk have no online account until one is created
- No email or SMS reminders, password self-service reset, insurance, pharmacy or laboratory modules (out of scope)
- Demo passwords are for demonstration only and must be changed for real use

## Use of AI tools
Parts of this project (documents, diagrams and code) were produced with the help of an AI assistant
(Claude). The course instructor approved the use of AI for diagrams in writing (screenshot kept in
`docs/report/`). All AI-assisted material was reviewed, tested and is understood by the author.
