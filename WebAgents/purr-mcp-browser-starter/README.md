# purr-mcp-browser — MCP Web Fetching and Extraction Tool

A fast, deterministic tool for fetching web pages and extracting structured data. Designed to be used BY AI agents as a reliable web access layer.  
Exposed over HTTP with MCP-compatible semantics.

## Quickstart
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium   # optional for rendering/screenshots
uvicorn server.mcp_server:app --reload --port 8765
```

### Test a fetch
```bash
curl -s -X POST localhost:8765/mcp/fetch -H "content-type: application/json" -d '{"url":"https://example.com"}' | jq .
```

Artifacts are written under `out/json/` and `out/md/` with content-addressed filenames (sha256).

## What This Is

A specialized web fetching tool with two components:
- **Fetcher Service (Agent A)**: Downloads web pages, handles JavaScript rendering, converts to clean Markdown
- **Extractor Service (Agent B)**: Pattern-based extraction of entities (emails, URLs, organizations, dates, etc.)

**NOT an AI agent** - This is a deterministic tool meant to be used BY AI agents for reliable web access.

## What This Isn't

- ❌ **Not an autonomous research agent** - It only fetches URLs you explicitly provide
- ❌ **Not AI-powered** - All extraction is regex/pattern-based, no LLM involved  
- ❌ **Not a web crawler** - No link following or autonomous navigation
- ❌ **Not intelligent** - No reasoning, understanding, or decision making

## Architecture

### Fetcher Service (Agent A)
    •    Fast, deterministic web page fetching
    •    Dual mode: httpx (static HTML) or Playwright (JavaScript rendering)
    •    HTML to Markdown conversion
    •    Screenshot capture (optional)
    •    Content-addressed storage (SHA256)
    •    Outputs: HTML, Markdown, screenshots, metadata

### Extractor Service (Agent B)  
    •    Pattern-based entity extraction using regex
    •    Extracts: emails, URLs, phone numbers, dates, money amounts
    •    Key sentence identification (heuristic-based)
    •    Structured data extraction (headers, lists, links)
    •    NO AI/LLM - purely pattern matching

```mermaid
flowchart LR
    subgraph Tool Services
    A[Fetcher Service] -->|HTML/Markdown| B[Extractor Service]
    end
    subgraph Outputs
    B -->|patterns.json + entities.json| Store[File System]
    end
    subgraph External
    AI[AI Agent] -->|URL request| A
    Store -->|Structured data| AI
    end
```

## Dual-Service Architecture

Why separate services?
    •    Keeps I/O bound tasks (fetching) separate from CPU bound tasks (pattern matching)
    •    Allows independent scaling — run 5 fetchers / 2 extractors for high-volume processing
    •    Clean separation of concerns — fetch fails = extraction never runs

⸻
## Minimal Config     

[browser.fetcher]
agent_name = "browser_fetcher"
exec = "python agents/browser_fetcher.py"
queue_in = "browser.tasks"
queue_out = "browser.results"

[browser.analyst]
agent_name = "browser_analyst"
exec = "python agents/browser_analyst.py"
queue_in = "browser.results"
queue_out = "analysis.results"


## Implementation Notes
    •    Fetcher runs a Playwright/HTTPX loop, takes JSON tasks from browser.tasks, writes artifacts + publishes to Redis
    •    Extractor subscribes to browser.results, runs pattern matching, writes extracted data as JSON
    •    Both services log to shared /logs/ for debugging
    •    No AI/LLM integration - this is a deterministic tool layer

⸻

## Usage with AI Agents

This tool is designed to be called by AI agents that need web content:

```python
# AI agent pseudocode
async def research_topic(topic):
    # AI decides what URLs to fetch
    search_results = await web_search(topic)
    
    # Use this tool to fetch content
    for url in search_results[:5]:
        response = await fetch_tool(url)
        
        # AI analyzes the structured output
        if "relevant_entity" in response.entities:
            # AI decides next steps...
```

## Key Features
    •    Content-addressed storage prevents duplicate fetching
    •    Parallel processing with Redis queues
    •    Clean Markdown output for LLM consumption
    •    Structured entity extraction for knowledge graphs
    •    Docker-based deployment for easy scaling

