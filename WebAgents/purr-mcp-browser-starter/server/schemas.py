from pydantic import BaseModel, AnyUrl, Field
from typing import Optional, Dict, List
from datetime import datetime

class FetchRequest(BaseModel):
    url: AnyUrl
    render: bool = True
    wait_until: str = "domcontentloaded"
    timeout_ms: int = 15000

class ExtractRequest(BaseModel):
    url: Optional[AnyUrl] = None
    html: Optional[str] = None

class CrawlRequest(BaseModel):
    seed: AnyUrl
    depth: int = 1
    allowlist: List[str] = []
    max_pages: int = 25
    render: bool = True

class Page(BaseModel):
    url: AnyUrl
    final_url: Optional[AnyUrl] = None
    status: int
    headers: Dict[str, str] = {}
    fetched_at: datetime
    html: Optional[str] = None
    text: Optional[str] = None
    md: Optional[str] = None
    links: List[str] = []
    sha256: str
    timings: Dict[str, float] = {}
    error: Optional[str] = None
