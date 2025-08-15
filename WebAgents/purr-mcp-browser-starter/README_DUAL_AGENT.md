# Dual-Service Web Fetching Tool

A Redis-based dual-service architecture for fetching web pages and extracting structured data using pattern matching. This is a deterministic tool designed to be used BY AI agents, not an AI agent itself.

## What This Is

- ✅ **A tool for AI agents** - Provides web fetching capabilities to AI systems
- ✅ **Deterministic** - Same input always produces same output
- ✅ **Fast and scalable** - Parallel processing with Redis queues
- ✅ **Pattern-based extraction** - Reliable regex matching for known patterns

## What This Isn't

- ❌ **Not AI-powered** - No LLM, no intelligence, no understanding
- ❌ **Not autonomous** - Only fetches URLs you explicitly provide
- ❌ **Not a web crawler** - No link following or site exploration
- ❌ **Not a summarizer** - Extracts sentences, doesn't understand meaning

## Architecture

```mermaid
flowchart LR
    subgraph MCP Interface
    MCP[MCP Server<br/>:8765] 
    end
    
    subgraph Redis Message Bus
    Redis[(Redis<br/>:6379)]
    end
    
    subgraph Service A
    Fetcher[Web Page<br/>Fetcher]
    end
    
    subgraph Service B  
    Extractor[Pattern<br/>Extractor]
    end
    
    subgraph Storage
    FS[File System<br/>out/]
    end
    
    MCP -->|FetchTask| Redis
    Redis -->|FetchTask| Fetcher
    Fetcher -->|FetchResult| Redis
    Redis -->|FetchResult| Extractor
    Extractor -->|ExtractedData| Redis
    Redis -->|Results| MCP
    
    Fetcher -->|HTML/MD| FS
    Extractor -->|Patterns| FS
```

## Components

### Service A - Web Fetcher
- **Purpose**: Fast, deterministic web page fetching
- **Features**:
  - Dual mode: httpx (static) or Playwright (JS rendering)
  - Screenshot capture
  - HTML to Markdown conversion
  - Content-addressed storage (SHA256)
- **Queues**:
  - IN: `browser:tasks`
  - OUT: `browser:results`

### Service B - Pattern Extractor  
- **Purpose**: Regex-based pattern matching and data extraction
- **Features**:
  - Entity extraction using regex patterns (emails, URLs, phones, dates, money)
  - Key sentence identification (heuristic-based, NOT AI)
  - Structured data extraction (headers, lists, links)
  - NO LLM/AI - purely deterministic pattern matching
- **Queues**:
  - IN: `browser:results`
  - OUT: `extraction:results`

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

### Fetch without Extraction
```bash
curl -X POST localhost:8765/mcp/fetch \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "extract": false
  }'
```

## Configuration

### Environment Variables

- `REDIS_HOST` - Redis host (default: localhost)
- `REDIS_PORT` - Redis port (default: 6379)
- `USE_REDIS_AGENTS` - Use Redis agents vs direct mode (default: 1)
- `OUT_DIR` - Output directory (default: ./out)

### Redis Queues

- `browser:tasks` - Fetch tasks for Service A
- `browser:results` - Fetch results from Service A  
- `extraction:results` - Extracted data from Service B
- `browser:events` - Real-time fetch events
- `extraction:events` - Real-time extraction events

## Output Structure

```
out/
├── html/          # Raw HTML (content-addressed)
├── md/            # Markdown conversions
├── screenshots/   # Page screenshots
└── extraction/    # Pattern extraction results
    ├── *_entities.json
    ├── *_patterns.json
    └── *_structured.json
```

## Scaling

The dual-agent design allows independent scaling:

```yaml
# docker-compose.override.yml
services:
  service-a-fetcher:
    scale: 5  # Run 5 fetcher instances
  
  service-b-extractor:
    scale: 2  # Run 2 extractor instances
```

## Monitoring

Access Redis Commander at http://localhost:8081 to monitor:
- Queue depths
- Message flow
- Agent health

## Development

### Adding New Pattern Types

Edit `agents/extractor/service_b.py`:
```python
self.entity_patterns = {
    "emails": r'...',
    "your_new_type": r'your_regex_pattern',
}
```

### Custom Pattern Extraction

Extend the `PatternExtractor` class with new methods:
```python
def extract_custom_patterns(self, text: str) -> Dict:
    # Your pattern matching logic
    return matches
```

## Troubleshooting

### Services not processing tasks
- Check Redis connection: `redis-cli ping`
- View service logs: `docker-compose logs service-a-fetcher`
- Monitor queues: `redis-cli llen browser:tasks`

### Playwright issues
- Ensure Chromium is installed: `playwright install chromium`
- Check Docker has enough memory (4GB+)

### Slow performance
- Use `render_js: false` for static pages
- Scale fetcher services: `docker-compose up --scale service-a-fetcher=3`

## Integration with AI Agents

This tool is designed to be used BY AI agents as a web access layer:

```python
# Example: AI Research Agent using this tool
class AIResearchAgent:
    def __init__(self):
        self.web_tool = "http://localhost:8765"
    
    async def research(self, topic):
        # AI decides what to search
        urls = self.identify_relevant_urls(topic)
        
        # Use tool to fetch content
        for url in urls:
            result = await fetch_from_tool(url)
            
            # AI analyzes the extracted data
            if self.is_relevant(result.entities):
                # AI decides next steps...
```

The tool provides:
- **Predictable outputs** for AI consumption
- **Structured data** that AI can reason about
- **Fast parallel fetching** for multiple sources
- **No autonomous decisions** - AI stays in control