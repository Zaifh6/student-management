FROM python:3.13-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    DATABASE_PATH=/data/app.db \
    PORT=8000

WORKDIR /srv

# Dependencies first: Docker reuses this layer until a requirements file changes.
COPY requirements.txt requirements-monitoring.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-monitoring.txt

# Run as an unprivileged user that can write only to /data.
RUN useradd --system --uid 10001 --no-create-home appuser \
    && mkdir /data \
    && chown appuser /data

COPY app ./app
COPY wsgi.py ./

# The pipelines pass these in, and the app shows them on /version.
ARG APP_VERSION=local
ARG GIT_COMMIT=unknown
ARG BUILT_BY=local
ENV APP_VERSION=$APP_VERSION GIT_COMMIT=$GIT_COMMIT BUILT_BY=$BUILT_BY

USER appuser
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=60s --start-interval=2s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request as u; u.urlopen(f\"http://127.0.0.1:{os.environ['PORT']}/health\", timeout=4)"]

# gunicorn listens on 0.0.0.0:$PORT. One worker, because the SQLite file and its
# demo data belong to a single process; threads handle parallel requests.
CMD ["gunicorn", "--workers", "1", "--threads", "4", "--access-logfile", "-", "wsgi:app"]
