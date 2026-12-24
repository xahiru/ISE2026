# Deployment Guide

The Hospital Management System is a Flask web application with a SQLite database.
This guide shows four ways to run it. **Option 1 is enough for the course demo.**
Options 3 and 4 depend on the hosting service, whose screens and free plans change often,
so check the provider's own documentation if a step looks different.

| Option | Use it for | Needs |
|---|---|---|
| 1. Run locally (development) | Testing and the live demo | Python 3.9+ |
| 2. Run locally with a production server | Showing a production-style start | Python 3.9+ |
| 3. Docker | Same environment anywhere | Docker Desktop |
| 4. Online hosting | A public link | An account on a hosting service |

## Settings (environment variables)

| Variable | Meaning | Default |
|---|---|---|
| `SECRET_KEY` | Signs login sessions. **Required in production**, long and random. | development value |
| `HMS_ENV` | Set to `production` to refuse to start without a `SECRET_KEY`. | not set |
| `DATABASE_PATH` | Where the SQLite file is stored. | `src/instance/hms.sqlite` |
| `HMS_COOKIE_SECURE` | Set to `1` when the site is served over HTTPS. | `0` |

Create a good secret key with:
```
python -c "import secrets; print(secrets.token_hex(32))"
```

## Option 1: Run locally (development)

```powershell
cd ali080
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r src\requirements-dev.txt
cd src
python seed.py          # creates the database with demo data (run once)
python app.py           # open http://127.0.0.1:5000
```
Debug mode is on, which is fine for development but **must never be used online**.

## Option 2: Run locally with a production server (Windows)

```powershell
cd ali080\src
$env:HMS_ENV = "production"
$env:SECRET_KEY = "paste-a-long-random-value-here"
python seed.py          # only the first time
python -m waitress --listen=127.0.0.1:8000 wsgi:app     # open http://127.0.0.1:8000
```
On Linux or macOS use `gunicorn --bind 127.0.0.1:8000 wsgi:app` instead.

## Option 3: Docker

From the `ali080` folder (where the `Dockerfile` is):
```
docker compose up --build
```
Open http://localhost:8000. The database lives in a Docker volume, so it survives restarts.
The first start creates the demo data automatically. Set your own key first:
```
$env:SECRET_KEY = "paste-a-long-random-value-here"      # PowerShell
docker compose up --build
```
Stop with `Ctrl+C`; remove everything including the data with `docker compose down -v`.

## Option 4: Online hosting (public link)

The app needs a host that runs Python and keeps a writable disk for the SQLite file.
The general steps are the same everywhere:

1. Put the project on GitHub (already done) or upload the `src` folder.
2. Create a Python/Flask web app on the host and point it at `src/wsgi.py` (the object is `app`).
   Hosts that read a `Procfile` use the one in `ali080`.
3. Install the packages from `src/requirements.txt`.
4. Set the environment variables above, with a **new random `SECRET_KEY`** and `HMS_ENV=production`.
5. Run `python seed.py` once from the host's console to create the database.
6. Turn on HTTPS if the host offers it, then set `HMS_COOKIE_SECURE=1`.
7. Open the public address and log in.

Notes:
- Choose a host whose free plan keeps files on disk. Plans that reset the disk on restart will
  lose the database (use a paid disk or a hosted database for real use).
- Some hosting sites are slow or blocked from some countries. If so, the Docker and local options
  above still work for the presentation.

## Before real use (beyond this course project)

The demo accounts and the simulated payment service are for the prototype only.
A real hospital system would also need: changed demo passwords (or none), HTTPS, regular backups
of the database, a real payment provider, and a review against local health-data privacy law.

## Security features already built in
- Passwords stored hashed; login locks for 5 minutes after 3 failures
- Role-based access on every page; patients can only see their own data
- CSRF token on every form; HttpOnly, SameSite cookies; 30-minute idle session timeout
- Audit log of record access and administrator actions
- Application refuses to start in production without a secret key
