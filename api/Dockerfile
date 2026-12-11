# syntax=docker/dockerfile:1
# B0d: production image of the API, built by the CI (.github/workflows/images.yml), never on the
# VPS. Build context: the repo root (the API reads docs/PROMPT_*.md at run time):
#   docker build -f api/Dockerfile -t griboard-api .
# No dev tools (no pytest, ruff, --reload), one uvicorn process (beta: no shared Redis).

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS build
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /app/api
COPY api/pyproject.toml api/uv.lock api/.python-version ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-install-project

FROM python:3.12-slim-bookworm
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    VOIX_CACHE_DIR=/data/voix-cache \
    VIDEO_CACHE_DIR=/data/video-cache \
    ERREURS_FICHIER=/data/journal/erreurs.jsonl \
    IP_DEPUIS_PROXY=true
# P2: ffmpeg brings every sentence of the voice to the same loudness (app/voice/loudness.py)
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --system --uid 10001 --home-dir /app griboard \
    && mkdir -p /data/voix-cache /data/video-cache /data/journal \
    && chown -R griboard /data
COPY --from=build /opt/venv /opt/venv
WORKDIR /app/api
COPY api/alembic.ini ./
COPY api/migrations ./migrations
COPY api/config ./config
COPY api/app ./app
COPY docs/PROMPT_*.md /app/docs/
ARG VERSION=dev
ENV GRIBOARD_VERSION=$VERSION
USER griboard
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", \
     "--timeout-graceful-shutdown", "20", "--no-server-header"]
