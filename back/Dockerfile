# syntax=docker/dockerfile:1.4

# ==============================================================================
# Stage 1: Clone ingeco-back (dev) and install production dependencies
# ==============================================================================
FROM python:3.12-slim-bookworm AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    ca-certificates \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

ARG REPO_URL="https://github.com/Anolteam/ingeco-back.git"
ARG REPO_REF="dev"
ARG CACHE_BUST="1"

RUN --mount=type=secret,id=github_token,required=false \
    --mount=type=secret,id=back_repo_token,required=false \
    set -eu; \
    TOKEN=""; \
    if [ -f /run/secrets/github_token ]; then \
        TOKEN=$(tr -d '\r\n' < /run/secrets/github_token); \
    elif [ -f /run/secrets/back_repo_token ]; then \
        TOKEN=$(tr -d '\r\n' < /run/secrets/back_repo_token); \
    fi; \
    echo "Cloning ingeco-back (${REPO_REF}, bust=${CACHE_BUST})..."; \
    if [ -n "$TOKEN" ]; then \
        AUTH_URL=$(printf '%s' "$REPO_URL" | sed -E "s|https://|https://x-access-token:${TOKEN}@|"); \
        git clone --depth 1 --branch "$REPO_REF" "$AUTH_URL" /src; \
    else \
        git clone --depth 1 --branch "$REPO_REF" "$REPO_URL" /src; \
    fi; \
    rm -rf /src/.git; \
    test -f /src/requirements.txt; \
    test -d /src/app

RUN python3 -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir --upgrade pip && \
    /opt/venv/bin/pip install --no-cache-dir -r /src/requirements.txt

# ==============================================================================
# Stage 2: Minimal hardened production runtime
# ==============================================================================
FROM python:3.12-slim-bookworm AS production

RUN apt-get update && apt-get install -y --no-install-recommends \
    tini \
    && rm -rf /var/lib/apt/lists/* && \
    groupadd --gid 1001 appgroup && \
    useradd --uid 1001 --gid 1001 --create-home --shell /usr/sbin/nologin appuser

WORKDIR /app

COPY --from=builder --chown=appuser:appgroup /opt/venv /opt/venv
COPY --from=builder --chown=appuser:appgroup /src/app /app/app

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ENVIRONMENT=production \
    HOST=0.0.0.0 \
    PORT=8000

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=15s --retries=5 \
    CMD ["python3", "-c", "import sys, urllib.request; resp = urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3); sys.exit(0 if resp.status == 200 else 1)"]

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--proxy-headers", "--forwarded-allow-ips", "*"]
