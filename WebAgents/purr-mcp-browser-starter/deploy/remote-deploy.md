# Remote Deployment Guide

Deploy the dual-agent browser system on a remote machine and access it from your local computer.

## Option 1: Quick Deploy with Script

### On Remote Machine
```bash
# Copy and run the setup script
wget https://raw.githubusercontent.com/yourusername/purr-mcp-browser-starter/main/deploy/remote-setup.sh
chmod +x remote-setup.sh
./remote-setup.sh
```

### On Local Machine
```bash
# SSH tunnel to access services
ssh -L 8765:localhost:8765 -L 8081:localhost:8081 user@remote-server

# Now access locally:
# MCP API: http://localhost:8765
# Redis Commander: http://localhost:8081
```

## Option 2: Manual Deploy via SSH

### 1. Copy Project to Remote
```bash
# From your local machine
rsync -avz --exclude='.venv' --exclude='out/*' \
  /Users/rudlord/ORGANIZED/ACTIVE_PROJECTS/Purrsonal/WebAgents/purr-mcp-browser-starter/ \
  user@remote-server:~/browser-agents/
```

### 2. SSH to Remote and Setup
```bash
ssh user@remote-server

cd ~/browser-agents

# Install Docker (if needed)
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
# Log out and back in

# Start services
docker-compose up -d
```

### 3. Access from Local Machine

#### Option A: SSH Tunnel (Secure)
```bash
# Terminal 1: Create tunnel
ssh -L 8765:localhost:8765 user@remote-server

# Terminal 2: Use the API
curl -X POST http://localhost:8765/mcp/fetch \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

#### Option B: Direct Access (Less Secure)
Update `docker-compose.yml` to expose ports:
```yaml
services:
  mcp-server:
    ports:
      - "0.0.0.0:8765:8765"  # Expose to all interfaces
```

Then access directly: `http://remote-server-ip:8765`

## Option 3: Production Deploy with Nginx

### 1. Install Nginx on Remote
```bash
sudo apt update
sudo apt install nginx certbot python3-certbot-nginx
```

### 2. Configure Nginx Reverse Proxy
```nginx
# /etc/nginx/sites-available/browser-agents
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8765;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
    
    # Basic auth for security
    auth_basic "Browser Agents";
    auth_basic_user_file /etc/nginx/.htpasswd;
}
```

### 3. Enable HTTPS
```bash
sudo certbot --nginx -d your-domain.com
```

## Remote Management

### Monitor Services
```bash
# SSH to remote
ssh user@remote-server

# View logs
cd ~/browser-agents
docker-compose logs -f

# Check agent status
docker-compose ps

# Restart agents
docker-compose restart agent-a-fetcher agent-b-analyst
```

### Scale Agents
```bash
# Run more fetchers for heavy workloads
docker-compose up -d --scale agent-a-fetcher=5 --scale agent-b-analyst=3
```

### Update Code
```bash
# From local machine
rsync -avz --exclude='.venv' --exclude='out/*' \
  ./ user@remote-server:~/browser-agents/

# On remote
ssh user@remote-server
cd ~/browser-agents
docker-compose down
docker-compose build
docker-compose up -d
```

## Performance Tuning for Remote

### 1. Optimize Docker Compose
```yaml
# docker-compose.override.yml
services:
  agent-a-fetcher:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
    environment:
      - CONCURRENT_FETCHES=10
      
  agent-b-analyst:
    deploy:
      resources:
        limits:
          cpus: '1'
          memory: 1G
```

### 2. Redis Persistence
```yaml
services:
  redis:
    command: redis-server --save 60 1 --loglevel warning
    volumes:
      - redis_data:/data
```

### 3. Log Rotation
```bash
# Add to crontab
0 0 * * * find ~/browser-agents/logs -name "*.log" -mtime +7 -delete
0 0 * * * find ~/browser-agents/out -type f -mtime +30 -delete
```

## Security Considerations

### 1. Firewall Rules
```bash
# Only allow SSH and specific ports
sudo ufw allow ssh
sudo ufw allow from YOUR_IP to any port 8765
sudo ufw enable
```

### 2. API Authentication
Add API key authentication to MCP server:
```python
# server/mcp_server.py
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

@app.post("/mcp/fetch")
async def mcp_fetch(
    req: FetchRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials.credentials != os.getenv("API_KEY"):
        raise HTTPException(status_code=403, detail="Invalid API key")
    # ... rest of code
```

### 3. Resource Limits
Prevent abuse with rate limiting:
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/mcp/fetch")
@limiter.limit("10/minute")
async def mcp_fetch(req: FetchRequest):
    # ... your code
```

## Example: Full Remote Setup

```bash
# 1. On local machine - prepare deployment
cd /Users/rudlord/ORGANIZED/ACTIVE_PROJECTS/Purrsonal/WebAgents/purr-mcp-browser-starter
tar -czf browser-agents.tar.gz --exclude='.venv' --exclude='out/*' .

# 2. Copy to remote
scp browser-agents.tar.gz user@remote-server:~/

# 3. SSH to remote and setup
ssh user@remote-server
tar -xzf browser-agents.tar.gz -C ~/browser-agents/
cd ~/browser-agents
docker-compose up -d

# 4. Back on local - create persistent tunnel
# Add to ~/.ssh/config:
Host browser-tunnel
    HostName remote-server
    User your-user
    LocalForward 8765 localhost:8765
    LocalForward 8081 localhost:8081
    ServerAliveInterval 60
    ServerAliveCountMax 3

# Connect
ssh browser-tunnel

# 5. Use the API locally
curl http://localhost:8765/mcp/fetch -d '{"url": "https://example.com"}'
```

## Monitoring Dashboard

Create a simple monitoring page:
```html
<!-- monitoring.html -->
<!DOCTYPE html>
<html>
<head>
    <title>Browser Agents Monitor</title>
    <script>
        async function checkHealth() {
            const response = await fetch('http://localhost:8765/healthz');
            const data = await response.json();
            document.getElementById('status').innerText = data.ok ? '✅ Healthy' : '❌ Unhealthy';
        }
        setInterval(checkHealth, 5000);
    </script>
</head>
<body onload="checkHealth()">
    <h1>Browser Agents Status: <span id="status">Checking...</span></h1>
    <iframe src="http://localhost:8081" width="100%" height="600"></iframe>
</body>
</html>
```

Save this on your local machine and open it while the SSH tunnel is active.