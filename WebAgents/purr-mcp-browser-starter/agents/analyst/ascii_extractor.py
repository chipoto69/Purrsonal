"""ASCII Art Extractor - Specialized pattern matcher for ASCII art discovery.

Detects and extracts:
- ASCII art blocks (box drawing, figures, diagrams)
- Hidden data patterns (base64, hex, binary in ASCII)
- Clever text arrangements (concrete poetry, shaped text)
- Technical diagrams (network maps, flowcharts)
"""
import re
import base64
import binascii
from typing import Dict, List, Tuple, Optional
from collections import Counter


class ASCIIArtExtractor:
    """Specialized extractor for ASCII art and hidden data."""
    
    def __init__(self):
        # ASCII art character sets
        self.box_chars = "┌┐└┘├┤┬┴┼─│╔╗╚╝╠╣╦╩╬═║╭╮╰╯"
        self.ascii_art_chars = r"[^\w\s]"  # Non-word, non-space chars
        self.art_indicators = ["+-", "| ", "\\", "/", "*", "#", "@", "="]
        
        # Minimum dimensions for art detection
        self.min_width = 10
        self.min_height = 3
        self.min_density = 0.3  # At least 30% special chars
        
    def extract_ascii_art(self, text: str) -> List[Dict]:
        """Extract potential ASCII art blocks from text."""
        ascii_blocks = []
        
        # Split into potential blocks (separated by blank lines)
        blocks = re.split(r'\n\s*\n', text)
        
        for block in blocks:
            if self._is_ascii_art(block):
                # Analyze the block
                analysis = self._analyze_ascii_block(block)
                if analysis:
                    ascii_blocks.append(analysis)
                    
        return ascii_blocks
    
    def _is_ascii_art(self, block: str) -> bool:
        """Determine if a text block is likely ASCII art."""
        lines = block.strip().split('\n')
        
        # Size check
        if len(lines) < self.min_height:
            return False
            
        # Check for consistent width (art tends to be aligned)
        widths = [len(line) for line in lines]
        if max(widths) < self.min_width:
            return False
            
        # Calculate special character density
        total_chars = sum(widths)
        special_chars = sum(1 for char in block if re.match(self.ascii_art_chars, char))
        density = special_chars / total_chars if total_chars > 0 else 0
        
        if density < self.min_density:
            return False
            
        # Check for art patterns
        has_boxes = any(char in block for char in self.box_chars)
        has_patterns = any(pattern in block for pattern in self.art_indicators)
        
        # Check for repetitive structures (common in ASCII art)
        char_counts = Counter(block)
        repetitive_chars = sum(1 for char, count in char_counts.items() 
                              if count > 5 and char in "|-+*#@=")
        
        return has_boxes or has_patterns or repetitive_chars > 3
    
    def _analyze_ascii_block(self, block: str) -> Dict:
        """Analyze an ASCII art block for type and hidden data."""
        lines = block.strip().split('\n')
        
        analysis = {
            "content": block,
            "dimensions": {
                "height": len(lines),
                "width": max(len(line) for line in lines),
                "total_chars": len(block)
            },
            "type": self._classify_ascii_type(block),
            "hidden_data": self._detect_hidden_data(block),
            "complexity": self._calculate_complexity(block),
            "extractable_text": self._extract_embedded_text(block)
        }
        
        return analysis
    
    def _classify_ascii_type(self, block: str) -> str:
        """Classify the type of ASCII art."""
        # Box drawing detection
        if any(char in block for char in self.box_chars):
            if "│" in block and "─" in block:
                return "table_or_box"
            return "box_drawing"
            
        # Banner/figlet style
        if block.count('#') > 20 or block.count('*') > 20:
            return "banner_text"
            
        # Diagram detection
        if "-->" in block or "<--" in block or "==>" in block:
            return "flow_diagram"
            
        # Network/tree diagram
        if "|" in block and ("+-" in block or "└" in block):
            return "tree_diagram"
            
        # Art/picture
        if "@" in block or "o" in block.lower():
            return "character_art"
            
        return "unknown_ascii"
    
    def _detect_hidden_data(self, block: str) -> Dict:
        """Detect potential hidden data in ASCII art."""
        hidden = {}
        
        # Remove obvious ASCII art characters to find hidden patterns
        cleaned = re.sub(r'[│─┌┐└┘├┤┬┴┼╔╗╚╝╠╣╦╩╬═║\s]', '', block)
        
        # Check for base64
        base64_pattern = r'[A-Za-z0-9+/]{20,}={0,2}'
        base64_matches = re.findall(base64_pattern, cleaned)
        if base64_matches:
            decoded_data = []
            for match in base64_matches:
                try:
                    decoded = base64.b64decode(match).decode('utf-8', errors='ignore')
                    if decoded.isprintable():
                        decoded_data.append(decoded)
                except:
                    pass
            if decoded_data:
                hidden['base64'] = decoded_data
                
        # Check for hex sequences
        hex_pattern = r'[0-9A-Fa-f]{8,}'
        hex_matches = re.findall(hex_pattern, cleaned)
        if hex_matches:
            hex_data = []
            for match in hex_matches:
                try:
                    decoded = binascii.unhexlify(match).decode('utf-8', errors='ignore')
                    if decoded.isprintable():
                        hex_data.append(decoded)
                except:
                    pass
            if hex_data:
                hidden['hex'] = hex_data
                
        # Check for binary
        binary_pattern = r'[01]{8,}'
        binary_matches = re.findall(binary_pattern, cleaned)
        if binary_matches:
            binary_data = []
            for match in binary_matches:
                # Process in 8-bit chunks
                for i in range(0, len(match) - 7, 8):
                    byte = match[i:i+8]
                    try:
                        char = chr(int(byte, 2))
                        if char.isprintable():
                            binary_data.append(char)
                    except:
                        pass
            if binary_data:
                hidden['binary'] = ''.join(binary_data)
                
        # Check for morse code patterns
        morse_pattern = r'[\.\-]{3,}'
        if re.search(morse_pattern, cleaned):
            hidden['possible_morse'] = True
            
        return hidden
    
    def _calculate_complexity(self, block: str) -> Dict:
        """Calculate complexity metrics for ASCII art."""
        lines = block.strip().split('\n')
        
        # Character diversity
        unique_chars = len(set(block))
        total_chars = len(block)
        
        # Structural complexity
        has_diagonal = '/' in block or '\\' in block
        has_curves = any(char in block for char in '(){}[]<>')
        has_shading = any(char in block for char in '░▒▓█')
        
        # Pattern regularity
        char_counts = Counter(block)
        most_common = char_counts.most_common(5)
        
        return {
            "unique_chars": unique_chars,
            "char_diversity": unique_chars / total_chars if total_chars > 0 else 0,
            "has_diagonal": has_diagonal,
            "has_curves": has_curves,
            "has_shading": has_shading,
            "dominant_chars": [char for char, count in most_common if char not in ' \n'],
            "estimated_effort": "high" if unique_chars > 20 else "medium" if unique_chars > 10 else "low"
        }
    
    def _extract_embedded_text(self, block: str) -> List[str]:
        """Extract readable text embedded in ASCII art."""
        embedded = []
        
        # Look for text within boxes or frames
        box_content = re.findall(r'[│|]\s*([A-Za-z0-9\s]+)\s*[│|]', block)
        embedded.extend([text.strip() for text in box_content if len(text.strip()) > 3])
        
        # Look for labels in diagrams
        label_pattern = r'(?:^|\s)([A-Z][A-Za-z0-9\s]{2,})(?:\s|$|:)'
        labels = re.findall(label_pattern, block, re.MULTILINE)
        embedded.extend([label.strip() for label in labels])
        
        # Look for titles/headers (usually centered or prominent)
        lines = block.strip().split('\n')
        for line in lines:
            # Check if line is mostly alphabetic
            alpha_ratio = sum(1 for c in line if c.isalpha()) / len(line) if line else 0
            if alpha_ratio > 0.7 and len(line.strip()) > 5:
                embedded.append(line.strip())
                
        return list(set(embedded))  # Remove duplicates
    
    def find_clever_ascii(self, blocks: List[Dict]) -> List[Dict]:
        """Filter for particularly clever or interesting ASCII art."""
        clever = []
        
        for block in blocks:
            score = 0
            
            # Hidden data is clever
            if block.get('hidden_data'):
                score += 3
                
            # Complex structures are clever
            if block['complexity']['char_diversity'] > 0.5:
                score += 2
                
            # Diagrams and technical art
            if block['type'] in ['flow_diagram', 'tree_diagram', 'table_or_box']:
                score += 2
                
            # Large, detailed art
            if block['dimensions']['total_chars'] > 500:
                score += 1
                
            # Has embedded meaningful text
            if len(block.get('extractable_text', [])) > 2:
                score += 1
                
            if score >= 3:  # Threshold for "clever"
                block['cleverness_score'] = score
                clever.append(block)
                
        return sorted(clever, key=lambda x: x['cleverness_score'], reverse=True)