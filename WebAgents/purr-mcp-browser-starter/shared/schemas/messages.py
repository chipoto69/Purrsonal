"""Shared message schemas for agent communication via Redis."""
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, HttpUrl
from datetime import datetime
import hashlib


class FetchTask(BaseModel):
    """Task message for Agent A (Fetcher)."""
    task_id: str
    url: HttpUrl
    timeout_ms: int = 30000
    render_js: bool = False
    screenshot: bool = False
    priority: int = 5
    created_at: datetime = datetime.utcnow()
    
    
class FetchResult(BaseModel):
    """Result message from Agent A to Agent B."""
    task_id: str
    url: str
    success: bool
    status_code: Optional[int] = None
    content_sha256: str
    html_path: Optional[str] = None
    markdown_path: Optional[str] = None
    screenshot_path: Optional[str] = None
    metadata: Dict[str, Any] = {}
    error: Optional[str] = None
    fetch_time_ms: int
    created_at: datetime = datetime.utcnow()
    
    
class AnalysisTask(BaseModel):
    """Analysis request for Agent B."""
    task_id: str
    fetch_result: FetchResult
    analysis_type: List[str] = ["summarize", "entities"]  # summarize, entities, links, etc.
    prompt: Optional[str] = None
    
    
class AnalysisResult(BaseModel):
    """Result from Agent B (Analyst)."""
    task_id: str
    original_url: str
    summary: Optional[str] = None
    entities: Optional[Dict[str, List[str]]] = None  # {"people": [...], "organizations": [...]}
    key_points: Optional[List[str]] = None
    extracted_data: Optional[Dict[str, Any]] = None
    analysis_paths: Dict[str, str] = {}  # {"summary": "path/to/summary.md", ...}
    error: Optional[str] = None
    analysis_time_ms: int
    created_at: datetime = datetime.utcnow()


def generate_content_hash(content: str) -> str:
    """Generate SHA256 hash for content-addressed storage."""
    return hashlib.sha256(content.encode('utf-8')).hexdigest()