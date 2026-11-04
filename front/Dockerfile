# syntax=docker/dockerfile:1.4
FROM node:22-bookworm-slim AS dev

# Install git, ca-certificates and curl for cloning private repos
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Build arguments for git clone
ARG REPO_URL="https://github.com/Anolteam/ingeco-front.git"
ARG REPO_REF="dev"
ARG GITHUB_TOKEN=""
ARG FRONT_REPO_TOKEN=""

# Clone the repository using BuildKit secret mount or build ARG fallback
RUN --mount=type=secret,id=github_token,required=false \
    --mount=type=secret,id=FRONT_REPO_TOKEN,required=false \
    --mount=type=secret,id=repo_token,required=false \
    set -e; \
    TOKEN=""; \
    if [ -f /run/secrets/github_token ]; then \
        TOKEN=$(cat /run/secrets/github_token | tr -d '\r\n'); \
    elif [ -f /run/secrets/FRONT_REPO_TOKEN ]; then \
        TOKEN=$(cat /run/secrets/FRONT_REPO_TOKEN | tr -d '\r\n'); \
    elif [ -f /run/secrets/repo_token ]; then \
        TOKEN=$(cat /run/secrets/repo_token | tr -d '\r\n'); \
    elif [ -n "$FRONT_REPO_TOKEN" ]; then \
        TOKEN="$FRONT_REPO_TOKEN"; \
    elif [ -n "$GITHUB_TOKEN" ]; then \
        TOKEN="$GITHUB_TOKEN"; \
    fi; \
    echo "Cloning front repository (${REPO_REF})..."; \
    if [ -n "$TOKEN" ]; then \
        AUTH_URL=$(echo "$REPO_URL" | sed -E "s|https://|https://x-access-token:${TOKEN}@|"); \
        git clone --depth 1 --branch "$REPO_REF" "$AUTH_URL" /app; \
        git remote set-url origin "$REPO_URL"; \
    else \
        git clone --depth 1 --branch "$REPO_REF" "$REPO_URL" /app; \
    fi; \
    if [ -f package-lock.json ]; then \
        npm ci; \
    else \
        npm install; \
    fi; \
    # Create template copy to support empty host volume mounts in development
    cp -r /app /app-template

# Copy custom entrypoint
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

# Environment variables for dev and hot reload
ENV NODE_ENV=development
ENV HOST=0.0.0.0
ENV PORT=5173
ENV CHOKIDAR_USEPOLLING=true
ENV WATCHPACK_POLLING=true

EXPOSE 5173

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]
