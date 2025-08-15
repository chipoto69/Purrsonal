"""MCP-to-Redis Orchestrator

Bridges the MCP HTTP interface with the Redis-based agent system.
Translates MCP requests into Redis tasks and collects results.
"""
import os
import sys
import asyncio
import uuid
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime
import logging

from fastapi import HTTPException

# Add parent dirs to path  
sys.path.append(str(Path(__file__).resolve().parents[1]))

from shared.schemas.messages import FetchTask, FetchResult, AnalysisResult
from shared.utils.redis_client import RedisQueue
from server.schemas import FetchRequest, Page

logger = logging.getLogger(__name__)


class Orchestrator:
    """Orchestrates tasks between MCP interface and Redis agents."""
    
    def __init__(self):
        self.redis = RedisQueue()
        self.pending_tasks: Dict[str, Dict[str, Any]] = {}
        self.result_timeout = 60  # seconds
        
    async def connect(self):
        """Connect to Redis."""
        await self.redis.connect()
        
    async def disconnect(self):
        """Disconnect from Redis."""
        await self.redis.disconnect()
        
    async def submit_fetch_task(self, request: FetchRequest) -> Page:
        """Submit a fetch task and wait for results."""
        # Generate task ID
        task_id = str(uuid.uuid4())
        
        # Create fetch task
        fetch_task = FetchTask(
            task_id=task_id,
            url=request.url,
            timeout_ms=request.timeout_ms,
            render_js=request.render_js,
            screenshot=request.screenshot
        )
        
        # Submit to Agent A
        await self.redis.push("browser:tasks", fetch_task)
        logger.info(f"Submitted fetch task {task_id} for {request.url}")
        
        # Wait for fetch result
        fetch_result = await self._wait_for_fetch_result(task_id)
        if not fetch_result:
            raise HTTPException(status_code=504, detail="Fetch timeout")
            
        if not fetch_result.success:
            raise HTTPException(status_code=500, detail=f"Fetch failed: {fetch_result.error}")
            
        # If analysis is requested, wait for that too
        analysis_result = None
        if request.analyze:
            analysis_result = await self._wait_for_analysis_result(task_id)
            
        # Convert to MCP Page response
        return self._create_page_response(fetch_result, analysis_result)
        
    async def _wait_for_fetch_result(self, task_id: str) -> Optional[FetchResult]:
        """Wait for fetch result from Agent A."""
        end_time = datetime.utcnow().timestamp() + self.result_timeout
        
        while datetime.utcnow().timestamp() < end_time:
            # Check for result in queue
            result_data = await self.redis.pop(f"fetch:result:{task_id}", timeout=1)
            if result_data:
                return FetchResult(**result_data)
                
            # Also check main results queue
            result_data = await self.redis.pop("browser:results", timeout=0)
            if result_data:
                result = FetchResult(**result_data)
                if result.task_id == task_id:
                    return result
                else:
                    # Not our task, put it back
                    await self.redis.push("browser:results", result)
                    
            await asyncio.sleep(0.1)
            
        return None
        
    async def _wait_for_analysis_result(self, task_id: str) -> Optional[AnalysisResult]:
        """Wait for analysis result from Agent B."""
        end_time = datetime.utcnow().timestamp() + self.result_timeout
        
        while datetime.utcnow().timestamp() < end_time:
            # Check for result
            result_data = await self.redis.pop(f"analysis:result:{task_id}", timeout=1)
            if result_data:
                return AnalysisResult(**result_data)
                
            await asyncio.sleep(0.1)
            
        return None
        
    def _create_page_response(self, fetch_result: FetchResult, 
                            analysis_result: Optional[AnalysisResult]) -> Page:
        """Convert agent results to MCP Page response."""
        # Load content from files
        markdown_content = ""
        if fetch_result.markdown_path:
            md_path = Path(fetch_result.markdown_path)
            if md_path.exists():
                markdown_content = md_path.read_text(encoding='utf-8')
                
        # Build metadata
        metadata = {
            "fetch_time_ms": fetch_result.fetch_time_ms,
            "content_sha256": fetch_result.content_sha256,
            "artifacts": {
                "html": fetch_result.html_path,
                "markdown": fetch_result.markdown_path,
                "screenshot": fetch_result.screenshot_path
            }
        }
        
        # Add analysis data if available
        if analysis_result:
            metadata["analysis"] = {
                "summary": analysis_result.summary,
                "entities": analysis_result.entities,
                "key_points": analysis_result.key_points,
                "analysis_time_ms": analysis_result.analysis_time_ms,
                "artifacts": analysis_result.analysis_paths
            }
            
        return Page(
            url=fetch_result.url,
            title=fetch_result.url,  # Could extract from HTML
            content=markdown_content,
            metadata=metadata
        )


# Global orchestrator instance
orchestrator = Orchestrator()


async def get_orchestrator() -> Orchestrator:
    """Get orchestrator instance."""
    if not orchestrator.redis._client:
        await orchestrator.connect()
    return orchestrator