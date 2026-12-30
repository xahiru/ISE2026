# MediCare — Hospital Management System

A small but complete **Hospital Management System** built for the final project of
*Introduction to Software Engineering (YN3012180058)*, Yunnan University, 2026.

**Student:** SIDQI SALSABILE — 20243120066
**Instructor:** AHMED ZAHIR

The system is a three-layer Flask + SQLite web application with four roles:
**Patient, Receptionist, Doctor and Administrator**.

---

## 1. Features

| Role | What the role can do |
|------|----------------------|
| **Patient** | Book / cancel an appointment, see only the free slots, read own prescriptions and visit history, view and (simulate) payment of own bills, edit contact details |
| **Receptionist** | Register a patient (unique patient code, optional portal account), search the register, book for a patient, check in on arrival, open bills and record payment |
| **Doctor** | See today's queue, read the previous three visits, record diagnosis and clinical notes, issue a prescription with several medicines, and have the bill generated automatically |
| **Administrator** | Create / deactivate staff accounts, maintain departments and the medicine price list, restock medicines, view management reports (visits and revenue per department, busiest doctors, unpaid bills, low stock) |

Everything is enforced **twice**: in the user interface and on the server
(role guard + database constraint), so a patient cannot open a doctor page and
two users cannot book the same doctor, date and time slot.

---

## 2. Quick start

Requirements: Python 3.10 or newer.

**Easiest way (Windows):** double-click `START_HOSPITAL_APP.bat`. It starts the server and
opens the browser automatically. Keep the black window open while you use the system.

Or from a terminal:

```bash
pip install flask          # once
python run.py
# open http://127.0.0.1:5000
```

The database `instance/hospital.db` is created automatically on the first run,
together with realistic demo data (6 departments, 5 doctors, 5 patients,
10 medicines, today's queue, one completed visit with a paid bill).

To rebuild the database from scratch:

```bash
python -c "from app import create_app; from app.db import new_db; app=create_app(); app.app_context().push(); new_db()"
```

### Demo accounts

| Role | Username | Password |
|------|----------|----------|
| Administrator | `admin` | `admin123` |
| Receptionist | `reception1` | `recep123` |
| Doctor | `dr.ali` (and `dr.mei`, `dr.omar`, `dr.priya`, `dr.liang`) | `doctor123` |
| Patient | `patient1`, `patient2`, `patient3` | `patient123` |

A one-click shortcut for demonstrations is available at `/demo/patient`,
`/demo/receptionist`, `/demo/doctor` and `/demo/admin`. It is controlled by the
`DEMO_MODE` environment variable and is **disabled** with `DEMO_MODE=0`.

---

## 3. A five-minute demonstration script

1. **Patient** (`patient1`) — dashboard shows the next appointment; open
   *Book appointment*, pick a doctor and a date, and watch only the free slots
   appear. Book one.
2. **Receptionist** (`reception1`) — the new booking is in *Today's
   appointments*; press **Check in**.
3. **Doctor** (`dr.ali`) — the patient is in *My queue*; open **Consult**,
   read the previous visits, enter a diagnosis, add two medicines and submit.
4. **Receptionist** — the bill was generated automatically in *Bills*; open it
   and press **Mark as paid**.
5. **Administrator** (`admin`) — *Reports* now includes the visit and the
   revenue; *Medicines* shows the reduced stock.
6. **Patient** — *Prescriptions* shows the treatment, *Bills* shows the paid
   invoice.

---

## 4. Project structure

```
hms/
├── run.py                    # entry point (python run.py)
├── requirements.txt
├── app/
│   ├── __init__.py           # application factory, error pages, filters
│   ├── db.py                 # connection, schema loading, demo seed data
│   ├── schema.sql            # 11 tables, constraints, partial unique index
│   ├── auth.py               # login, logout, role dashboard, demo login
│   ├── utils.py              # role guards, time slots, availability helpers
│   ├── reception.py          # patients, appointments, check-in, bills, slots API
│   ├── doctor.py             # queue, consultation, prescription, history
│   ├── patient.py            # patient portal
│   ├── admin.py              # staff, departments, medicines, reports
│   ├── templates/            # one template per screen + base layout
│   └── static/style.css      # offline stylesheet (no CDN)
├── tests/smoke_test.py       # 44 end-to-end checks with the Flask test client
├── docs/
│   ├── diagrams/             # use case, activity, sequence, ERD, Gantt, architecture
│   └── screenshots/          # screenshots captured from the running application
├── report/                   # final report (DOCX + PDF)
└── slides/                   # presentation (PPTX + PDF)
```

---

## 5. Database

Eleven tables: `users`, `patients`, `doctors`, `departments`, `appointments`,
`medical_records`, `prescriptions`, `prescription_items`, `medicines`, `bills`,
`bill_items` (plus `notifications`).

Three constraints carry requirements:

* **Partial unique index** on `(doctor_id, appointment_date, time_slot)` for live
  appointments — a double booking is impossible, and a cancelled slot becomes
  bookable again.
* **CHECK constraints** on appointment and bill status.
* **Foreign keys with cascades** so no orphan records are possible.

---

## 6. Tests

```bash
python tests/smoke_test.py
```

The script builds a fresh database, then drives the whole hospital day with
four logged-in test clients: login and access control, patient registration,
booking, double-booking refusal, check-in, consultation, automatic billing,
payment, patient portal, 403 checks and the administrator tools.
It prints `RESULT: 44 passed, 0 failed`.

---

## 7. Known limitations

* Payment is simulated (no real gateway).
* No CSRF token — acceptable for a local demonstration, required before
  deployment.
* Notifications are stored in the database and shown in the top bar, not sent
  by SMS or e-mail.
* Single hospital, single currency, no wards, laboratory or insurance.

---

## 8. AI disclosure

An AI assistant (DeepSeek) was used to brainstorm requirements, draft
boilerplate code and CSS, help debug, and check the English of the report.
All requirements, diagrams and code were reviewed, tested and are understood by
the author.
