# QuickBite prototype (Python)

A small web app for ordering fried chicken. Customers choose and customise a meal, pick pickup or delivery, pay with WeChat Pay, Alipay, a credit card or cash (simulated) and follow their order. Kitchen staff move orders through the kitchen, and the manager marks items sold out and sees the day's sales.

Everything is written in Python with Flask. The database is SQLite through Python's built-in `sqlite3` module. The pages are plain HTML templates that Python fills in, so there is no JavaScript. The same server also answers the phone app in `mobile_app/` with JSON.

## Run it

You need Python 3.10 or newer.

```
cd prototype
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000 for the customer side and http://localhost:5000/staff for the kitchen.

To let a phone or another computer on the same Wi-Fi connect, use `python app.py --lan`.

The first run creates `quickbite.db` with the menu and two staff accounts. Delete that file to start again with a clean database.

## Demo data

| What | Value |
|---|---|
| Kitchen staff login | `staff` / `staff123` |
| Manager login | `manager` / `manager123` |
| Card that is approved | `4242 4242 4242 4242`, any future expiry such as `12/28`, any 3-digit CVV |
| Card that is declined | `4000 0000 0000 0002` |
| Promo code | `STUDENT10` (10% off, up to ¥20) |

## Run the tests

```
python -m unittest -v
```

There are 42 tests. UT-01 to UT-14 check single rules, IT-01 to IT-21 use the real pages, and AT-01 to AT-07 use the JSON addresses of the phone app.

## What each file does

| File | Job |
|---|---|
| `app.py` | The web pages. Each function is one page or one button. It reads the form, calls the logic below and shows a template. |
| `api.py` | The same actions for the phone app, with JSON instead of pages. |
| `orders.py` | Placing, paying for, tracking, cancelling and progressing orders (use cases UC-01 to UC-04). |
| `pricing.py` | Works out prices, delivery fee and discount, and checks the customer's choices. |
| `payment.py` | The four simulated payment methods and the card checks. |
| `order_status.py` | The order life cycle: which status can follow which. It matches the state diagram in the report. |
| `database.py` | Creates the SQLite tables and fills them with the starting data. |
| `menu_data.py` | The menu, prices, options and demo staff accounts. |
| `templates/` | The HTML pages. `base.html` is the frame every page shares. |
| `static/` | The stylesheet and the pictures. |
| `tests/` | Unit and integration tests. |
| `tools/take_screenshots.py` | Optional. Clicks through the app and saves the screenshots used in the report (needs `pip install playwright`). |

## How an order moves

```
PENDING_PAYMENT -> RECEIVED -> PREPARING -> READY -> COMPLETED            (pickup)
PENDING_PAYMENT -> RECEIVED -> PREPARING -> READY -> OUT_FOR_DELIVERY -> COMPLETED   (delivery)
```

An order can be cancelled only while it is waiting for payment or just received. A cash order goes to the kitchen at once and is marked as paid when it is completed. Three failed payments cancel it automatically.
