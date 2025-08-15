"""Agent A: Async Playwright Fetcher

Responsibilities:
- Listen for fetch tasks from Redis queue
- Fetch pages using Playwright (with JS rendering) or httpx (static)
- Extract clean HTML and convert to Markdown
- Save artifacts with content-addressed filenames
- Publish results to Redis for Agent B
"""
import os
import sys
import asyncio
import hashlib
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional

import httpx
from playwright.async_api import async_playwright, Browser, Page
from markdownify import markdownify
from bs4 import BeautifulSoup

# Add parent dirs to path
sys.path.append(str(Path(__file__).resolve().parents[2]))

from shared.schemas.messages import FetchTask, FetchResult
from shared.utils.redis_client import RedisQueue

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/agent_a_fetcher.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Configuration
OUT_DIR = Path(os.getenv("OUT_DIR", "out"))
HTML_DIR = OUT_DIR / "html"
MD_DIR = OUT_DIR / "md"
SCREENSHOTS_DIR = OUT_DIR / "screenshots"

# Create directories
for dir in [HTML_DIR, MD_DIR, SCREENSHOTS_DIR]:
    dir.mkdir(parents=True, exist_ok=True)


class AsyncFetcher:
    """Async web page fetcher with Playwright and httpx."""
    
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.playwright = None
        self.httpx_client = httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
        )
        
    async def start_browser(self):
        """Start Playwright browser."""
        if not self.playwright:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(headless=True)
            logger.info("Playwright browser started")
            
    async def stop_browser(self):
        """Stop Playwright browser."""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
            
    async def fetch_with_playwright(self, url: str, timeout_ms: int, screenshot: bool) -> dict:
        """Fetch page with Playwright (for JS rendering)."""
        if not self.browser:
            await self.start_browser()
            
        page = await self.browser.new_page()
        result = {"html": "", "screenshot_path": None, "status_code": None}
        
        try:
            response = await page.goto(url, timeout=timeout_ms, wait_until="networkidle")
            result["status_code"] = response.status if response else None
            result["html"] = await page.content()
            
            if screenshot:
                # Generate screenshot with content hash
                screenshot_hash = hashlib.sha256(f"{url}{datetime.utcnow().isoformat()}".encode()).hexdigest()[:12]
                screenshot_path = SCREENSHOTS_DIR / f"{screenshot_hash}.png"
                await page.screenshot(path=str(screenshot_path), full_page=True)
                result["screenshot_path"] = str(screenshot_path)
                
        finally:
            await page.close()
            
        return result
        
    async def fetch_with_httpx(self, url: str, timeout_ms: int) -> dict:
        """Fetch page with httpx (faster, no JS)."""
        timeout = timeout_ms / 1000.0
        response = await self.httpx_client.get(url, timeout=timeout)
        response.raise_for_status()
        
        return {
            "html": response.text,
            "status_code": response.status_code,
            "screenshot_path": None
        }
        
    def clean_html(self, html: str) -> str:
        """Clean HTML - remove scripts, styles, etc."""
        soup = BeautifulSoup(html, 'lxml')
        
        # Remove unwanted tags
        for tag in soup(['script', 'style', 'meta', 'link', 'noscript']):
            tag.decompose()
            
        # Get text-bearing HTML
        return str(soup)
        
    def html_to_markdown(self, html: str) -> str:
        """Convert HTML to clean Markdown."""
        # Clean first
        clean = self.clean_html(html)
        
        # Convert to markdown
        md = markdownify(clean, strip=['img', 'input', 'button'])
        
        # Clean up excessive newlines
        lines = [line.strip() for line in md.split('\n')]
        lines = [line for line in lines if line]
        
        return '\n\n'.join(lines)
        
    async def save_artifacts(self, url: str, html: str, markdown: str) -> tuple[str, str]:
        """Save HTML and Markdown with content-addressed filenames."""
        # Generate content hash
        content_hash = hashlib.sha256(html.encode('utf-8')).hexdigest()
        
        # Save HTML
        html_path = HTML_DIR / f"{content_hash}.html"
        html_path.write_text(html, encoding='utf-8')
        
        # Save Markdown
        md_path = MD_DIR / f"{content_hash}.md"
        md_path.write_text(f"# {url}\n\n{markdown}", encoding='utf-8')
        
        return str(html_path), str(md_path)
        
    async def fetch(self, task: FetchTask) -> FetchResult:
        """Main fetch method."""
        start_time = datetime.utcnow()
        
        try:
            # Choose fetch method
            if task.render_js:
                result = await self.fetch_with_playwright(
                    str(task.url), task.timeout_ms, task.screenshot
                )
            else:
                result = await self.fetch_with_httpx(str(task.url), task.timeout_ms)
                
            # Convert to markdown
            markdown = self.html_to_markdown(result["html"])
            
            # Save artifacts
            html_path, md_path = await self.save_artifacts(
                str(task.url), result["html"], markdown
            )
            
            # Calculate fetch time
            fetch_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            return FetchResult(
                task_id=task.task_id,
                url=str(task.url),
                success=True,
                status_code=result["status_code"],
                content_sha256=hashlib.sha256(result["html"].encode()).hexdigest(),
                html_path=html_path,
                markdown_path=md_path,
                screenshot_path=result.get("screenshot_path"),
                metadata={
                    "render_js": task.render_js,
                    "content_length": len(result["html"]),
                    "markdown_length": len(markdown)
                },
                fetch_time_ms=fetch_time_ms
            )
            
        except Exception as e:
            logger.error(f"Fetch error for {task.url}: {str(e)}")
            fetch_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            return FetchResult(
                task_id=task.task_id,
                url=str(task.url),
                success=False,
                content_sha256="",
                error=str(e),
                fetch_time_ms=fetch_time_ms
            )


async def main():
    """Main agent loop."""
    logger.info("Agent A (Fetcher) starting...")
    
    # Initialize components
    redis_queue = RedisQueue()
    fetcher = AsyncFetcher()
    
    try:
        await redis_queue.connect()
        
        while True:
            # Wait for fetch tasks
            task_data = await redis_queue.pop("browser:tasks", timeout=5)
            
            if task_data:
                task = FetchTask(**task_data)
                logger.info(f"Processing task {task.task_id} for {task.url}")
                
                # Fetch the page
                result = await fetcher.fetch(task)
                
                # Send result to Agent B
                await redis_queue.push("browser:results", result)
                
                # Also publish for monitoring
                await redis_queue.publish("browser:events", result)
                
                logger.info(f"Task {task.task_id} complete: success={result.success}")
                
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        await fetcher.stop_browser()
        await fetcher.httpx_client.aclose()
        await redis_queue.disconnect()


if __name__ == "__main__":
    asyncio.run(main())