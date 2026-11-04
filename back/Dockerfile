# syntax=docker/dockerfile:1.4
FROM python:3.12-slim AS dev

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install git, ca-certificates, and build tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    ca-certificates \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Build arguments for git clone
ARG REPO_URL="https://github.com/Anolteam/ingeco-back.git"
ARG REPO_REF="dev"
ARG GITHUB_TOKEN=""
ARG BACK_REPO_TOKEN=""

# Clone the repository using BuildKit secret mount or build ARG fallback
RUN --mount=type=secret,id=github_token,required=false \
    --mount=type=secret,id=BACK_REPO_TOKEN,required=false \
    --mount=type=secret,id=repo_token,required=false \
    set -e; \
    TOKEN=""; \
    if [ -f /run/secrets/github_token ]; then \
        TOKEN=$(cat /run/secrets/github_token | tr -d '\r\n'); \
    elif [ -f /run/secrets/BACK_REPO_TOKEN ]; then \
        TOKEN=$(cat /run/secrets/BACK_REPO_TOKEN | tr -d '\r\n'); \
    elif [ -f /run/secrets/repo_token ]; then \
        TOKEN=$(cat /run/secrets/repo_token | tr -d '\r\n'); \
    elif [ -n "$BACK_REPO_TOKEN" ]; then \
        TOKEN="$BACK_REPO_TOKEN"; \
    elif [ -n "$GITHUB_TOKEN" ]; then \
        TOKEN="$GITHUB_TOKEN"; \
    fi; \
    echo "Cloning back repository (${REPO_REF})..."; \
    if [ -n "$TOKEN" ]; then \
        AUTH_URL=$(echo "$REPO_URL" | sed -E "s|https://|https://x-access-token:${TOKEN}@|"); \
        git clone --depth 1 --branch "$REPO_REF" "$AUTH_URL" /app; \
        git remote set-url origin "$REPO_URL"; \
    else \
        git clone --depth 1 --branch "$REPO_REF" "$REPO_URL" /app; \
    fi; \
    pip install --no-cache-dir --upgrade pip; \
    if [ -f requirements-dev.txt ]; then \
        pip install --no-cache-dir -r requirements-dev.txt; \
    elif [ -f requirements.txt ]; then \
        pip install --no-cache-dir -r requirements.txt; \
    fi; \
    # Create template copy to support empty host volume mounts in development
    cp -r /app /app-template

# Copy custom entrypoint
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

# Environment variables for dev and hot reload
ENV ENVIRONMENT=development
ENV HOST=0.0.0.0
ENV PORT=8000
ENV CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173","http://front:5173"]

EXPOSE 8000

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
