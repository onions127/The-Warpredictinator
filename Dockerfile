# One image for worker, web and web-public. Pinned tags; non-root; deps from uv.lock.
FROM ghcr.io/astral-sh/uv:0.13.6 AS uv
FROM python:3.11.18-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never \
    PATH=/app/.venv/bin:$PATH OSINT_DB=/data/osint.db
WORKDIR /app
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project && rm /usr/local/bin/uv
COPY osint ./osint
COPY config ./config
RUN useradd --uid 10001 --no-create-home app && mkdir /data && chown app /data
USER app
CMD ["python", "-m", "osint", "run"]
