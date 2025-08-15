import time, hashlib, re
from datetime import datetime
from typing import Dict, List
import httpx
from bs4 import BeautifulSoup
from markdownify import markdownify as md
from ..schemas import Page

DEFAULT_HEADERS = {
    "user-agent": "purr-mcp-browser/0.1 (+local)"
}

async def fetch_url(url: str, timeout_ms: int = 15000) -> Page:
    t0 = time.perf_counter()
    async with httpx.AsyncClient(follow_redirects=True, headers=DEFAULT_HEADERS, timeout=timeout_ms/1000) as client:
        r = await client.get(url)
        html = r.text or ""
    t1 = time.perf_counter()
    soup = BeautifulSoup(html, "lxml")
    # Remove scripts/styles
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    page_md = md(str(soup), heading_style="ATX")
    sha = hashlib.sha256(html.encode("utf-8")).hexdigest()
    links: List[str] = [a.get("href") for a in soup.find_all("a", href=True)]
    headers = {k.lower(): v for k, v in r.headers.items()}
    return Page(
        url=str(r.request.url),
        final_url=str(r.url),
        status=r.status_code,
        headers=headers,
        fetched_at=datetime.utcnow(),
        html=html,
        text=text,
        md=page_md,
        links=links,
        sha256=sha,
        timings={"total_ms": (t1 - t0) * 1000.0}
    )
