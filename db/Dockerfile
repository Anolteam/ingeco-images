# syntax=docker/dockerfile:1.4
FROM mysql:8.0 AS db

# Install git and ca-certificates to clone the db repo
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Build arguments for git clone
ARG REPO_URL="https://github.com/Anolteam/ingeco-db.git"
ARG REPO_REF="dev"
ARG GITHUB_TOKEN=""
ARG DB_REPO_TOKEN=""

# Clone the repository using BuildKit secret mount or build ARG fallback
RUN --mount=type=secret,id=github_token,required=false \
    --mount=type=secret,id=DB_REPO_TOKEN,required=false \
    --mount=type=secret,id=repo_token,required=false \
    set -e; \
    TOKEN=""; \
    if [ -f /run/secrets/github_token ]; then \
        TOKEN=$(cat /run/secrets/github_token | tr -d '\r\n'); \
    elif [ -f /run/secrets/DB_REPO_TOKEN ]; then \
        TOKEN=$(cat /run/secrets/DB_REPO_TOKEN | tr -d '\r\n'); \
    elif [ -f /run/secrets/repo_token ]; then \
        TOKEN=$(cat /run/secrets/repo_token | tr -d '\r\n'); \
    elif [ -n "$DB_REPO_TOKEN" ]; then \
        TOKEN="$DB_REPO_TOKEN"; \
    elif [ -n "$GITHUB_TOKEN" ]; then \
        TOKEN="$GITHUB_TOKEN"; \
    fi; \
    echo "Cloning db repository (${REPO_REF})..."; \
    TMP_DIR=$(mktemp -d); \
    if [ -n "$TOKEN" ]; then \
        AUTH_URL=$(echo "$REPO_URL" | sed -E "s|https://|https://x-access-token:${TOKEN}@|"); \
        git clone --depth 1 --branch "$REPO_REF" "$AUTH_URL" "$TMP_DIR"; \
    else \
        git clone --depth 1 --branch "$REPO_REF" "$REPO_URL" "$TMP_DIR"; \
    fi; \
    if [ -f "$TMP_DIR/init.sql" ]; then \
        echo "Found init.sql in repo, copying to /docker-entrypoint-initdb.d/01-init.sql"; \
        cp "$TMP_DIR/init.sql" /docker-entrypoint-initdb.d/01-init.sql; \
    else \
        echo "Warning: init.sql not found in cloned branch $REPO_REF"; \
    fi; \
    rm -rf "$TMP_DIR"; \
    apt-get purge -y --auto-remove git ca-certificates && rm -rf /var/lib/apt/lists/*

EXPOSE 3306
