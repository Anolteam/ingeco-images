# syntax=docker/dockerfile:1.4

# ==============================================================================
# Stage 1: Clone ingeco-db (main) and prepare DB-name-agnostic schema
# ==============================================================================
FROM python:3.12-slim-bookworm AS repo

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

ARG REPO_URL="https://github.com/Anolteam/ingeco-db.git"
ARG REPO_REF="main"
ARG CACHE_BUST="1"

RUN --mount=type=secret,id=github_token,required=false \
    --mount=type=secret,id=db_repo_token,required=false \
    set -eu; \
    TOKEN=""; \
    if [ -f /run/secrets/github_token ]; then \
        TOKEN=$(tr -d '\r\n' < /run/secrets/github_token); \
    elif [ -f /run/secrets/db_repo_token ]; then \
        TOKEN=$(tr -d '\r\n' < /run/secrets/db_repo_token); \
    fi; \
    echo "Cloning ingeco-db (${REPO_REF}, bust=${CACHE_BUST})..."; \
    if [ -n "$TOKEN" ]; then \
        AUTH_URL=$(printf '%s' "$REPO_URL" | sed -E "s|https://|https://x-access-token:${TOKEN}@|"); \
        git clone --depth 1 --branch "$REPO_REF" "$AUTH_URL" /repo; \
    else \
        git clone --depth 1 --branch "$REPO_REF" "$REPO_URL" /repo; \
    fi; \
    rm -rf /repo/.git; \
    test -f /repo/schema_ingeco_connect.sql; \
    test -f /repo/generate_dataset.py; \
    test -f /repo/load_dataset.py; \
    python3 -c 'import pathlib, re; \
src = pathlib.Path("/repo/schema_ingeco_connect.sql").read_text(encoding="utf-8"); \
src = re.sub(r"CREATE\s+DATABASE\b.*?;", "", src, flags=re.IGNORECASE | re.DOTALL); \
src = re.sub(r"USE\s+[^;]+;", "", src, flags=re.IGNORECASE); \
pathlib.Path("/repo/01-schema.sql").write_text(src, encoding="utf-8")'

# ==============================================================================
# Stage 2: MariaDB 10.11 Runtime Image (Schema + Compatibility Migration)
# ==============================================================================
FROM mariadb:10.11 AS db

COPY --from=repo /repo/01-schema.sql /docker-entrypoint-initdb.d/01-schema.sql
COPY 02-compat-schema.sql /docker-entrypoint-initdb.d/02-compat-schema.sql

RUN sed -i 's/\r$//' /docker-entrypoint-initdb.d/01-schema.sql /docker-entrypoint-initdb.d/02-compat-schema.sql

EXPOSE 3306

HEALTHCHECK --interval=5s --timeout=5s --start-period=20s --retries=15 \
    CMD ["healthcheck.sh", "--connect", "--innodb_initialized"]

# ==============================================================================
# Stage 3: Idempotent Fictive Data Seeder Image (100k rows)
# ==============================================================================
FROM python:3.12-slim-bookworm AS seeder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --no-cache-dir "pymysql>=1.1.0" "cryptography>=43.0.0" && \
    groupadd --gid 1001 seedgroup && \
    useradd --uid 1001 --gid 1001 --create-home --shell /usr/sbin/nologin seeduser

COPY --from=repo --chown=seeduser:seedgroup /repo/generate_dataset.py /app/generate_dataset.py
COPY --from=repo --chown=seeduser:seedgroup /repo/load_dataset.py /app/load_dataset.py
COPY --chown=seeduser:seedgroup seed_entrypoint.py /app/seed_entrypoint.py

USER seeduser

ENTRYPOINT ["python3", "/app/seed_entrypoint.py"]
