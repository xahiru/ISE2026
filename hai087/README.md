# Power Bank Rental System (prototype)

Student: HAIDARI ALI HUSSAIN (20243120087) - Introduction to Software Engineering, final project.

A simplified web prototype of a shared power bank rental service. Payment, QR scanning and station hardware are **simulated**.

## Run

```
cd hai087/src
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 . The database file `powerbank.db` and sample data are created on first start
(delete the file to reset).

| Role  | Email                  | Password  |
|-------|------------------------|-----------|
| User  | user@demo.com          | User@123  |
| Admin | admin@powerbank.local  | Admin@123 |

## Run the tests

```
python -m unittest discover -s tests -v
```

## Structure

| File | Layer | Purpose |
|------|-------|---------|
| `app.py` | Routes | Web pages, login sessions (15 min timeout), role checks |
| `services.py` | Business logic | Rent, return, fee rule, payment, overdue, admin actions |
| `db.py` | Data access | SQLite schema, transactions, sample data |
| `config.py` | Settings | Price, cap, overdue and lost rules |
| `templates/` | Views | HTML pages |
| `tests/` | Tests | 40 automated test cases |

## Fee rule

`fee = ceil(minutes / 20) x 2.5 CNY`, capped at 20 CNY per 24 h. Over 24 h: one-time 10 CNY penalty. Over 72 h: marked lost, 99 CNY compensation.

## Demo tips

- Simulated QR codes are shown on the Stations page (for example PB-0001).
- On the payment page, tick "Simulate a declined payment" to show payment failure (the user is then blocked from renting).
- As admin, open Overdue and use "Backdate" on an active rental to show overdue handling without waiting 24 hours.

## Not included (out of scope)

Real payment gateway, GPS map, real QR scanning, push notifications, refunds, CSRF protection (a production system would need it).
