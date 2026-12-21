
#!/usr/bin/env bash
set -Eeuo pipefail

START_TIME=$(date +%s)
REPO_ROOT="${REPO_ROOT:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
BRANCH="${BRANCH:-main}"
AWS_REGION="${AWS_REGION:-ap-south-1}"
LOG_GROUP="${LOG_GROUP:-/rag/production}"
HEALTH_URL="${HEALTH_URL:-http://localhost/health}"
RAG_DIR="${RAG_DIR:-}"

log() {
    echo "[$(date '+%F %T')] $*"
}

elapsed() {
    echo "$(( $(date +%s) - $START_TIME ))"
}

fail() {
    log "ERROR: $*"
    exit 1
}

# Locate the existing RAG application.
if [[ -z "$RAG_DIR" ]]; then
    RAG_DIR=$(find "$REPO_ROOT" -type f \
        -name docker-compose.yml \
        -path '*/Task1_Containerise_RAG/*' \
        -print -quit | xargs -r dirname)
fi

[[ -n "$RAG_DIR" && -f "$RAG_DIR/docker-compose.yml" ]] \
    || fail "Cannot locate Task1_Containerise_RAG/docker-compose.yml"

log "Repository: $REPO_ROOT"
log "RAG directory: $RAG_DIR"

# Phase 1: Server preparation.
SERVER_START=$(date +%s)

if ! command -v docker >/dev/null 2>&1; then
    log "Installing Docker..."
    sudo apt-get update
    sudo apt-get install -y docker.io docker-compose-v2
    sudo systemctl enable --now docker
fi

if ! docker compose version >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y docker-compose-v2
fi

if ! docker info >/dev/null 2>&1; then
    sudo systemctl start docker
fi

docker info >/dev/null 2>&1 || fail "Docker daemon is unavailable"

SERVER_SECONDS=$(( $(date +%s) - SERVER_START ))
log "Server preparation: ${SERVER_SECONDS}s"

# Phase 2: Pull latest code.
GIT_START=$(date +%s)

if git -C "$REPO_ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    git -C "$REPO_ROOT" fetch origin "$BRANCH"
    git -C "$REPO_ROOT" checkout "$BRANCH"
    git -C "$REPO_ROOT" pull --ff-only origin "$BRANCH"
else
    fail "Repository is not a Git checkout. Clone it before running deploy.sh."
fi

GIT_SECONDS=$(( $(date +%s) - GIT_START ))
log "Git update: ${GIT_SECONDS}s"

# Phase 3: Production environment.
ENV_START=$(date +%s)

if [[ ! -f "$RAG_DIR/.env" ]]; then
    [[ -f "$RAG_DIR/.env.example" ]] \
        || fail ".env.example is missing"

    cp "$RAG_DIR/.env.example" "$RAG_DIR/.env"

    read -r -p "Production admin username: " ADMIN_USERNAME
    read -r -s -p "Production admin password: " ADMIN_PASSWORD
    echo
    read -r -s -p "Production PostgreSQL password: " POSTGRES_PASSWORD
    echo
    JWT_SECRET=$(openssl rand -hex 32)

    python3 - "$RAG_DIR/.env" "$ADMIN_USERNAME" \
        "$ADMIN_PASSWORD" "$POSTGRES_PASSWORD" "$JWT_SECRET" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
values = {
    "ADMIN_USERNAME": sys.argv[2],
    "ADMIN_PASSWORD": sys.argv[3],
    "POSTGRES_PASSWORD": sys.argv[4],
    "JWT_SECRET": sys.argv[5],
}

lines = path.read_text().splitlines()
for key, value in values.items():
    prefix = key + "="
    lines = [line for line in lines if not line.startswith(prefix)]
    lines.append(f"{key}={value}")

path.write_text("\n".join(lines) + "\n")
path.chmod(0o600)
PY
fi

chmod 600 "$RAG_DIR/.env"

ENV_SECONDS=$(( $(date +%s) - ENV_START ))
log "Environment preparation: ${ENV_SECONDS}s"

# Phase 4: Configure CloudWatch logging.
CW_START=$(date +%s)

if command -v aws >/dev/null 2>&1; then
    if aws sts get-caller-identity >/dev/null 2>&1; then
        aws logs create-log-group \
            --log-group-name "$LOG_GROUP" \
            --region "$AWS_REGION" 2>/dev/null || true

        cat > "$RAG_DIR/docker-compose.cloudwatch.yml" <<EOF
services:
  api:
    logging:
      driver: awslogs
      options:
        awslogs-region: "$AWS_REGION"
        awslogs-group: "$LOG_GROUP"
        awslogs-stream: "rag-api"
        awslogs-create-group: "true"
  worker:
    logging:
      driver: awslogs
      options:
        awslogs-region: "$AWS_REGION"
        awslogs-group: "$LOG_GROUP"
        awslogs-stream: "rag-worker"
        awslogs-create-group: "true"
  nginx:
    logging:
      driver: awslogs
      options:
        awslogs-region: "$AWS_REGION"
        awslogs-group: "$LOG_GROUP"
        awslogs-stream: "rag-nginx"
        awslogs-create-group: "true"
EOF
        COMPOSE_FILES=(-f docker-compose.yml -f docker-compose.cloudwatch.yml)
        log "CloudWatch Docker logging configured."
    else
        log "WARNING: AWS credentials unavailable. Using normal Docker logs."
        COMPOSE_FILES=(-f docker-compose.yml)
    fi
else
    log "WARNING: AWS CLI missing. Using normal Docker logs."
    COMPOSE_FILES=(-f docker-compose.yml)
fi

CW_SECONDS=$(( $(date +%s) - CW_START ))

# Phase 5: Build and start.
BUILD_START=$(date +%s)

cd "$RAG_DIR"

docker compose "${COMPOSE_FILES[@]}" build
docker compose "${COMPOSE_FILES[@]}" up -d

BUILD_SECONDS=$(( $(date +%s) - BUILD_START ))
log "Image build and stack startup: ${BUILD_SECONDS}s"

# Phase 6: Health check.
HEALTH_START=$(date +%s)
HEALTH_OK=false

for attempt in $(seq 1 60); do
    if curl --silent --fail "$HEALTH_URL" >/tmp/rag-health.json; then
        HEALTH_OK=true
        break
    fi
    sleep 5
done

HEALTH_SECONDS=$(( $(date +%s) - HEALTH_START ))

if [[ "$HEALTH_OK" != true ]]; then
    docker compose "${COMPOSE_FILES[@]}" ps
    docker compose "${COMPOSE_FILES[@]}" logs --tail=100
    fail "Health check failed: $HEALTH_URL"
fi

TOTAL_SECONDS=$(elapsed)

mkdir -p "$REPO_ROOT/Task4_Cold_Start/outputs"

cat > "$REPO_ROOT/Task4_Cold_Start/outputs/timing_report.txt" <<EOF
RAG COLD-START DEPLOYMENT REPORT
Date: $(date -Is)
Server preparation: ${SERVER_SECONDS}s
Git update: ${GIT_SECONDS}s
Environment preparation: ${ENV_SECONDS}s
CloudWatch setup: ${CW_SECONDS}s
Image build and stack startup: ${BUILD_SECONDS}s
Health verification: ${HEALTH_SECONDS}s
Total elapsed: ${TOTAL_SECONDS}s
Health URL: ${HEALTH_URL}
Result: SUCCESS
EOF

log "Deployment successful!"
cat /tmp/rag-health.json
cat "$REPO_ROOT/Task4_Cold_Start/outputs/timing_report.txt"