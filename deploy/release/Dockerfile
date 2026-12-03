FROM ghcr.io/astral-sh/uv:0.9.11 AS uv

FROM debian:trixie-slim AS runtime-dependencies
WORKDIR /packages
RUN apt-get update \
    && apt-get install --no-install-recommends -y libpq5 nginx valkey-server fonts-dejavu-core fonts-noto-core fonts-noto-cjk libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 \
    && mkdir -p /runtime/usr/bin /runtime/usr/sbin /runtime/etc /runtime/usr/share \
    && cp /usr/bin/valkey-server /runtime/usr/bin/ \
    && cp /usr/sbin/nginx /runtime/usr/sbin/ \
    && cp -a /etc/fonts /etc/nginx /runtime/etc/ \
    && cp -a /usr/share/fonts /usr/share/fontconfig /runtime/usr/share/ \
    && for binary in /usr/bin/valkey-server /usr/sbin/nginx /usr/lib/*-linux-gnu/libpq.so.* /usr/lib/*-linux-gnu/libpango*.so.* /usr/lib/*-linux-gnu/libharfbuzz*.so.*; do \
         echo "$binary"; \
         ldd "$binary" | awk '/=> \// { print $3 } /^\s*\// { print $1 }'; \
       done | sort -u > /packages/runtime-libraries \
    && while read library; do \
         case "$library" in */lib/*|*/lib64/*) cp --parents -L "$(readlink -f "$library")" /runtime/; \
           resolved="$(readlink -f "$library")"; \
           cp -L "$library" "/runtime$(dirname "$resolved")/$(basename "$library")" ;; esac; \
       done < /packages/runtime-libraries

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
COPY --from=runtime-dependencies /runtime/usr/bin/valkey-server /usr/bin/valkey-server
COPY --from=runtime-dependencies /runtime/usr/share/fonts/ /usr/share/fonts/
COPY --from=runtime-dependencies /runtime/etc/fonts/ /etc/fonts/
COPY --from=runtime-dependencies /runtime/usr/share/fontconfig/ /usr/share/fontconfig/
COPY --from=runtime-dependencies /runtime/etc/nginx/mime.types /app/nginx/mime.types
COPY deploy/release/nginx/ /app/nginx/
COPY api api/
COPY api_v2 api_v2/
COPY audit audit/
COPY babybuddy babybuddy/
COPY core core/
COPY custom_activities custom_activities/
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
