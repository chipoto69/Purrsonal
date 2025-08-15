#!/bin/bash
# Quick deployment script

set -e

# Configuration
REMOTE_USER=${1:-user}
REMOTE_HOST=${2:-remote-server}
REMOTE_DIR="~/browser-agents"

echo "🚀 Deploying to $REMOTE_USER@$REMOTE_HOST:$REMOTE_DIR"

# Create tarball excluding unnecessary files
echo "📦 Creating deployment package..."
tar -czf deploy.tar.gz \
    --exclude='.venv' \
    --exclude='out/*' \
    --exclude='logs/*' \
    --exclude='__pycache__' \
    --exclude='.git' \
    --exclude='*.pyc' \
    --exclude='deploy.tar.gz' \
    .

# Copy to remote
echo "📤 Copying to remote server..."
scp deploy.tar.gz $REMOTE_USER@$REMOTE_HOST:/tmp/

# Deploy on remote
echo "🔧 Setting up on remote..."
ssh $REMOTE_USER@$REMOTE_HOST << 'ENDSSH'
set -e

# Create directory
mkdir -p ~/browser-agents
cd ~/browser-agents

# Extract files
tar -xzf /tmp/deploy.tar.gz
rm /tmp/deploy.tar.gz

# Create necessary directories
mkdir -p out/{html,md,screenshots,analysis} logs

# Check Docker
if ! command -v docker &> /dev/null; then
    echo "⚠️  Docker not found. Please install Docker first:"
    echo "   curl -fsSL https://get.docker.com | sh"
    echo "   sudo usermod -aG docker $USER"
    exit 1
fi

# Start services
echo "🐳 Starting services..."
docker-compose down 2>/dev/null || true
docker-compose up -d --build

# Wait for services
sleep 10

# Check status
echo "📊 Service status:"
docker-compose ps

echo "✅ Deployment complete!"
ENDSSH

# Clean up local tarball
rm deploy.tar.gz

echo ""
echo "✅ Deployment successful!"
echo ""
echo "📡 To access the services:"
echo "   ssh -L 8765:localhost:8765 -L 8081:localhost:8081 $REMOTE_USER@$REMOTE_HOST"
echo ""
echo "🖥️  Then use locally:"
echo "   API: http://localhost:8765"
echo "   Redis: http://localhost:8081"
echo ""
echo "📋 Or use the client:"
echo "   pip install -r requirements-client.txt"
echo "   python deploy/client.py fetch https://example.com"