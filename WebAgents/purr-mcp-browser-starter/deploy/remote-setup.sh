#!/bin/bash
# Remote deployment script for dual-agent browser system

set -e

echo "🚀 Setting up dual-agent browser system..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "📦 Installing Docker..."
    curl -fsSL https://get.docker.com | sh
    sudo usermod -aG docker $USER
    echo "⚠️  Docker installed. You may need to log out and back in for group changes to take effect."
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "📦 Installing Docker Compose..."
    sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
fi

# Create project directory
PROJECT_DIR="$HOME/browser-agents"
mkdir -p "$PROJECT_DIR"
cd "$PROJECT_DIR"

# Clone or update the project
if [ -d ".git" ]; then
    echo "📥 Updating existing project..."
    git pull
else
    echo "📥 Cloning project..."
    # Replace with your actual repo URL when you push to GitHub
    echo "⚠️  Note: Update this script with your Git repository URL"
    # git clone https://github.com/yourusername/purr-mcp-browser-starter.git .
fi

# Create necessary directories
mkdir -p out/{html,md,screenshots,analysis} logs

# Set up environment file
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cat > .env << 'EOF'
# Redis Configuration
REDIS_HOST=redis
REDIS_PORT=6379

# Agent Configuration  
USE_REDIS_AGENTS=1
OUT_DIR=/app/out

# Performance Settings
AGENT_A_WORKERS=3
AGENT_B_WORKERS=2
EOF
fi

# Start services
echo "🐳 Starting Docker services..."
docker-compose up -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 10

# Check service health
echo "🏥 Checking service health..."
docker-compose ps

# Show logs
echo "📜 Recent logs:"
docker-compose logs --tail=20

echo "✅ Setup complete!"
echo ""
echo "🌐 MCP Server: http://$(hostname -I | awk '{print $1}'):8765"
echo "🔍 Redis Commander: http://$(hostname -I | awk '{print $1}'):8081"
echo ""
echo "📡 To access from your local machine:"
echo "   ssh -L 8765:localhost:8765 -L 8081:localhost:8081 $USER@$(hostname -I | awk '{print $1}')"
echo ""
echo "🛠️  Useful commands:"
echo "   docker-compose logs -f     # View logs"
echo "   docker-compose down        # Stop services"
echo "   docker-compose restart     # Restart services"