"""MCP Server schemas for dual-agent browser system."""
from pydantic import BaseModel, HttpUrl
from typing import Optional, Dict, List, Any
from datetime import datetime


class FetchRequest(BaseModel):
    """MCP fetch request."""
    url: HttpUrl
    timeout_ms: int = 30000
    render_js: bool = False
    screenshot: bool = False
    analyze: bool = True
    

class ExtractRequest(BaseModel):
    """MCP extract request."""
    url: Optional[HttpUrl] = None
    html: Optional[str] = None
    

class CrawlRequest(BaseModel):
    """MCP crawl request."""
    seed: HttpUrl
    depth: int = 1
    allowlist: List[str] = []
    max_pages: int = 25
    render_js: bool = False
    

class Page(BaseModel):
    """MCP page response."""
    url: str
    title: Optional[str] = None
    content: str  # Markdown content
    metadata: Dict[str, Any] = {}
    error: Optional[str] = None