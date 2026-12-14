# syntax=docker/dockerfile:1.4

# ==============================================================================
# Stage 1: Clone ingeco-front (dev) and build static Vite production bundle
# ==============================================================================
FROM node:22-bookworm-slim AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

ARG REPO_URL="https://github.com/Anolteam/ingeco-front.git"
ARG REPO_REF="dev"
ARG CACHE_BUST="1"
ARG VITE_API_URL="/api/v1"

WORKDIR /app

RUN --mount=type=secret,id=github_token,required=false \
    --mount=type=secret,id=front_repo_token,required=false \
    set -eu; \
    TOKEN=""; \
    if [ -f /run/secrets/github_token ]; then \
        TOKEN=$(tr -d '\r\n' < /run/secrets/github_token); \
    elif [ -f /run/secrets/front_repo_token ]; then \
        TOKEN=$(tr -d '\r\n' < /run/secrets/front_repo_token); \
    fi; \
    echo "Cloning ingeco-front (${REPO_REF}, bust=${CACHE_BUST})..."; \
    if [ -n "$TOKEN" ]; then \
        AUTH_URL=$(printf '%s' "$REPO_URL" | sed -E "s|https://|https://x-access-token:${TOKEN}@|"); \
        git clone --depth 1 --branch "$REPO_REF" "$AUTH_URL" /app; \
    else \
        git clone --depth 1 --branch "$REPO_REF" "$REPO_URL" /app; \
    fi; \
    rm -rf /app/.git; \
    test -f /app/package.json; \
    test -f /app/package-lock.json

RUN --mount=type=secret,id=carto_api_key,required=false \
    set -eu; \
    CARTO_KEY=""; \
    if [ -f /run/secrets/carto_api_key ]; then \
        CARTO_KEY=$(tr -d '\r\n' < /run/secrets/carto_api_key); \
    fi; \
    npm ci && \
    VITE_API_URL="${VITE_API_URL}" VITE_CARTO_API_KEY="${CARTO_KEY}" npm run build

# ==============================================================================
# Stage 2: Unprivileged Nginx static & reverse-proxy runtime
# ==============================================================================
FROM nginxinc/nginx-unprivileged:1.27-alpine AS production

COPY --chown=101:101 nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder --chown=101:101 /app/dist /usr/share/nginx/html

EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=5 \
    CMD ["wget", "-qO-", "http://127.0.0.1:8080/healthz"]

CMD ["nginx", "-g", "daemon off;"]
