#!/bin/bash
set -e

GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}=== VideoFabric VPS Setup (Direct Install) ===${NC}"

# 1. System packages
echo -e "${GREEN}[1/7] Installing system packages...${NC}"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 python3-pip python3-venv \
    nodejs npm \
    postgresql postgresql-contrib \
    redis-server \
    nginx certbot python3-certbot-nginx \
    git curl 2>/dev/null

# 2. Setup PostgreSQL
echo -e "${GREEN}[2/7] Configuring PostgreSQL...${NC}"
sudo -u postgres psql -tc "SELECT 1 FROM pg_roles WHERE rolname='videofabric'" | grep -q 1 || \
    sudo -u postgres psql -c "CREATE USER videofabric WITH PASSWORD 'videofabric_secret';"
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname='videofabric'" | grep -q 1 || \
    sudo -u postgres psql -c "CREATE DATABASE videofabric OWNER videofabric;"

# Allow remote connections (for GPU worker)
PG_CONF=$(find /etc/postgresql -name postgresql.conf | head -1)
PG_HBA=$(find /etc/postgresql -name pg_hba.conf | head -1)

if [ -n "$PG_CONF" ]; then
    sed -i "s/#listen_addresses = 'localhost'/listen_addresses = '*'/" "$PG_CONF"
    # Add remote access line if not exists
    grep -q "0.0.0.0/0" "$PG_HBA" || echo "host    videofabric    videofabric    0.0.0.0/0    scram-sha-256" >> "$PG_HBA"
    systemctl restart postgresql
fi

# 3. Configure Redis (allow remote for GPU worker)
echo -e "${GREEN}[3/7] Configuring Redis...${NC}"
sed -i 's/^bind 127.0.0.1/bind 0.0.0.0/' /etc/redis/redis.conf
sed -i 's/^# requirepass foobared/requirepass redis_secret/' /etc/redis/redis.conf
systemctl restart redis-server

# 4. Setup Backend
echo -e "${GREEN}[4/7] Setting up Backend...${NC}"
cd /opt/videofabric/backend
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.vps.txt
deactivate

# 5. Create .env
echo -e "${GREEN}[5/7] Creating .env...${NC}"
cat > /opt/videofabric/backend/.env << 'EOF'
DATABASE_URL=postgresql+asyncpg://videofabric:videofabric_secret@localhost:5432/videofabric
REDIS_URL=redis://:redis_secret@localhost:6379/0
CELERY_BROKER_URL=redis://:redis_secret@localhost:6379/0
CELERY_RESULT_BACKEND=redis://:redis_secret@localhost:6379/0
DEVICE=cpu
JWT_SECRET=videofabric_jwt_secret_change_me
LIMIT_STARTER_CREDITS=50
LIMIT_CREATOR_CREDITS=1500
LIMIT_AGENCY_CREDITS=10000
EOF

# 6. Setup Frontend
echo -e "${GREEN}[6/7] Building Frontend...${NC}"
cd /opt/videofabric/frontend
npm install
npm run build

# 7. Create systemd services
echo -e "${GREEN}[7/7] Creating systemd services...${NC}"

# Backend API service
cat > /etc/systemd/system/videofabric-api.service << 'EOF'
[Unit]
Description=VideoFabric API
After=network.target postgresql.service redis-server.service

[Service]
Type=simple
User=root
WorkingDirectory=/opt/videofabric/backend
Environment=PATH=/opt/videofabric/backend/venv/bin:/usr/local/bin:/usr/bin
ExecStart=/opt/videofabric/backend/venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

# Frontend service
cat > /etc/systemd/system/videofabric-frontend.service << 'EOF'
[Unit]
Description=VideoFabric Frontend
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/videofabric/frontend
ExecStart=/usr/bin/npm start
Environment=PORT=3000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

# Nginx config
cat > /etc/nginx/sites-available/videofabric << 'EOF'
server {
    listen 80;
    server_name _;

    # Frontend
    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    # Backend API
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # WebSocket
    location /ws/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }

    # Static files (generated outputs)
    location /outputs/ {
        alias /opt/videofabric/outputs/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
EOF

ln -sf /etc/nginx/sites-available/videofabric /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl restart nginx

# Enable and start services
systemctl daemon-reload
systemctl enable videofabric-api videofabric-frontend
systemctl start videofabric-api
systemctl start videofabric-frontend

echo ""
echo -e "${GREEN}=== DEPLOYMENT COMPLETE ===${NC}"
echo "Frontend:  http://$(curl -s ifconfig.me)"
echo "API:       http://$(curl -s ifconfig.me)/api/docs"
echo "Postgres:  port 5432 (open for GPU worker)"
echo "Redis:     port 6379 (open for GPU worker)"
