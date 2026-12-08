FROM ghcr.io/astral-sh/uv:0.9.11 AS uv
FROM mcr.microsoft.com/devcontainers/python:3.13
COPY --from=uv /uv /uvx /usr/local/bin/
RUN apt-get update && apt-get install -y --no-install-recommends libpq-dev \
    && rm -rf /var/lib/apt/lists/*
