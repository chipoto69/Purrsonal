"""Markdown preview functionality for Purrsonal"""

import subprocess
from pathlib import Path
from typing import Optional
import markdown
from rich.markdown import Markdown as RichMarkdown
from rich.console import Console
from rich.syntax import Syntax
from pygments.lexers import get_lexer_by_name
import re

class MarkdownPreview:
    """Handle markdown preview and rendering"""
    
    def __init__(self):
        self.console = Console()
        self.md_extensions = [
            'markdown.extensions.fenced_code',
            'markdown.extensions.tables',
            'markdown.extensions.toc',
            'markdown.extensions.footnotes',
            'markdown.extensions.attr_list',
            'markdown.extensions.def_list',
            'markdown.extensions.abbr',
        ]
    
    def render_with_glow(self, file_path: Path) -> str:
        """Render markdown using glow CLI tool"""
        try:
            result = subprocess.run(
                ["glow", "--style", "dark", str(file_path)],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return result.stdout
            return f"Error rendering with glow: {result.stderr}"
        except subprocess.TimeoutExpired:
            return "Rendering timeout"
        except Exception as e:
            return f"Error: {e}"
    
    def render_with_rich(self, content: str) -> str:
        """Render markdown using Rich library"""
        try:
            # Convert to Rich Markdown
            md = RichMarkdown(content)
            
            # Capture the output
            from io import StringIO
            string_io = StringIO()
            console = Console(file=string_io, force_terminal=True)
            console.print(md)
            
            return string_io.getvalue()
        except Exception as e:
            return f"Error rendering: {e}"
    
    def extract_metadata(self, content: str) -> dict:
        """Extract YAML front matter from markdown"""
        metadata = {}
        
        # Check for YAML front matter
        if content.startswith('---'):
            try:
                import yaml
                end_marker = content.find('\n---\n', 4)
                if end_marker != -1:
                    yaml_content = content[4:end_marker]
                    metadata = yaml.safe_load(yaml_content) or {}
            except:
                pass
        
        return metadata
    
    def get_preview_text(self, file_path: Path, lines: int = 20) -> str:
        """Get plain text preview of markdown file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # Remove YAML front matter if present
            if content.startswith('---'):
                end_marker = content.find('\n---\n', 4)
                if end_marker != -1:
                    content = content[end_marker + 5:]
            
            # Get first N lines
            preview_lines = content.split('\n')[:lines]
            return '\n'.join(preview_lines)
        except Exception as e:
            return f"Error reading file: {e}"
    
    def highlight_code_blocks(self, content: str) -> str:
        """Highlight code blocks in markdown"""
        # Find all code blocks
        code_block_pattern = re.compile(r'```(\w+)?\n(.*?)\n```', re.DOTALL)
        
        def replace_code_block(match):
            lang = match.group(1) or 'text'
            code = match.group(2)
            
            try:
                lexer = get_lexer_by_name(lang)
                syntax = Syntax(code, lang, theme="monokai")
                
                # Convert to string representation
                from io import StringIO
                string_io = StringIO()
                console = Console(file=string_io, force_terminal=False)
                console.print(syntax)
                return string_io.getvalue()
            except:
                return match.group(0)
        
        return code_block_pattern.sub(replace_code_block, content)
    
    def get_headings(self, content: str) -> list:
        """Extract headings from markdown for navigation"""
        headings = []
        for line in content.split('\n'):
            if line.startswith('#'):
                level = len(line) - len(line.lstrip('#'))
                text = line.lstrip('#').strip()
                if text:
                    headings.append({
                        'level': level,
                        'text': text,
                        'line': content.split('\n').index(line) + 1
                    })
        return headings