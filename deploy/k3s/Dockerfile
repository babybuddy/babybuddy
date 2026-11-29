FROM ghcr.io/astral-sh/uv:0.9.11 AS uv

FROM python:3.13-slim-bookworm AS backend
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV VIRTUAL_ENV=/opt/venv PATH="/opt/venv/bin:$PATH" \
    UV_CACHE_DIR=/tmp/uv-cache PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=babybuddy.settings.k3s_test
COPY requirements.txt ./
RUN uv venv /opt/venv && uv pip sync --python /opt/venv/bin/python requirements.txt
RUN uv run --no-project python -c "import pywebpush, py_vapid"
ENV UV_NO_CACHE=1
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
USER 1000:1000
EXPOSE 8000
CMD ["uv", "run", "--no-project", "gunicorn", "babybuddy.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "2", "--access-logfile", "-"]

FROM node:24-bookworm-slim AS frontend-build
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
RUN uv python install 3.13
COPY frontend/package.json frontend/package-lock.json ./
RUN uv run --no-project npm ci --ignore-scripts
COPY frontend/ ./
RUN uv run --no-project npm exec -- nuxt generate

FROM nginxinc/nginx-unprivileged:stable-alpine AS frontend
COPY --from=frontend-build /app/.output/public/ /usr/share/nginx/html/
COPY deploy/k3s/nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 3000 8001

FROM frontend-build AS frontend-check
RUN uv run --no-project npm run test:coverage && uv run --no-project npm run typecheck

FROM backend AS release
USER root
RUN apt-get update && apt-get install -y --no-install-recommends nginx supervisor \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /data/media /data/static && chown -R 1000:1000 /data
COPY --from=frontend-build /app/.output/public/ /app/frontend-dist/
COPY deploy/release/ deploy/release/
ENV DJANGO_SETTINGS_MODULE=babybuddy.settings.container DB_NAME=/data/babybuddy.sqlite3
ARG VERSION=1.0.0
ARG REVISION=unknown
LABEL org.opencontainers.image.title="Baby Buddy" \
    org.opencontainers.image.version=$VERSION \
    org.opencontainers.image.revision=$REVISION \
    org.opencontainers.image.source="https://github.com/jairomr/babybuddy"
USER 1000:1000
VOLUME ["/data"]
EXPOSE 8080
CMD ["uv", "run", "--no-project", "python", "-m", "babybuddy.container"]
