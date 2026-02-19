#!/bin/bash
set -e

# Configuration
VPS_IP="188.166.93.241"
VPS_USER="root"
MOUNT_POINT="/opt/videofabric"

echo "Starting GPU Node Setup..."

# 1. Install Dependencies
apt-get update
apt-get install -y sshfs docker.compose

# 2. Setup SSH Key (You need to paste the private key)
if [ ! -f ~/.ssh/id_rsa ]; then
    echo "⚠️  SSH Key not found!"
    echo "Please paste your private key into ~/.ssh/id_rsa and chmod 600 it."
    exit 1
fi

# 3. Mount VPS Filesystem
mkdir -p $MOUNT_POINT
echo "Mounting VPS filesystem..."
sshfs -o allow_other,IdentityFile=~/.ssh/id_rsa $VPS_USER@$VPS_IP:/opt/videofabric $MOUNT_POINT

# 4. Start Worker
echo "Starting Worker..."
cd $MOUNT_POINT/deployment

# Check for docker compose v2 vs v1
if docker compose version &> /dev/null; then
    docker compose -f docker-compose.worker.yml up -d
elif docker-compose --version &> /dev/null; then
    docker-compose -f docker-compose.worker.yml up -d
else
    echo "❌ Docker Compose not found!"
    exit 1
fi

echo "✅ GPU Node Connected and Working!"
# Check logs
echo "Checking logs..."
docker logs videofabric-worker

