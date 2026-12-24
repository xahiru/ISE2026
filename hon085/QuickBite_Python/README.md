# QuickBite: Fast Food Ordering System

Final project for Introduction to Software Engineering (2026 Fall Semester), topic 4.

Student: HONARJO MOHAMMAD KAZIM (20243120085)

QuickBite is an ordering system for a small fried-chicken restaurant. Customers order on a **website** or in a **phone app**: they choose and customise a meal, pick pickup or delivery, pay, and follow the order live. The kitchen works from a board of order tickets. The manager marks items sold out and sees the day's sales.

Everything is written in Python. The website and the phone app use the same server, so the rules and prices exist only once.

## What is in Main part that I wanna Show you

| Folder | Contents |
|---|---|
| `prototype/` | The server and the website (Flask, SQLite), with tests. See `prototype/README.md`. |
| `mobile_app/` | The phone app (Kivy), with tests. See `mobile_app/README.md`. |
| `diagrams/` | 17 UML and planning diagrams: draw.io files in `src/`, images in `png/`. |

## Run it (I only use the paython language for it )

Python 3.10 or newer is needed. Open a terminal in this folder.

1. Start the server and the website:

```
cd prototype
pip install -r requirements.txt
python app.py
```

2. Open http://localhost:5000 for customers and http://localhost:5000/staff for the kitchen.

3. In a second terminal, start the phone app:

```
cd mobile_app
pip install -r requirements.txt
python main.py
```

## Demo data

| What | Value |
|---|---|
| Kitchen staff | `staff` / `staff123` |
| Manager | `manager` / `manager123` |
| Card that is approved | `4242 4242 4242 4242`, a future date such as `12/28`, any 3 digits |
| Card that is declined | `4000 0000 0000 0002` |
| Promo code | `STUDENT10` |

## Payment

WeChat Pay, Alipay, credit card and cash. All payments are simulated and no money moves.

## Tests

48 automated tests: 42 for the server and website, 6 for the phone app.

```
cd prototype
python -m unittest

cd ../mobile_app
python -m unittest
```
