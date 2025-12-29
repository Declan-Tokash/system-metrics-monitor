#!/bin/bash

echo "🚀 Starting System Monitoring Application..."

# Check if .env file exists
if [ ! -f backend/.env ]; then
    echo "⚠️  Warning: backend/.env file not found!"
    echo "Please create backend/.env with:"
    echo "  PROMETHEUS_URL=http://prometheus:9090"
    echo "  INFLUXDB_TOKEN=your_token_here"
    echo ""
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Start infrastructure services
echo "📦 Starting infrastructure services..."
docker-compose up -d cadvisor prometheus nginx stress

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 5

# Start backend
echo "🔧 Starting backend..."
cd backend
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate
pip install -q -r requirements.txt

echo "✅ Backend dependencies installed"
echo "🌐 Starting backend server on http://localhost:8000"
echo "📚 API docs available at http://localhost:8000/docs"
echo ""
echo "In another terminal, run:"
echo "  cd frontend && npm install && npm start"
echo ""
echo "Or use Docker Compose:"
echo "  docker-compose up backend frontend"
echo ""

uvicorn main:app --host 0.0.0.0 --port 8000

