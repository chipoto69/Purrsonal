# purr-mcp-browser — MCP Web‑Browsing Research Agent (Starter)

Local-first browsing/extraction agent exposed over a simple HTTP bridge (MCP-compatible tool semantics).  
Use now with HTTP; switch to true MCP transport later without changing internals.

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

1. Browser Team Implementation

Core Principles
    •    One agent does not do everything — separate fetch/extract from reason/summarize.
    •    Agents work asynchronously but share structured state via NATS or a shared out/ folder.
    •    All outputs are content-addressed (sha256) so downstream consumers don’t have to re-fetch the same resource.

⸻

Roles

Browser Fetcher (Agent A)
    •    Fast, dumb, deterministic: fetch(url), extract(html), crawl(seed)
    •    Deals with:
    •    HTTP / Playwright
    •    robots.txt / rate limits
    •    HTML cleanup
    •    Emits: page.json, page.md, metadata (timings, headers, sha256)
    •    Publishes to nats://browser.result

Browser Analyst (Agent B)
    •    Pulls results from Browser Fetcher (either NATS sub or file watch).
    •    Runs:
    •    Summarization (local LLM or MCP summarize)
    •    Entity extraction for knowledge graphs
    •    Task-specific reasoning (e.g., “find contact emails”, “extract pricing table”)
    •    Writes enriched artifacts back into out/md and out/json.

```mermaid
flowchart LR
    subgraph Browser Team
    A[Fetcher Agent] -->|page.json| B[Analyst Agent]
    end
    subgraph Outputs
    B -->|summary.md + entities.json| Store[Artifact Store]
    end
    subgraph Orchestration
    Orchestrator -->|task| A
    end
```

2. Dual-Agent Config (Minimal + Flexible)

Why dual-agent?
    •    Keeps I/O bound tasks (fetching) separate from CPU/LLM bound tasks (analysis).
    •    Allows independent scaling — 5 fetchers / 2 analysts if you’re doing high-volume scraping.
    •    Makes failure handling easier — if fetch fails, analysis never runs.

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


# Implementation Notes
    •    Fetcher runs a Playwright/HTTPX loop, takes JSON tasks from browser.tasks, and writes artifacts + NATS publish.
    •    Analyst subscribes to browser.results, runs local LLM tasks (or sends to MCP summarize tool), writes enriched artifacts.
    •    Both log to a shared /logs/browser/ for debugging.
    •    Both read/write config from /configs/default.toml so changes are global.

⸻

3. My Take on Your Setup
    •    You don’t need more than two agents for the browser team unless you add specialized roles (e.g., table extractor, image OCR).
    •    If speed matters:
    •    Use asyncio for fetcher to run multiple fetches concurrently.
    •    Let analysts be single-threaded per LLM call (unless you have GPU inference).
    •    Put all artifacts into out/ with sha256 filenames and an index.json so other teams can instantly find “last version” without refetching.

⸻

If you want, I can ship you a ready dual-agent repo where:
    •    Agent A = Async Playwright fetcher
    •    Agent B = Summarizer + entity extractor
    •    Both wired via NATS & filesystem
    •    Includes Makefile + docker-compose.yml to bring them up in one command

