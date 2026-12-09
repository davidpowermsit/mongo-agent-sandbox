#!/usr/bin/env bash
# Install Docker Engine + Compose plugin inside WSL Ubuntu from Docker's official
# apt repository (https://docs.docker.com/engine/install/ubuntu/).
# Nothing is installed on Windows. Run once: bash scripts/install-docker.sh
set -euo pipefail

DOCKER_VERSION="29.10.1"   # pinned Docker Engine version

# 1. Docker's GPG key and apt source (deb822 format).
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt-get update

# 2. Find the full apt version string for the pinned release, e.g. 5:29.10.1-1~ubuntu.26.04~resolute
VERSION_STRING=$(apt-cache madison docker-ce | awk '{print $3}' | grep -F ":${DOCKER_VERSION}-" | head -n1 || true)
if [ -z "$VERSION_STRING" ]; then
    echo "docker-ce ${DOCKER_VERSION} not found. Available versions:" >&2
    apt-cache madison docker-ce >&2
    exit 1
fi
echo "Installing docker-ce ${VERSION_STRING}"

sudo apt-get install -y \
    "docker-ce=${VERSION_STRING}" \
    "docker-ce-cli=${VERSION_STRING}" \
    containerd.io docker-buildx-plugin docker-compose-plugin

# 3. Let the current user run docker without sudo (effectively root access).
sudo usermod -aG docker "$USER"

# 4. Start now and on every WSL boot (systemd must be enabled in /etc/wsl.conf).
sudo systemctl enable --now docker

sudo docker run --rm hello-world
docker --version
docker compose version
echo
echo "Done. Open a NEW terminal (or run 'newgrp docker') so the docker group applies."
