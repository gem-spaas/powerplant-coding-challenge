# syntax=docker/dockerfile:1

# CPython 3.15 with uv, on Debian slim.
FROM ghcr.io/astral-sh/uv:python3.15-trixie-slim

# tini is PID 1: it reaps zombies and forwards SIGTERM to uvicorn.
# The app user is created here so apt lists are not kept in the image.
RUN apt-get update \
 && apt-get install -y --no-install-recommends tini \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 999 app \
 && useradd --system --gid app --uid 999 --create-home --shell /usr/sbin/nologin app \
 && mkdir /app \
 && chown app:app /app

# Logs are unbuffered. Bytecode is compiled at install time.
# uv copies files out of the cache mount, skips dev dependencies,
# and the venv is first on PATH so the process does not call `uv run`.
ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_DEV=1 \
    UV_CACHE_DIR=/home/app/.cache/uv \
    PATH="/app/.venv/bin:$PATH"

# Install and run as app, not root.
USER app

WORKDIR /app

# Bind-mount the lockfiles so this layer stays the dependency layer only.
RUN --mount=type=cache,target=/home/app/.cache/uv,uid=999,gid=999 \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project

COPY --chown=app:app main.py models.py enums.py logging_config.yaml pyproject.toml uv.lock ./
COPY --chown=app:app helpers ./helpers

EXPOSE 8888

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8888/health')"]

# The base image entrypoint is uv. tini replaces it.
ENTRYPOINT ["tini", "--"]
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8888"]
