# Campus Crunch — Fast Food Ordering System

A university software-engineering prototype built with **Flask, SQLite, Jinja2,
modern CSS and vanilla JavaScript**. The original customer experience — hero,
menu, live search, slide-in cart drawer, checkout, tracking, confetti and staff
kitchen board — is preserved.

This extension adds:

- customer accounts and order history;
- role-based access control for **customer**, **staff** and **admin**;
- customer cancellation and one-click reorder;
- admin menu management with image upload and modal delete confirmation;
- an admin sales dashboard;
- CSRF protection, custom error pages and automated pytest coverage.

---

## 1. Demo accounts

| Role | Username | Password | Email |
|------|----------|----------|-------|
| Admin | `admin` | `admin123` | `admin@campuscruch.local` |
| Staff | `staff` | `staff123` | `staff@campuscruch.local` |
| Customer | `customer1` | `customer123` | `customer1@campuscruch.local` |

Staff sign in at `/staff/login`. Customers sign in at `/login`.

---

## 2. Project structure

```text
fastfood/
├── app.py                         # routes, accounts, RBAC, API, admin
├── schema.sql                     # complete schema for fresh installs
├── seed.py                        # menu, images, three demo accounts
├── migrate.py                     # idempotent migration for an old database
├── requirements.txt
├── README.md
├── instance/
│   └── campus_crunch.db           # generated automatically
├── static/
│   ├── style.css                  # original design (kept untouched)
│   ├── extension.css              # account/admin/print additions
│   ├── js/
│   │   ├── csrf-fetch.js          # adds CSRF header to fetch POSTs
│   │   ├── app.js                 # existing drawer, modal and animations
│   │   ├── extensions.js          # reorder, admin toggle, modal, count-up
│   │   ├── menu.js                # menu/search/product modal
│   │   ├── confirmation.js        # confetti
│   │   └── track.js               # 10-second tracking refresh
│   └── img/                       # local food photos and admin uploads
├── templates/
│   ├── base.html
│   ├── _cart_drawer.html
│   ├── _product_modal.html
│   ├── _admin_nav.html
│   ├── menu.html
│   ├── checkout.html
│   ├── confirmation.html
│   ├── track.html
│   ├── login.html
│   ├── register.html
│   ├── my_orders.html
│   ├── order_detail.html
│   ├── staff_login.html
│   ├── staff_dashboard.html
│   ├── admin_dashboard.html
│   ├── admin_menu.html
│   ├── admin_menu_form.html
│   ├── 403.html
│   └── 404.html
└── tests/
    └── test_app.py
```

---

## 3. Fresh installation

```powershell
cd fastfood
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000>.

A fresh database is created and seeded automatically. You can also initialise it
explicitly:

```powershell
python seed.py
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

---

## 4. Migrating an existing database

**Do this before starting the new version with your old database.** The script
is idempotent and does not delete menu items or order history.

```powershell
# Back up first while the server is stopped.
Copy-Item instance\campus_crunch.db instance\campus_crunch.backup.db
python migrate.py
```

The migration:

1. Adds `users.email` if missing.
2. Rebuilds the `orders` table only when required, preserving every existing
   order and adding nullable `user_id` plus the new `Refunded` payment status.
3. Rebuilds indexes.
4. Adds `admin`, `staff` and `customer1` demo accounts if missing and completes
   missing emails/roles on the seeded accounts.
5. Runs `PRAGMA foreign_key_check` before finishing.

Run it twice if you want to prove idempotency:

```powershell
python migrate.py
python migrate.py
```

Then start the app:

```powershell
python app.py
```

You can migrate a different SQLite file with:

```powershell
python migrate.py path\to\database.db
```

---

## 5. CSRF protection

The project uses a **simple session-based CSRF token**, not Flask-WTF:

- `before_request` creates `session["csrf_token"]` once per browser session.
- Every `POST`, `PATCH` and `DELETE` request must include the token.
- HTML forms send a hidden `csrf_token` field.
- `static/js/csrf-fetch.js` automatically adds an `X-CSRF-Token` header to every
  state-changing `fetch()` call (cart drawer, reorder, availability toggle).
- Requests with missing/invalid tokens receive a friendly 400 page, or a JSON
  400 for API calls.

---

## 6. Configuration and security

Set a strong secret in production:

```powershell
$env:SECRET_KEY = "a-long-random-production-secret"
python app.py
```

Other values near the top of `app.py`:

```python
CURRENCY = os.environ.get("CURRENCY", "CNY")
DELIVERY_FEE = 8.0
FREE_DELIVERY_THRESHOLD = 60.0
TAX_RATE = 0.16
PROMO_CODES = {"SAVE10": 10}
```

The default display currency is **Chinese yuan (CNY)**, and the seeded menu
prices use realistic CNY amounts. `CURRENCY` is a display prefix; changing it
does not perform an exchange-rate conversion. You can switch again with an
environment variable, for example:

```powershell
$env:CURRENCY = "¥"
python app.py
```

Security checks implemented:

- Werkzeug password hashing and `check_password_hash`.
- Parameterised SQL only; ids for `IN (...)` are placeholders.
- Jinja autoescaping remains enabled.
- Server-side cancellation and ownership checks.
- Role decorators (`login_required`, `role_required("staff")`,
  `role_required("admin")`); admins can enter staff pages.
- File upload restricted to PNG/JPG/JPEG/WEBP and 4 MB.
- Custom 403 and 404 pages; friendly 400/413/database error pages.
- Try/except around account, order, cancellation, reorder and admin database
  operations.

---

## 7. Feature routes

| Feature | Route(s) / files |
|---|---|
| Customer register | `GET/POST /register`; `templates/register.html` |
| Customer login/logout | `GET/POST /login`, `POST /logout`; `users` table |
| Header account menu | `templates/base.html`; `static/extension.css` |
| Link order to account | `create_order()` writes `orders.user_id` |
| Role-based access | `login_required`, `role_required` in `app.py` |
| Order history | `GET /my-orders`; `templates/my_orders.html` |
| Reorder | `POST /api/orders/<id>/reorder`; `extensions.js` |
| Printable receipt | `GET /orders/<id>`; `templates/order_detail.html`; print CSS |
| Customer cancel | `POST /orders/<id>/cancel`; My Orders, tracking, receipt |
| Staff board filters | `GET /staff?filter=active\|completed\|cancelled` |
| Staff status flow | `POST /staff/orders/<id>/advance` |
| Staff cancel | `POST /staff/orders/<id>/cancel` |
| Admin menu list | `GET /admin/menu`; `templates/admin_menu.html` |
| Admin add/edit item | `/admin/menu/add`, `/admin/menu/<id>/edit` |
| Admin delete rule | `POST /admin/menu/<id>/delete` |
| Quick availability | `POST /admin/menu/<id>/toggle`; `extensions.js` |
| Admin sales dashboard | `GET /admin/dashboard`; count-up and CSS bars |
| CSRF | `before_request` in `app.py`; `csrf-fetch.js`; hidden form fields |
| Errors | `403.html`, `404.html`; handlers in `app.py` |
| Schema changes | `schema.sql`, `migrate.py`, `seed.py` |
| Tests | `tests/test_app.py`; `pytest` in `requirements.txt` |

---

## 8. Run the automated tests

From the `fastfood` folder, with the virtual environment active:

```powershell
python -m pytest -q
```

The test file uses temporary SQLite databases and covers:

- registration success and duplicate username rejection;
- wrong password rejection;
- customer blocked from `/staff` and `/admin`;
- staff blocked from `/admin`;
- admin allowed in admin and staff areas;
- cancellation allowed on Received;
- cancellation refused on Preparing;
- customer cannot cancel another customer's order;
- staff cannot skip a status;
- order history contains only the logged-in customer's orders;
- admin cannot add a negative price;
- unavailable menu items disappear from `/api/menu`;
- missing CSRF token is rejected.

---

## 9. Food images and uploads

Existing images are stored in `static/img/`; the database stores paths such as
`img/burger-smash.jpg`. Admin uploads are saved to the same folder with a UUID
filename. Missing images fall back to the item emoji and a neutral gradient.

Photo credits are unchanged from the design prototype: Unsplash photos under the
Unsplash License, plus three Wikimedia Commons images (garlic bread, lemonade
and chicken seekh kebab) under their respective CC licences.

---

## 10. Demo notes

- Payments are simulated; no card details are collected.
- Customer cancellations set `payment_status = 'Refunded'` as a simulation.
- Deleting an item used in past orders marks it unavailable instead of removing
  its historical order reference.
- The database file is local and auto-created; only schema, migration, code and
  seed data are source files.
