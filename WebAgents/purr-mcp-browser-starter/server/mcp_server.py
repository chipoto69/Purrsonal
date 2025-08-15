import os
from pathlib import Path
from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import JSONResponse
from .schemas_v2 import FetchRequest, ExtractRequest, CrawlRequest, Page
from .tools.fetch import fetch_url
from .tools.extract import extract_from_html
from .adapters.fs_sink import write_artifacts
from .orchestrator import get_orchestrator, Orchestrator

OUT_DIR = Path(os.environ.get("OUT_DIR", Path(__file__).resolve().parents[1] / "out"))

app = FastAPI(title="purr-mcp-browser", version="0.2.0")

@app.get("/healthz")
async def healthz():
    return {"ok": True}

@app.post("/mcp/fetch", response_model=Page)
async def mcp_fetch(req: FetchRequest, orchestrator: Orchestrator = Depends(get_orchestrator)):
    """Fetch a URL using the dual-agent system."""
    # Use orchestrator if Redis agents are enabled
    if os.environ.get("USE_REDIS_AGENTS", "1") == "1":
        try:
            return await orchestrator.submit_fetch_task(req)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    # Fallback to direct fetch
    try:
        page = await fetch_url(str(req.url), timeout_ms=req.timeout_ms)
        if os.environ.get("WRITE_FS","1") == "1":
            write_artifacts(page, OUT_DIR)
        return JSONResponse(page.model_dump(), status_code=200)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/mcp/extract", response_model=Page)
async def mcp_extract(req: ExtractRequest):
    if not (req.html or req.url):
        raise HTTPException(status_code=400, detail="Provide `html` or `url`.")
    if req.html:
        page = extract_from_html(req.html, url=str(req.url) if req.url else None)
        write_artifacts(page, OUT_DIR)
        return page
    # If only URL provided, fetch then extract (same as fetch for now)
    page = await fetch_url(str(req.url))
    write_artifacts(page, OUT_DIR)
    return page

# TODO: /mcp/crawl — BFS crawl (seed, depth, allowlist). For now return 501.
@app.post("/mcp/crawl")
async def mcp_crawl(req: CrawlRequest):
    return JSONResponse({"ok": False, "error": "Not implemented yet. Use /mcp/fetch for single pages."}, status_code=501)
