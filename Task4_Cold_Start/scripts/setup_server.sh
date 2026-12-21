
#!/usr/bin/env bash
set -Eeuo pipefail

echo "===================================="
echo "RAG EC2 SERVER INITIAL SETUP"
echo "===================================="

sudo apt-get update

sudo apt-get upgrade -y

sudo apt-get install -y \
    git \
    curl \
    ca-certificates \
    openssl \
    python3 \
    awscli \
    docker.io \
    docker-compose-v2

sudo systemctl enable --now docker

sudo usermod -aG docker "$USER"

echo
echo "===================================="
echo "INSTALLED VERSIONS"
echo "===================================="

docker --version
docker compose version
git --version
aws --version

echo
echo "SERVER SETUP COMPLETED"

echo "IMPORTANT:"
echo "Log out of SSH and reconnect."
echo "Then verify Docker using docker ps."