FROM python:3.13-slim-bookworm AS dependencies
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev libpq-dev \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /build
COPY requirements.txt ./
RUN python -m venv /opt/venv \
    && /opt/venv/bin/python -m pip install --no-cache-dir -r requirements.txt

FROM node:24-bookworm-slim AS frontend-build
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --ignore-scripts
COPY frontend/ ./
RUN npm exec -- nuxt generate

FROM python:3.13-slim-bookworm AS release
RUN apt-get update && apt-get install -y --no-install-recommends nginx supervisor libpq5 \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /data/media /data/static && chown -R 1000:1000 /data
WORKDIR /app
COPY --from=dependencies /opt/venv /opt/venv
ENV VIRTUAL_ENV=/opt/venv PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=babybuddy.settings.container
COPY api api/
COPY api_v2 api_v2/
COPY babybuddy babybuddy/
COPY core core/
COPY careplans careplans/
COPY countdowns countdowns/
COPY notifications notifications/
COPY dashboard dashboard/
COPY reports reports/
COPY webhooks webhooks/
COPY locale locale/
COPY static static/
COPY manage.py LICENSE ./
COPY --from=frontend-build /build/.output/public/ /app/frontend-dist/
COPY deploy/release/ deploy/release/
ARG VERSION=1.0.2
ARG REVISION=unknown
LABEL org.opencontainers.image.title="Baby Buddy" \
    org.opencontainers.image.version=$VERSION \
    org.opencontainers.image.revision=$REVISION \
    org.opencontainers.image.source="https://github.com/jairomr/babybuddy"
RUN /opt/venv/bin/python -c "import psycopg2; import pywebpush"
USER 1000:1000
VOLUME ["/data"]
EXPOSE 8080
CMD ["/opt/venv/bin/python", "-m", "babybuddy.container"]
