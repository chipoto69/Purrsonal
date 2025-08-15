"""Agent B: Summarizer + Entity Extractor

Responsibilities:
- Listen for fetch results from Agent A via Redis
- Load markdown content and analyze it
- Extract entities (people, organizations, locations, etc.)
- Generate summaries and key points
- Save enriched artifacts
- Publish analysis results
"""
import os
import sys
import json
import asyncio
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
import re

# Add parent dirs to path
sys.path.append(str(Path(__file__).resolve().parents[2]))

from shared.schemas.messages import FetchResult, AnalysisTask, AnalysisResult
from shared.utils.redis_client import RedisQueue

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/agent_b_analyst.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Configuration
OUT_DIR = Path(os.getenv("OUT_DIR", "out"))
ANALYSIS_DIR = OUT_DIR / "analysis"
ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)


class TextAnalyzer:
    """Simple text analysis without requiring LLM."""
    
    def __init__(self):
        # Entity patterns (simple regex-based)
        self.entity_patterns = {
            "emails": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            "urls": r'https?://(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b(?:[-a-zA-Z0-9()@:%_\+.~#?&\/=]*)',
            "phone_numbers": r'[\+]?[(]?[0-9]{3}[)]?[-\s\.]?[(]?[0-9]{3}[)]?[-\s\.]?[0-9]{4,6}',
            "potential_names": r'\b[A-Z][a-z]+ [A-Z][a-z]+\b',
            "organizations": r'\b(?:[A-Z][a-z]+ )?(?:Inc|LLC|Ltd|Corp|Company|Corporation|Group|Foundation|Institute|University|College)\b',
            "money": r'\$[\d,]+\.?\d*|\b\d+\s*(?:USD|EUR|GBP|dollars?|euros?|pounds?)\b',
            "dates": r'\b(?:\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\d{4}[-/]\d{1,2}[-/]\d{1,2}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{4})\b'
        }
        
    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """Extract entities from text using patterns."""
        entities = {}
        
        for entity_type, pattern in self.entity_patterns.items():
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                # Deduplicate and clean
                entities[entity_type] = list(set(match.strip() for match in matches))
                
        return entities
        
    def extract_key_sentences(self, text: str, num_sentences: int = 5) -> List[str]:
        """Extract key sentences based on simple heuristics."""
        # Split into sentences
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
        
        if not sentences:
            return []
            
        # Score sentences
        scored_sentences = []
        for sentence in sentences:
            score = 0
            # Boost sentences with numbers
            if re.search(r'\d+', sentence):
                score += 2
            # Boost sentences with capital words (proper nouns)
            capital_words = re.findall(r'\b[A-Z][a-z]+\b', sentence)
            score += len(capital_words)
            # Boost longer sentences (but not too long)
            if 50 < len(sentence) < 200:
                score += 1
            # Boost sentences with key phrases
            key_phrases = ['announce', 'launch', 'introduce', 'release', 'available', 
                          'new', 'first', 'improve', 'feature', 'update']
            for phrase in key_phrases:
                if phrase in sentence.lower():
                    score += 1
                    
            scored_sentences.append((score, sentence))
            
        # Sort by score and return top N
        scored_sentences.sort(key=lambda x: x[0], reverse=True)
        return [sent for _, sent in scored_sentences[:num_sentences]]
        
    def generate_summary(self, text: str, max_length: int = 500) -> str:
        """Generate a simple extractive summary."""
        key_sentences = self.extract_key_sentences(text, num_sentences=3)
        summary = ' '.join(key_sentences)
        
        # Truncate if needed
        if len(summary) > max_length:
            summary = summary[:max_length].rsplit(' ', 1)[0] + '...'
            
        return summary
        
    def extract_structured_data(self, text: str) -> Dict[str, Any]:
        """Extract structured data like lists, headers, etc."""
        data = {}
        
        # Extract headers (markdown style)
        headers = re.findall(r'^#{1,6}\s+(.+)$', text, re.MULTILINE)
        if headers:
            data['headers'] = headers
            
        # Extract lists
        list_items = re.findall(r'^\s*[-*+]\s+(.+)$', text, re.MULTILINE)
        if list_items:
            data['list_items'] = list_items
            
        # Extract links with text
        links = re.findall(r'\[([^\]]+)\]\(([^\)]+)\)', text)
        if links:
            data['links'] = [{'text': text, 'url': url} for text, url in links]
            
        # Word and character counts
        data['stats'] = {
            'characters': len(text),
            'words': len(text.split()),
            'lines': len(text.splitlines())
        }
        
        return data


class Analyst:
    """Main analyst that processes fetch results."""
    
    def __init__(self):
        self.analyzer = TextAnalyzer()
        
    async def analyze(self, fetch_result: FetchResult) -> AnalysisResult:
        """Analyze a fetched page."""
        start_time = datetime.utcnow()
        
        try:
            # Load markdown content
            if not fetch_result.markdown_path:
                raise ValueError("No markdown path in fetch result")
                
            md_path = Path(fetch_result.markdown_path)
            if not md_path.exists():
                raise FileNotFoundError(f"Markdown file not found: {md_path}")
                
            content = md_path.read_text(encoding='utf-8')
            
            # Perform analysis
            entities = self.analyzer.extract_entities(content)
            summary = self.analyzer.generate_summary(content)
            key_points = self.analyzer.extract_key_sentences(content, num_sentences=5)
            structured_data = self.analyzer.extract_structured_data(content)
            
            # Save analysis artifacts
            analysis_paths = await self.save_analysis(
                fetch_result.content_sha256,
                {
                    'summary': summary,
                    'entities': entities,
                    'key_points': key_points,
                    'structured_data': structured_data
                }
            )
            
            # Calculate analysis time
            analysis_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            return AnalysisResult(
                task_id=fetch_result.task_id,
                original_url=fetch_result.url,
                summary=summary,
                entities=entities,
                key_points=key_points,
                extracted_data=structured_data,
                analysis_paths=analysis_paths,
                analysis_time_ms=analysis_time_ms
            )
            
        except Exception as e:
            logger.error(f"Analysis error for task {fetch_result.task_id}: {str(e)}")
            analysis_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            return AnalysisResult(
                task_id=fetch_result.task_id,
                original_url=fetch_result.url,
                error=str(e),
                analysis_time_ms=analysis_time_ms
            )
            
    async def save_analysis(self, content_hash: str, analysis_data: dict) -> Dict[str, str]:
        """Save analysis results to files."""
        paths = {}
        
        # Save summary
        if analysis_data.get('summary'):
            summary_path = ANALYSIS_DIR / f"{content_hash}_summary.md"
            summary_path.write_text(analysis_data['summary'], encoding='utf-8')
            paths['summary'] = str(summary_path)
            
        # Save entities
        if analysis_data.get('entities'):
            entities_path = ANALYSIS_DIR / f"{content_hash}_entities.json"
            entities_path.write_text(
                json.dumps(analysis_data['entities'], indent=2), 
                encoding='utf-8'
            )
            paths['entities'] = str(entities_path)
            
        # Save full analysis
        full_analysis_path = ANALYSIS_DIR / f"{content_hash}_analysis.json"
        full_analysis_path.write_text(
            json.dumps(analysis_data, indent=2), 
            encoding='utf-8'
        )
        paths['full_analysis'] = str(full_analysis_path)
        
        return paths


async def main():
    """Main agent loop."""
    logger.info("Agent B (Analyst) starting...")
    
    # Initialize components
    redis_queue = RedisQueue()
    analyst = Analyst()
    
    try:
        await redis_queue.connect()
        
        while True:
            # Wait for results from Agent A
            result_data = await redis_queue.pop("browser:results", timeout=5)
            
            if result_data:
                fetch_result = FetchResult(**result_data)
                
                # Skip failed fetches
                if not fetch_result.success:
                    logger.warning(f"Skipping failed fetch: {fetch_result.task_id}")
                    continue
                    
                logger.info(f"Analyzing task {fetch_result.task_id} for {fetch_result.url}")
                
                # Analyze the content
                analysis_result = await analyst.analyze(fetch_result)
                
                # Send analysis result
                await redis_queue.push("analysis:results", analysis_result)
                
                # Also publish for monitoring
                await redis_queue.publish("analysis:events", analysis_result)
                
                logger.info(f"Analysis {fetch_result.task_id} complete: has_error={bool(analysis_result.error)}")
                
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        await redis_queue.disconnect()


if __name__ == "__main__":
    asyncio.run(main())