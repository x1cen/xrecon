# Multi-stage Dockerfile for FastAPI backend with uv
FROM python:3.12-slim-bookworm

# Install uv from official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Install system dependencies & emoji fonts
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    fonts-dejavu-core \
    fonts-noto-color-emoji \
    && rm -rf /var/lib/apt/lists/*

# Copy pyproject and backend definition
COPY pyproject.toml README.md ./

# Create virtualenv and install dependencies via uv
RUN uv venv /app/.venv && uv pip install --python /app/.venv/bin/python -e .

# Copy application source code
COPY app/ ./app/
COPY run.py ./

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8000

CMD ["sh", "-c", "exec uvicorn app.main:app --host ${BACKEND_CONTAINER_HOST:-0.0.0.0} --port ${BACKEND_PORT:-8000}"]
