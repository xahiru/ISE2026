# Electric Bicycle Rental System

Final project for *Introduction to Software Engineering* (YN3012180058),
School of Software, Yunnan University.

A shared electric-bicycle service. A rider finds a station, unlocks a bicycle
with the code on its QR label, rides, locks it at a station, and pays from the
balance on the account. An administrator sees a dashboard of revenue, fleet
health and station load, and manages stations and bicycles.

**Python 3 + Flask + Jinja2 + SQLite.** Every page is a plain HTML form, with
no CSS framework and no ORM. The dashboard charts are CSS and server-rendered
SVG. Only two small scripts exist: `scan.js` opens the camera for the QR label
(a browser gives no page the camera without one) and `ride.js` makes the meter
count. Every rule, the fee included, is decided in Python.

## How to run it

```
pip install -r requirements.txt
python seed.py            # creates ebike.db with sample stations, bicycles and rides
python make_qr_codes.py   # optional: one QR label picture per bicycle in docs/qr/
python tests.py           # optional: the twenty-nine automatic checks
python app.py             # starts the server
```

Then open <http://127.0.0.1:5000>.

| Role | Phone | Password |
|---|---|---|
| Rider | 13900000000 | 123456 |
| Administrator | 13800000000 | admin123 |

`python seed.py` deletes the old database first, so every demonstration starts
from the same state. It also inserts twelve finished rides over the last week,
so the dashboard charts are never empty.

## Files

| File | What it does |
|---|---|
| `app.py` | Every page of the system and the fee rule |
| `analytics.py` | The dashboard queries: week series, fleet summary, station load, sparkline |
| `db.py` | The four tables, the connection, and three query helpers |
| `security.py` | SHA-256 password hashing |
| `seed.py` | Creates the database and inserts the sample data |
| `tests.py` | The twenty-nine automatic checks: one seeded copy, one case at a time |
| `make_qr_codes.py` | Draws one QR label picture per bicycle into `docs/qr/`; never runs as part of the site |
| `templates/base.html` | App shell: side menu, messages, page area, footer |
| `templates/auth_base.html` | Two-column layout of the login and register pages |
| `templates/_icons.html` | The line icons, each drawn once and used by every page |
| `templates/home.html` | Stations, the unlock box, the rider's own numbers |
| `templates/ride.html` | The running ride, live cost, the end-ride form |
| `templates/history.html` | Profile page: account details and ride history |
| `templates/admin.html` | Dashboard: totals, rides per day, fleet donut, station load, latest rentals |
| `templates/admin_bikes.html` | Add bicycles and stations, change a status, move a bicycle |
| `static/style.css` | The only stylesheet; tokens at the top, then one section per page |
| `static/scan.js` | Opens the camera and looks for a QR label |
| `static/ride.js` | Counts the seconds and the fee on the ride page |
| `static/jsQR.js` | Third-party QR decoder (MIT), kept here so scanning works offline |
| `static/img/` | Seven photographs and eight looping GIFs |
| `docs/` | drawio sources of the UML diagrams, the QR labels, page screenshots |

## How the QR scan works

The small square at the left of the unlock box is a button. Press it and the
camera opens in a panel under the box; hold a QR label in front of it and the
ride starts.

1. `static/scan.js` asks the browser for the camera and shows it in a `<video>`.
2. Five times a second it copies the video into a hidden canvas and asks
   `jsQR(pixels)` for the text inside the square.
3. When the text holds a bicycle code (`EB-1001`, `1001`, or a link with one),
   the script stops the camera, writes the code into the text box and submits
   the unlock form. From there it is the normal route in `app.py`, so every
   renting rule is checked in Python, exactly as when the code is typed.

Two practical notes: a browser only gives the camera to `localhost` or HTTPS, so
`http://127.0.0.1:5000` works and a plain LAN address does not; and if the
camera is refused, the text box still works. `make_qr_codes.py` writes one
picture per bicycle into `docs/qr/`; print them, or open one on a phone and
point the camera at it.

## Business rules

1. A ride costs **1.00 CNY per 30 minutes that have started**, minimum 1.00 CNY.
2. A bicycle can be rented only when it is `available` and its battery is at
   least 10 %.
3. A rider can have one active ride at a time.
4. A ride cannot be ended while the balance is lower than the fee.
5. Ending a ride returns the bicycle to the chosen station and takes one percent
   of battery per minute, never below 5 %.

## Tests

`python tests.py` runs twenty-nine checks and prints one line for each. Every
check starts from the same seeded copy of the database, so a run says the same
thing every time. They cover the four unlock refusals, the price and the
balance, the account rules, the role check and the eight administrator actions.
The camera and the clock in the browser are outside the suite and are checked by
hand on the day.

## Database tables

`users` (id, name, phone, password_hash, role, balance, created_at)

`stations` (id, name, address, capacity)

`bikes` (id, code, station_id, battery, status) — status is `available`,
`in_use` or `maintenance`; `station_id` is empty while the bicycle is ridden

`rentals` (id, user_id, bike_id, start_station_id, end_station_id, start_time,
end_time, minutes, fee, status)

## Design notes

Every colour, radius and shadow is a token at the top of `static/style.css`, so
the whole look can be changed in one place:

```css
--blue: #1466e8;  --blue-dark: #0d4fbe;  --cyan: #14c2e6;
--ink: #0d1726;   --muted: #72829b;      --line: #e5ecf6;  --paper: #f3f7fd;
--green: #16a34a; --amber: #e58a00;      --red: #e5484d;
--r-sm: 10px;     --r: 16px;             --r-lg: 24px;     --pill: 999px;
```

Codes, timestamps and money are set in the mono face with
`font-variant-numeric: tabular-nums`, so figures line up in tables and cards.

The pages borrow the vocabulary of a bike-sharing product — a dark side menu
with the brand mark, a hero block, station cards with a capacity bar, a dark
footer — but every effect is plain CSS: the menu links slide in one after
another, station photos zoom inside their frame on hover, the bar chart grows
from the baseline, the donut draws itself, the sparkline draws its line, table
rows fade in one by one, and the fee and dashboard totals tick up once.
`@media (prefers-reduced-motion: reduce)` switches all of it off.

The three dashboard charts use no chart library and no JavaScript: the bars are
flex columns whose height comes from a CSS variable, the donut is four SVG
circles, and each sparkline is one `<polyline>` built by `analytics.sparkline()`.

## Small animations

Every page carries a looping GIF chosen for what the page is about. They are
free LottieFiles animations, so they load as an ordinary `<img>` and need no
player and no JavaScript:

| Where | GIF | What it shows |
|---|---|---|
| Log in | `art-login.gif` | a rider pedalling a blue bicycle |
| Register | `art-register.gif` | a rider on a city bicycle |
| Stations | `icon-pin.gif` | a map pin dropping |
| Ride | `ride-note.gif` | a rider pedalling along |
| Dashboard | `icon-graph.gif` | bars and a line drawing themselves |
| Fleet | `icon-gears.gif` | three gears turning |
| Footer | `foot-courier.gif` | a courier on a yellow bicycle |
| Side menu | `rail-loop.gif` | the rider photograph in a slow loop |

`rail-loop.gif` is the one built from a photograph: a GIF is a stack of frames,
so it is the same picture slowly zoomed. The photographs stay sharp images; only
the small animations loop.

## Screenshots

`docs/screenshots/` holds the eight pages as they look after seeding: login,
register, stations, a running ride, the ride list, the dashboard, the fleet page,
and the page returned to after a ride ends.

## Simulated parts

The assignment allows external integrations to be simulated:

* **QR scan** — the camera and the decoding are real, but a label only carries a
  bicycle code; nothing on a server knows which label is on which frame. Codes
  can also be typed, and both `EB-1001` and `1001` are accepted.
* **Payment** — the fee is taken from the balance in the database; no payment
  gateway is called. The `/topup` route exists so a balance can be raised by
  hand, but no page links to it.
* **Location** — stations are cards instead of a map.

## What is not included

Email or SMS notifications, GPS tracking, a mobile app and card payment. They
are outside the scope of the prototype.
