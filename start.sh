#!/bin/bash

# VideoFabric Startup Script
# This script starts all required services

set -e

echo "🎬 Starting VideoFabric..."

# Check if Redis is running
if ! docker ps | grep -q videofabric-redis; then
    echo "📦 Starting Redis..."
    docker-compose up -d redis
    sleep 2
fi

# Create Python virtual environment if not exists
if [ ! -d "backend/venv" ]; then
    echo "🐍 Creating Python virtual environment..."
    python3 -m venv backend/venv
fi

# Activate venv and install dependencies
source backend/venv/bin/activate
echo "📥 Installing Python dependencies..."
pip install -q -r backend/requirements.txt

# Start Celery worker in background
echo "🔧 Starting Celery worker..."
cd backend
celery -A tasks worker --loglevel=info &
CELERY_PID=$!
cd ..

# Install frontend dependencies if needed
if [ ! -d "frontend/node_modules" ]; then
    echo "📥 Installing frontend dependencies..."
    cd frontend
    npm install
    cd ..
fi

# Start backend API
echo "🚀 Starting FastAPI backend..."
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
cd ..

# Start frontend
echo "🌐 Starting Next.js frontend..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ VideoFabric is running!"
echo ""
echo "🌐 Frontend: http://localhost:3000"
echo "🔧 Backend API: http://localhost:8000"
echo "📚 API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop all services"

# Handle shutdown
trap "echo ''; echo 'Shutting down...'; kill $CELERY_PID $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" SIGINT SIGTERM

# Wait
wait
