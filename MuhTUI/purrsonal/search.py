"""Search functionality for Purrsonal"""

import subprocess
import asyncio
from pathlib import Path
from typing import List, Tuple, Optional
import re

class SearchEngine:
    """Handle search operations using ripgrep and fd"""
    
    def __init__(self, notes_dir: Path, ignore_patterns: List[str] = None):
        self.notes_dir = notes_dir
        self.ignore_patterns = ignore_patterns or [".git", ".DS_Store", "__pycache__"]
    
    async def search_files(self, pattern: str = "") -> List[Path]:
        """Search for markdown files using fd"""
        cmd = ["fd", "-e", "md", "-e", "txt"]
        
        if pattern:
            cmd.append(pattern)
        
        cmd.extend([".", str(self.notes_dir)])
        
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, _ = await proc.communicate()
            
            if proc.returncode == 0:
                files = stdout.decode().strip().split('\n')
                return [Path(f) for f in files if f]
            return []
        except Exception as e:
            print(f"Error searching files: {e}")
            return []
    
    async def search_content(self, query: str, max_results: int = 100) -> List[Tuple[Path, str, int]]:
        """Search content in files using ripgrep"""
        if not query:
            return []
        
        cmd = [
            "rg",
            "--json",
            "--max-count", str(max_results),
            "--type", "markdown",
            "--type", "txt",
            query,
            str(self.notes_dir)
        ]
        
        results = []
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            async for line in proc.stdout:
                try:
                    import json
                    data = json.loads(line.decode())
                    if data.get("type") == "match":
                        match_data = data["data"]
                        file_path = Path(match_data["path"]["text"])
                        line_text = match_data["lines"]["text"].strip()
                        line_num = match_data["line_number"]
                        results.append((file_path, line_text, line_num))
                except:
                    continue
            
            await proc.wait()
            return results[:max_results]
        except Exception as e:
            print(f"Error searching content: {e}")
            return []
    
    async def fuzzy_search(self, files: List[Path], query: str) -> List[Path]:
        """Fuzzy search through file paths"""
        if not query:
            return files
        
        # Simple fuzzy matching
        query_lower = query.lower()
        scored_files = []
        
        for file in files:
            file_str = str(file).lower()
            score = 0
            
            # Exact match gets highest score
            if query_lower in file_str:
                score += 100
            
            # Check if all characters are present in order
            query_idx = 0
            for char in file_str:
                if query_idx < len(query_lower) and char == query_lower[query_idx]:
                    score += 10
                    query_idx += 1
            
            if query_idx == len(query_lower):  # All characters matched
                scored_files.append((score, file))
        
        # Sort by score and return files
        scored_files.sort(key=lambda x: x[0], reverse=True)
        return [f for _, f in scored_files]
    
    def get_file_preview(self, file_path: Path, lines: int = 20) -> str:
        """Get preview of a file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                preview_lines = content.split('\n')[:lines]
                return '\n'.join(preview_lines)
        except Exception as e:
            return f"Error reading file: {e}"