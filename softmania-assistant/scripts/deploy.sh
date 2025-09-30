#!/bin/bash

# SoftMania Assistant Deployment Script

set -e

echo "🚀 Deploying SoftMania Assistant..."

# Check if Docker and Docker Compose are installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your configuration before continuing."
    echo "   Especially set a secure ADMIN_TOKEN!"
    exit 1
fi

# Load environment variables
source .env

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p data
mkdir -p logs
mkdir -p nginx/ssl

# Build and start services
echo "🔨 Building and starting services..."
docker-compose down --remove-orphans
docker-compose build --no-cache
docker-compose up -d

# Wait for services to be healthy
echo "⏳ Waiting for services to start..."
sleep 10

# Check service health
echo "🔍 Checking service health..."
if curl -f http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ Backend is healthy"
else
    echo "❌ Backend health check failed"
    docker-compose logs backend
    exit 1
fi

if curl -f http://localhost:3000 > /dev/null 2>&1; then
    echo "✅ Frontend is accessible"
else
    echo "❌ Frontend is not accessible"
    docker-compose logs frontend
    exit 1
fi

# Trigger initial crawl
echo "🕷️  Triggering initial crawl..."
curl -X POST "http://localhost:8000/v1/reindex?admin_token=${ADMIN_TOKEN}" || echo "⚠️  Initial crawl trigger failed - will run on schedule"

echo ""
echo "🎉 SoftMania Assistant deployed successfully!"
echo ""
echo "📍 Services:"
echo "   Frontend: http://localhost:3000"
echo "   Backend API: http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "🔧 Management:"
echo "   View logs: docker-compose logs -f"
echo "   Stop services: docker-compose down"
echo "   Restart: docker-compose restart"
echo "   Trigger crawl: curl -X POST 'http://localhost:8000/v1/reindex?admin_token=${ADMIN_TOKEN}'"
echo ""
echo "📊 Monitor the crawl status at: http://localhost:8000/v1/info"
