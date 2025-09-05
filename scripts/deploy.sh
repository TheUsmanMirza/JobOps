#!/bin/bash

# Deployment script for JobOps application
# This script should be run on your EC2 instance

set -e

echo "🚀 Starting JobOps deployment..."

# Configuration
COMPOSE_FILE="docker-compose.prod.yml"
ENV_FILE=".env"

# Check if .env file exists
if [ ! -f "$ENV_FILE" ]; then
    echo "❌ Error: .env file not found!"
    echo "Please create a .env file based on env.example"
    exit 1
fi

# Pull latest images
echo "📥 Pulling latest images..."
docker-compose -f $COMPOSE_FILE pull

# Stop existing containers
echo "🛑 Stopping existing containers..."
docker-compose -f $COMPOSE_FILE down

# Start services
echo "🏃 Starting services..."
docker-compose -f $COMPOSE_FILE up -d

# Wait for services to be healthy
echo "⏳ Waiting for services to be healthy..."
sleep 30

# Run database migrations
echo "🗄️ Running database migrations..."
docker-compose -f $COMPOSE_FILE exec web python manage.py migrate

# Collect static files
echo "📦 Collecting static files..."
docker-compose -f $COMPOSE_FILE exec web python manage.py collectstatic --noinput

# Load initial data (if exists)
echo "📊 Loading initial data..."
docker-compose -f $COMPOSE_FILE exec web python manage.py loaddata fixtures/initial_data.json || echo "No initial data file found, skipping..."

# Show running containers
echo "✅ Deployment completed! Running containers:"
docker-compose -f $COMPOSE_FILE ps

echo "🌐 Application should be available at: http://your-ec2-ip:8000"
echo "📚 API documentation available at: http://your-ec2-ip:8000/api/schema/"
