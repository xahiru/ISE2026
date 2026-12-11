# 🍔 QuickBite — Food Delivery System

Final project for **Introduction to Software Engineering (YN3012180058)**, Yunnan University.

QuickBite is a simplified food delivery platform (similar in idea to Meituan) that connects
**customers**, **restaurants** and **delivery riders**. It is a web app designed to look and
feel like a mobile app.

## Features

| Role | What they can do |
|------|------------------|
| 🙋 Customer | Register / log in, browse and search restaurants, filter by category, add dishes to a cart, check out with a simulated card or cash, track the order live, cancel a pending order, rate a delivered order |
| 👨‍🍳 Restaurant | Accept or reject new orders, mark orders as preparing and ready, open or close the restaurant, add / edit / delete dishes with a photo (upload or choose from the gallery), mark dishes as sold out |
| 🛵 Rider | See available delivery jobs, take a job (max 2 at a time), mark it picked up and delivered, see earnings |

Payment is **simulated**: no real money is used. The test card `4000 0000 0000 0002` is always
declined so the failure path can be demonstrated.

## How to run (Windows)

Double-click **`run.bat`**, or in a terminal inside this folder:

```bash
pip install -r requirements.txt
python app.py
```

Then open <http://127.0.0.1:5000>. The database (`quickbite.db`) is created automatically with demo data.

To reset all data: delete `quickbite.db` and start again, or run `flask --app app init-db`.

### Demo accounts (password: `demo123`)

| Role | Email |
|------|-------|
| Customer | customer@demo.com |
| Restaurant (Lanzhou Noodle Bar) | noodle@demo.com |
| Other restaurants | burger@demo.com, pizza@demo.com, sushi@demo.com, taco@demo.com, curry@demo.com, green@demo.com (closed) |
| Rider | rider@demo.com, rider2@demo.com |

**Demo tip:** open the customer, restaurant and rider in three different browsers
(or one normal window + private windows) to show a full order going through the system.

## Running the tests

```bash
python -m pytest -v
```

20 automated test cases (TC01–TC20) cover registration, login, access control, search, cart,
checkout, payment failure, minimum order, the full order life cycle, refunds, rider job
conflicts, cancelling, menu management and photo upload.

## Technology

- **Python 3 + Flask** — web framework
- **SQLite** — database (single file, no installation)
- **Jinja2 templates + HTML/CSS** — mobile-style user interface (no external libraries)
- **pytest** — automated testing
- **Git / GitHub** — version control

## Project structure

```
app.py              routes and business logic (FR numbers in comments)
db.py               database connection and demo data
schema.sql          database tables
templates/          HTML pages (customer/, restaurant/, rider/, auth/)
static/style.css    design
static/img/food/    food photos (see CREDITS.md)
static/uploads/     photos uploaded by restaurants
static/app.js       small interface helpers
tests/test_app.py   automated test cases
```

## Order life cycle

```
PENDING → ACCEPTED → PREPARING → READY → PICKED_UP → DELIVERED
PENDING → REJECTED   (restaurant)
PENDING → CANCELLED  (customer)
```

## Photo credits

All food photos are from [Unsplash](https://unsplash.com) and are used under the
[Unsplash License](https://unsplash.com/license), which allows free use. The photographers are
listed in `static/img/food/CREDITS.md`. Icons are from the open-source Feather icon set (MIT License).
