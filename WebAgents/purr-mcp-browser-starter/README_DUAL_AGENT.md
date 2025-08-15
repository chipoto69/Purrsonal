# Dual-Agent Browser System

A Redis-based dual-agent architecture for web browsing and content analysis.

## Architecture

```mermaid
flowchart LR
    subgraph MCP Interface
    MCP[MCP Server<br/>:8765] 
    end
    
    subgraph Redis Message Bus
    Redis[(Redis<br/>:6379)]
    end
    
    subgraph Agent A
    Fetcher[Async Playwright<br/>Fetcher]
    end
    
    subgraph Agent B  
    Analyst[Summarizer +<br/>Entity Extractor]
    end
    
    subgraph Storage
    FS[File System<br/>out/]
    end
    
    MCP -->|FetchTask| Redis
    Redis -->|FetchTask| Fetcher
    Fetcher -->|FetchResult| Redis
    Redis -->|FetchResult| Analyst
    Analyst -->|AnalysisResult| Redis
    Redis -->|Results| MCP
    
    Fetcher -->|HTML/MD| FS
    Analyst -->|Analysis| FS
```

## Components

### Agent A - Async Playwright Fetcher
- **Purpose**: Fast, deterministic web page fetching
- **Features**:
  - Dual mode: httpx (static) or Playwright (JS rendering)
  - Screenshot capture
  - HTML to Markdown conversion
  - Content-addressed storage (SHA256)
- **Queues**:
  - IN: `browser:tasks`
  - OUT: `browser:results`

### Agent B - Summarizer + Entity Extractor  
- **Purpose**: Content analysis and information extraction
- **Features**:
  - Entity extraction (emails, URLs, names, organizations, etc.)
  - Key sentence extraction
  - Summarization
  - Structured data extraction
- **Queues**:
  - IN: `browser:results`
  - OUT: `analysis:results`

### MCP Server
- **Purpose**: HTTP interface for MCP compatibility
- **Endpoints**:
  - `POST /mcp/fetch` - Fetch and analyze URLs
  - `GET /healthz` - Health check

## Quick Start

### Using Docker (Recommended)

```bash
# Start all services
make docker-up

# Test the system
make test

# View logs
make logs

# Stop services
make docker-down
```

### Local Development

```bash
# Install dependencies
make setup

# Terminal 1: Start Redis
docker run -p 6379:6379 redis:7-alpine

# Terminal 2: Start MCP server
make dev

# Terminal 3: Start agents
make dev-agents

# Test
curl -X POST localhost:8765/mcp/fetch \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

## API Examples

### Basic Fetch (No JS)
```bash
curl -X POST localhost:8765/mcp/fetch \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "render_js": false
  }'
```

### Fetch with JS Rendering + Screenshot
```bash
curl -X POST localhost:8765/mcp/fetch \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com", 
    "render_js": true,
    "screenshot": true
  }'
```

### Fetch without Analysis
```bash
curl -X POST localhost:8765/mcp/fetch \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "analyze": false
  }'
```

## Configuration

### Environment Variables

- `REDIS_HOST` - Redis host (default: localhost)
- `REDIS_PORT` - Redis port (default: 6379)
- `USE_REDIS_AGENTS` - Use Redis agents vs direct mode (default: 1)
- `OUT_DIR` - Output directory (default: ./out)

### Redis Queues

- `browser:tasks` - Fetch tasks for Agent A
- `browser:results` - Fetch results from Agent A
- `analysis:results` - Analysis results from Agent B
- `browser:events` - Real-time event stream
- `analysis:events` - Real-time analysis events

## Output Structure

```
out/
├── html/          # Raw HTML (content-addressed)
├── md/            # Markdown conversions
├── screenshots/   # Page screenshots
└── analysis/      # Analysis results
    ├── *_summary.md
    ├── *_entities.json
    └── *_analysis.json
```

## Scaling

The dual-agent design allows independent scaling:

```yaml
# docker-compose.override.yml
services:
  agent-a-fetcher:
    scale: 5  # Run 5 fetcher instances
  
  agent-b-analyst:
    scale: 2  # Run 2 analyst instances
```

## Monitoring

Access Redis Commander at http://localhost:8081 to monitor:
- Queue depths
- Message flow
- Agent health

## Development

### Adding New Entity Types

Edit `agents/analyst/agent_b.py`:
```python
self.entity_patterns = {
    "emails": r'...',
    "your_new_type": r'your_regex_pattern',
}
```

### Custom Analysis

Extend the `TextAnalyzer` class with new methods:
```python
def extract_custom_data(self, text: str) -> Dict:
    # Your analysis logic
    return results
```

## Troubleshooting

### Agents not processing tasks
- Check Redis connection: `redis-cli ping`
- View agent logs: `docker-compose logs agent-a-fetcher`
- Monitor queues: `redis-cli llen browser:tasks`

### Playwright issues
- Ensure Chromium is installed: `playwright install chromium`
- Check Docker has enough memory (4GB+)

### Slow performance
- Use `render_js: false` for static pages
- Scale fetcher agents: `docker-compose up --scale agent-a-fetcher=3`