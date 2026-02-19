#!/bin/bash
set -e

# Colors
GREEN='\033[0;32m'
NC='\033[0m'

echo -e "${GREEN}Starting VPS Setup...${NC}"

# 1. Install Docker if missing
if ! command -v docker &> /dev/null; then
    echo "Installing Docker..."
    curl -fsSL https://get.docker.com -o get-docker.sh
    sh get-docker.sh
    rm get-docker.sh
fi

# 2. Setup Directories
mkdir -p /opt/videofabric/postgres_data
mkdir -p /opt/videofabric/redis_data
mkdir -p /opt/videofabric/models
mkdir -p /opt/videofabric/outputs
mkdir -p /opt/videofabric/uploads

# 3. Permissions (Ensure we can write to them)
chmod -R 777 /opt/videofabric/outputs
chmod -R 777 /opt/videofabric/uploads

# 4. Create .env if missing
if [ ! -f .env ]; then
    echo "Creating default .env..."
    cat > .env << EOL
POSTGRES_USER=videofabric
POSTGRES_PASSWORD=videofabric_secret
POSTGRES_DB=videofabric
REDIS_PASSWORD=redis_secret
HF_TOKEN=
DOMAIN_NAME=localhost
EOL
fi

# 5. Build and Deploy
echo -e "${GREEN}Building and Deploying containers...${NC}"
docker compose -f docker-compose.vps.yml up -d --build

echo -e "${GREEN}Deployment Complete!${NC}"
echo "API is running on port 80/443"
echo "Database is on port 5432"
echo "Redis is on port 6379"
