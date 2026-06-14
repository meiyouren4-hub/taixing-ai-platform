#!/bin/bash
# Deploy Taixing AI Platform to beta.taixing-ai.com
set -e

MODE="${1:-production}"
ENV_FILE="${2:-.env.production}"

echo "=== Taixing AI Platform Deploy ==="
echo "Mode: $MODE"
echo "Env:  $ENV_FILE"
echo ""

# Validate env file
if [ ! -f "$ENV_FILE" ]; then
    echo "Error: $ENV_FILE not found"
    echo "Copy .env.production to $ENV_FILE and fill in values"
    exit 1
fi

# Validate required vars
REQUIRED_VARS=("POSTGRES_PASSWORD" "NEO4J_PASSWORD" "JWT_SECRET" "LLM_API_KEY")
for var in "${REQUIRED_VARS[@]}"; do
    value=$(grep "^${var}=" "$ENV_FILE" | cut -d= -f2-)
    if [ -z "$value" ] || [ "$value" = "change_me_please_use_openssl_rand" ] || [ "$value" = "sk-your-openai-api-key-here" ]; then
        echo "Error: $var is not set or still has default value in $ENV_FILE"
        exit 1
    fi
done

echo "✓ Environment validated"

# Deploy
if [ "$MODE" = "production" ]; then
    echo ""
    echo "Deploying to beta.taixing-ai.com..."
    docker compose --env-file "$ENV_FILE" -f deploy/docker-compose.yml up --build -d

    echo ""
    echo "=== Deployment Complete ==="
    echo "  Frontend: https://beta.taixing-ai.com"
    echo "  Backend:  https://beta.taixing-ai.com/api"
    echo "  Docs:     https://beta.taixing-ai.com/api/docs"
    echo "  Neo4j:    (internal, not exposed)"
    echo ""
    echo "Check status: docker compose ps"
    echo "View logs:    docker compose logs -f"
else
    echo "Deploying locally..."
    docker compose --env-file "$ENV_FILE" -f deploy/docker-compose.yml up --build -d
    echo "Local: http://localhost:8080"
fi
