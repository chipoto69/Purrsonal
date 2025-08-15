#!/usr/bin/env python3
"""
ASCII Keyboard Integration Module
Bridges keyboard tracking with ASCII preset system
"""
import json
from pathlib import Path
from typing import Dict, List, Optional
from collections import Counter
from datetime import datetime

class ASCIIKeyboardIntegration:
    def __init__(self):
        self.preset_dir = Path.home() / "Purrsonal" / "ascii_presets"
        self.logs_dir = Path.home() / "Purrsonal" / "keyboard_logs"
        self.preset_file = Path(__file__).parent / "ascii_keyboard.json"
        
        # Load ASCII keyboard configuration
        self.ascii_config = self.load_ascii_config()
        self.layer_usage = Counter()
        
    def load_ascii_config(self) -> Dict:
        """Load ASCII keyboard configuration"""
        if self.preset_file.exists():
            with open(self.preset_file, 'r') as f:
                return json.load(f)
        return {}
    
    def analyze_ascii_patterns(self, log_file: Optional[Path] = None) -> Dict:
        """Analyze keyboard logs for ASCII art pattern usage"""
        if log_file is None:
            log_file = self.logs_dir / f"keys_{datetime.now().strftime('%Y-%m-%d')}.json"
        
        if not log_file.exists():
            return {"error": "No log file found"}
        
        with open(log_file, 'r') as f:
            data = json.load(f)
        
        counts = Counter(data.get('counts', {}))
        
        # Analyze ASCII character usage
        ascii_chars = {
            'box_drawing': ['─', '│', '┌', '┐', '└', '┘', '├', '┤', '┬', '┴', '┼'],
            'block_elements': ['█', '▓', '▒', '░', '▀', '▄', '▌', '▐'],
            'math_symbols': ['±', '×', '÷', '≈', '≠', '≤', '≥', '∞'],
            'arrows': ['←', '→', '↑', '↓', '↔', '↕'],
            'special': ['•', '◦', '▪', '▫', '★', '☆', '♦', '♠', '♣', '♥']
        }
        
        pattern_usage = {}
        for category, chars in ascii_chars.items():
            usage = sum(counts.get(char, 0) for char in chars)
            pattern_usage[category] = {
                'count': usage,
                'chars_used': [c for c in chars if counts.get(c, 0) > 0]
            }
        
        return {
            'total_keystrokes': sum(counts.values()),
            'ascii_patterns': pattern_usage,
            'top_ascii': [
                (char, count) for char, count in counts.most_common(50)
                if ord(char) > 127 if isinstance(char, str) and len(char) == 1 else False
            ][:10]
        }
    
    def generate_preset(self, name: str, keys: List[str]) -> Dict:
        """Generate a new ASCII preset from frequently used patterns"""
        preset = {
            'name': name,
            'created': datetime.now().isoformat(),
            'keys': keys,
            'layout': self.create_layout_from_keys(keys)
        }
        
        # Save preset
        preset_file = self.preset_dir / f"{name}.json"
        with open(preset_file, 'w') as f:
            json.dump(preset, f, indent=2)
        
        return preset
    
    def create_layout_from_keys(self, keys: List[str]) -> List[List[str]]:
        """Create a keyboard layout from a list of keys"""
        # Simple 10-key rows for now
        layout = []
        for i in range(0, len(keys), 10):
            layout.append(keys[i:i+10])
        return layout
    
    def suggest_optimizations(self) -> Dict:
        """Suggest keyboard layout optimizations based on usage"""
        analysis = self.analyze_ascii_patterns()
        
        suggestions = []
        
        # Check for high usage patterns
        for category, data in analysis.get('ascii_patterns', {}).items():
            if data['count'] > 100:
                suggestions.append({
                    'type': 'high_usage',
                    'category': category,
                    'recommendation': f"Consider creating a dedicated layer for {category} characters",
                    'chars': data['chars_used']
                })
        
        # Check for inefficient patterns (placeholder for more complex analysis)
        top_ascii = analysis.get('top_ascii', [])
        if top_ascii:
            suggestions.append({
                'type': 'frequency',
                'recommendation': "Most used ASCII characters should be on primary layer",
                'top_chars': [char for char, _ in top_ascii[:5]]
            })
        
        return {
            'analysis_date': datetime.now().isoformat(),
            'suggestions': suggestions,
            'stats': {
                'total_keystrokes': analysis.get('total_keystrokes', 0),
                'ascii_usage': sum(
                    data['count'] 
                    for data in analysis.get('ascii_patterns', {}).values()
                )
            }
        }
    
    def export_telemetry(self, output_dir: Optional[Path] = None) -> Path:
        """Export telemetry data for agent consumption"""
        if output_dir is None:
            output_dir = self.logs_dir / "telemetry"
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        telemetry = {
            'timestamp': datetime.now().isoformat(),
            'ascii_analysis': self.analyze_ascii_patterns(),
            'optimizations': self.suggest_optimizations(),
            'active_presets': self.list_active_presets()
        }
        
        output_file = output_dir / f"telemetry_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w') as f:
            json.dump(telemetry, f, indent=2)
        
        return output_file
    
    def list_active_presets(self) -> List[str]:
        """List currently available ASCII presets"""
        if not self.preset_dir.exists():
            return []
        
        return [f.stem for f in self.preset_dir.glob("*.json")]

def main():
    """CLI for ASCII integration"""
    import argparse
    
    parser = argparse.ArgumentParser(description="ASCII Keyboard Integration")
    subparsers = parser.add_subparsers(dest='command')
    
    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze ASCII pattern usage')
    
    # Optimize command
    optimize_parser = subparsers.add_parser('optimize', help='Get optimization suggestions')
    
    # Export command
    export_parser = subparsers.add_parser('export', help='Export telemetry for agents')
    
    # Preset command
    preset_parser = subparsers.add_parser('preset', help='Generate preset from usage')
    preset_parser.add_argument('name', help='Preset name')
    
    args = parser.parse_args()
    
    integration = ASCIIKeyboardIntegration()
    
    if args.command == 'analyze':
        result = integration.analyze_ascii_patterns()
        print(json.dumps(result, indent=2))
    
    elif args.command == 'optimize':
        suggestions = integration.suggest_optimizations()
        print(json.dumps(suggestions, indent=2))
    
    elif args.command == 'export':
        output = integration.export_telemetry()
        print(f"✅ Telemetry exported to {output}")
    
    elif args.command == 'preset':
        # Get top ASCII chars from analysis
        analysis = integration.analyze_ascii_patterns()
        top_chars = [char for char, _ in analysis.get('top_ascii', [])[:30]]
        
        if top_chars:
            preset = integration.generate_preset(args.name, top_chars)
            print(f"✅ Generated preset: {args.name}")
            print(json.dumps(preset, indent=2))
        else:
            print("❌ No ASCII characters found in usage data")

if __name__ == "__main__":
    main()