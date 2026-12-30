# Hospital Management System - container image
# Build:  docker build -t hms .          Run:  docker compose up --build
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HMS_ENV=production \
    DATABASE_PATH=/data/hms.sqlite

WORKDIR /app
COPY src/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ .

# run as a normal user, not root; /data holds the database
RUN useradd --create-home hms && mkdir /data && chown hms /data
USER hms
VOLUME /data
EXPOSE 8000

# first start: create the database with demo data; every start: run the web server
CMD ["sh", "-c", "[ -f \"$DATABASE_PATH\" ] || python seed.py; gunicorn --bind 0.0.0.0:8000 --workers 2 wsgi:app"]
