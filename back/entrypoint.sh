#!/bin/sh
set -e

# If /app is empty (e.g. newly mounted empty volume), restore files from template
if [ ! -f /app/pyproject.toml ] && [ ! -f /app/requirements.txt ]; then
    echo "[BACK] No Python project files found in /app, restoring from pre-cloned template..."
    cp -rn /app-template/. /app/ 2>/dev/null || cp -r /app-template/. /app/
fi

# Ensure .env exists in /app if missing
if [ ! -f /app/.env ] && [ -f /app/.env.example ]; then
    echo "[BACK] Initializing .env from .env.example..."
    cp /app/.env.example /app/.env
fi

export HOST=${HOST:-0.0.0.0}
export PORT=${PORT:-8000}

echo "[BACK] Starting backend server with Uvicorn hot reload on ${HOST}:${PORT}..."
exec "$@"
