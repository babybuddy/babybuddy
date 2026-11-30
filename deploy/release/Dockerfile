FROM ghcr.io/astral-sh/uv:0.9.11 AS uv

FROM debian:trixie-slim AS runtime-dependencies
WORKDIR /packages
RUN apt-get update \
    && apt-get install --download-only --reinstall --no-install-recommends -y libpq5 nginx libpcre2-8-0 \
    && mkdir /runtime \
    && for package in /var/cache/apt/archives/*.deb; do \
         dpkg-deb --extract "$package" /runtime; \
       done

FROM debian:trixie-slim AS dependencies
COPY --from=uv /uv /usr/local/bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-venv python3-dev gcc libc6-dev libpq-dev ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /build
COPY pyproject.toml uv.lock ./
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_PYTHON_DOWNLOADS=never
RUN uv sync --frozen --no-dev --no-install-project --python /usr/bin/python3

FROM node:24-bookworm-slim AS frontend-build
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --ignore-scripts
COPY frontend/ ./
RUN npm exec -- nuxt generate

FROM gcr.io/distroless/python3-debian13@sha256:7fa0d47901299aa0017c9ef24b8306f72567889977242dce2316b5cb81a06a1f AS release
WORKDIR /app/www/public
ENV PATH=/opt/venv/bin:$PATH PYTHONPATH=/app/www/public PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=babybuddy.settings.container HOME=/config TZ=UTC
COPY --from=dependencies /opt/venv /opt/venv
COPY --from=runtime-dependencies /runtime/usr/lib/ /usr/lib/
COPY --from=runtime-dependencies /runtime/usr/sbin/nginx /usr/sbin/nginx
COPY --from=runtime-dependencies /runtime/etc/nginx/mime.types /app/nginx/mime.types
COPY deploy/release/nginx/ /app/nginx/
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
COPY static /app/static-source/
COPY manage.py LICENSE ./
COPY --from=frontend-build /build/.output/public/ /app/frontend-dist/
ARG VERSION=1.0.6
ARG REVISION=unknown
LABEL org.opencontainers.image.title="Baby Buddy" \
    org.opencontainers.image.version=$VERSION \
    org.opencontainers.image.revision=$REVISION \
    org.opencontainers.image.source="https://github.com/jairomr/babybuddy"
VOLUME ["/config"]
EXPOSE 8000
ENTRYPOINT ["/opt/venv/bin/python", "-m", "babybuddy.container"]
