# Zippy: Fast Food Ordering System

Final project for **Introduction to Software**, School of Software, Yunnan University.

- **Student:** AFZALI SAJAD
- **Student ID:** 20243120076
- **Instructor:** AHMAD ZAHIR
- **Submission date:** 20 December 2026

## About the project
Zippy is a web application for ordering fast food online. Customers browse and customise the menu, use promo codes, pay with a simulated card payment and track their order. Kitchen staff move orders through each preparation stage, and a manager adds, edits and hides menu items.

## Features
- Registration and login with hashed passwords and role-based access (customer, staff, admin)
- Menu with 36 items in 6 categories, with extras, removals, sizes and quantity
- Cart, checkout with pickup or delivery (delivery fee 8.00), promo codes `SAVE10` and `WELCOME15`
- Simulated payment gateway (a card ending in `0002` is always declined; a declined payment creates no order)
- Order tracking, order history and cancellation while the order is still *Received*
- Kitchen board for staff and menu management with a sales summary for the manager

## Technology
Python 3.11, Flask, Jinja2, SQLite, Werkzeug (password hashing), pytest.

## How to run
```bash
cd crispybite
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000 in a browser.

Demo accounts: `staff@crispybite.com` / `staff123` (kitchen) and `admin@crispybite.com` / `admin123` (manager). Customers register themselves.

## Tests
```bash
cd crispybite
python -m pytest
```
Result: **9 passed** (TC1 to TC9).

## Repository structure
```
crispybite/            application code (app.py, database.py, templates, static, tests)
docs/
  Zippy_Final_Report.docx
  Zippy_Presentation.pptx
  diagrams/            WBS, Gantt chart, use case, 2 activity, 2 sequence, ER diagram
  screenshots/         screenshots of the running application
```
