FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /srv/finn

RUN groupadd --system finn && useradd --system --gid finn --home-dir /srv/finn finn

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=finn:finn app ./app
COPY --chown=finn:finn migrations ./migrations
COPY --chown=finn:finn alembic.ini ./
COPY --chown=finn:finn scripts ./scripts

USER finn

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers"]
