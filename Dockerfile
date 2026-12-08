# Stage 1: Build React SPA assets
FROM node:22-alpine AS frontend-builder
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# Stage 2: Python 3.12 runtime with uv
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    DATA_STORAGE_DIR=/app/data \
    PORT=8000 \
    HOST=0.0.0.0

WORKDIR /app

# Install curl for container health checks and uv for deterministic dependency sync
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /uvx /bin/

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src/ ./src/
COPY scripts/ ./scripts/
COPY knowledge_base/manifests/ ./knowledge_base/manifests/
COPY --from=frontend-builder /build/frontend/dist ./frontend/dist

RUN uv sync --frozen --no-dev

# Non-root user with writable persistent /app/data directory (Liara disk mount)
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appuser /app

USER appuser
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/health || exit 1

CMD ["uv", "run", "--no-sync", "uvicorn", "university_rag.main:app", "--host", "0.0.0.0", "--port", "8000"]
