# ============================================================
# RUKO — Multi-stage Docker Build
# ============================================================
# Stage 1: Build the React frontend
# Stage 2: Python runtime serving both frontend and API
# ============================================================

# --- Stage 1: Frontend Build --------------------------------
FROM node:22-alpine AS frontend-builder

ARG VITE_ENABLE_UI_PREVIEW=true
ENV VITE_ENABLE_UI_PREVIEW=${VITE_ENABLE_UI_PREVIEW}

WORKDIR /build/frontend

# Install dependencies first for better layer caching.
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --ignore-scripts

# Copy source and build.
COPY frontend/ ./
RUN npm run build

# --- Stage 2: Python Runtime --------------------------------
FROM python:3.11-slim AS runtime

# Install minimal OS dependencies.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies before copying source
# for better layer caching.
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend source, database migrations, and frozen evaluation results.
COPY backend/app ./app
COPY backend/alembic.ini ./alembic.ini
COPY backend/alembic ./alembic
COPY evaluation ./evaluation

# Copy compiled frontend into the static serving path.
# FastAPI mounts this at /assets and falls back to index.html.
RUN mkdir -p ./static/dist
COPY --from=frontend-builder /build/frontend/dist ./static/dist

# Create a non-root user for the runtime process.
RUN addgroup --system --gid 1001 ruko \
    && adduser --system --uid 1001 --ingroup ruko --no-create-home rukouser

# Give the runtime user ownership of the working directory and persistent data volume.
RUN mkdir -p /data /models /cache \
    && chown -R rukouser:ruko /app /data /models /cache

USER rukouser

# Default environment — may be overridden by docker-compose.
ENV RUKO_MODE=local \
    RUKO_HOST=0.0.0.0 \
    RUKO_PORT=3000 \
    RUKO_PRODUCT_PHASE=2 \
    RUKO_LOG_LEVEL=INFO \
    RUKO_LOG_FORMAT=json \
    RUKO_STT_DOWNLOAD_ROOT=/models \
    HF_HOME=/cache/huggingface \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

EXPOSE 3000

# Use exec form so Uvicorn receives signals directly.
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3000"]
