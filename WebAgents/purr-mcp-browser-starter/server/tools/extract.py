from typing import Optional, List
from bs4 import BeautifulSoup
from markdownify import markdownify as md
from ..schemas import Page
from datetime import datetime
import hashlib, re

def extract_from_html(html: str, url: Optional[str] = None) -> Page:
    soup = BeautifulSoup(html or "", "lxml")
    for tag in soup(["script","style","noscript"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    page_md = md(str(soup), heading_style="ATX")
    links: List[str] = [a.get("href") for a in soup.find_all("a", href=True)]
    sha = hashlib.sha256((html or "").encode("utf-8")).hexdigest()
    return Page(
        url=url or "about:blank",
        final_url=url,
        status=200,
        headers={},
        fetched_at=datetime.utcnow(),
        html=html,
        text=text,
        md=page_md,
        links=links,
        sha256=sha,
        timings={}
    )
