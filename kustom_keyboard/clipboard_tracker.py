#!/usr/bin/env python3
"""
Clipboard Tracker - Monitor and analyze clipboard usage patterns
Privacy-focused local storage with rich analytics
"""
import os
import sys
import json
import hashlib
import time
import re
from datetime import datetime, timedelta
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import signal
from urllib.parse import urlparse

try:
    from AppKit import NSPasteboard, NSPasteboardTypeString, NSRunLoop, NSDate
    from Foundation import NSTimer
    MACOS_AVAILABLE = True
except ImportError:
    MACOS_AVAILABLE = False

class ClipboardTracker:
    def __init__(self, log_dir: Path = None):
        self.log_dir = log_dir or (Path.home() / "Purrsonal" / "clipboard_logs")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Session data
        self.session_start = datetime.now()
        self.last_clipboard = ""
        self.last_hash = ""
        
        # Counters and data
        self.copy_count = 0
        self.paste_count = 0  # Estimated from rapid re-copies
        self.clipboard_history = []
        
        # Categories
        self.categories = Counter()
        self.domains = Counter()
        self.languages = Counter()
        self.content_types = Counter()
        
        # Patterns
        self.copy_sources = []  # Track where copies likely came from
        self.copy_times = []  # Track when copies happen
        self.content_lengths = []
        
        # Privacy settings
        self.hash_sensitive = True  # Hash potentially sensitive data
        self.max_preview_length = 100
        self.sensitive_patterns = [
            r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
            r'\b\d{16}\b',  # Credit card
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
            r'(?i)(password|token|secret|key)[\s]*[:=][\s]*\S+',  # Credentials
        ]
        
        self.running = False
        self.pasteboard = None
        
    def categorize_content(self, content: str) -> Dict:
        """Categorize clipboard content"""
        categories = {
            'type': 'unknown',
            'language': 'unknown',
            'is_sensitive': False,
            'has_url': False,
            'has_code': False,
            'has_path': False,
            'word_count': 0,
            'line_count': 0,
            'char_count': len(content)
        }
        
        # Check for sensitive data
        for pattern in self.sensitive_patterns:
            if re.search(pattern, content):
                categories['is_sensitive'] = True
                break
        
        # Detect content type
        if re.match(r'^https?://', content):
            categories['type'] = 'url'
            categories['has_url'] = True
            try:
                domain = urlparse(content).netloc
                self.domains[domain] += 1
            except:
                pass
        elif re.match(r'^[/~][\w/.-]+', content):
            categories['type'] = 'file_path'
            categories['has_path'] = True
        elif re.search(r'(def |class |function |import |const |var |let )', content):
            categories['type'] = 'code'
            categories['has_code'] = True
            # Detect programming language
            if 'def ' in content or 'import ' in content:
                categories['language'] = 'python'
            elif 'function' in content or 'const ' in content:
                categories['language'] = 'javascript'
            elif '#include' in content:
                categories['language'] = 'c/c++'
        elif re.match(r'^[\d\s+\-*/=.]+$', content):
            categories['type'] = 'numbers'
        elif len(content.split()) > 5:
            categories['type'] = 'text'
            categories['word_count'] = len(content.split())
        elif len(content) < 50:
            categories['type'] = 'snippet'
        else:
            categories['type'] = 'mixed'
        
        categories['line_count'] = content.count('\n') + 1
        
        return categories
    
    def process_clipboard(self, content: str):
        """Process new clipboard content"""
        # Skip if same as last
        content_hash = hashlib.md5(content.encode()).hexdigest()
        if content_hash == self.last_hash:
            return
        
        self.last_hash = content_hash
        self.copy_count += 1
        
        # Categorize
        categories = self.categorize_content(content)
        self.content_types[categories['type']] += 1
        self.content_lengths.append(categories['char_count'])
        
        # Store entry (with privacy protection)
        entry = {
            'timestamp': datetime.now().isoformat(),
            'hash': content_hash,
            'categories': categories,
            'length': len(content),
            'preview': self._get_safe_preview(content, categories['is_sensitive'])
        }
        
        # Full content only for non-sensitive data
        if not categories['is_sensitive'] and not self.hash_sensitive:
            entry['content'] = content
        
        self.clipboard_history.append(entry)
        self.copy_times.append(time.time())
        
        # Save periodically
        if self.copy_count % 10 == 0:
            self.save_data()
    
    def _get_safe_preview(self, content: str, is_sensitive: bool) -> str:
        """Get safe preview of content"""
        if is_sensitive:
            return "[SENSITIVE DATA REDACTED]"
        
        if len(content) <= self.max_preview_length:
            return content
        
        # Show beginning and end
        preview = content[:50] + " ... " + content[-30:]
        return preview.replace('\n', ' ')
    
    def save_data(self):
        """Save session data"""
        data = {
            'session': {
                'start': self.session_start.isoformat(),
                'end': datetime.now().isoformat(),
                'duration_minutes': int((datetime.now() - self.session_start).total_seconds() / 60)
            },
            'statistics': {
                'total_copies': self.copy_count,
                'unique_items': len(set(h['hash'] for h in self.clipboard_history)),
                'content_types': dict(self.content_types),
                'top_domains': dict(self.domains.most_common(10)),
                'avg_length': int(sum(self.content_lengths) / len(self.content_lengths)) if self.content_lengths else 0,
                'max_length': max(self.content_lengths) if self.content_lengths else 0
            },
            'patterns': {
                'copies_per_hour': self._calculate_copy_rate(),
                'peak_copy_time': self._find_peak_time(),
                'common_types': dict(self.content_types.most_common(5))
            },
            'history': self.clipboard_history[-100:]  # Keep last 100 items
        }
        
        # Save daily log
        log_file = self.log_dir / f"clipboard_{datetime.now().strftime('%Y-%m-%d')}.json"
        with open(log_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        return log_file
    
    def _calculate_copy_rate(self) -> float:
        """Calculate copies per hour"""
        if not self.copy_times or len(self.copy_times) < 2:
            return 0
        
        duration_hours = (self.copy_times[-1] - self.copy_times[0]) / 3600
        return round(len(self.copy_times) / duration_hours, 1) if duration_hours > 0 else 0
    
    def _find_peak_time(self) -> str:
        """Find hour with most copies"""
        if not self.clipboard_history:
            return "N/A"
        
        hours = Counter()
        for entry in self.clipboard_history:
            hour = datetime.fromisoformat(entry['timestamp']).hour
            hours[hour] += 1
        
        if hours:
            peak_hour = hours.most_common(1)[0][0]
            return f"{peak_hour:02d}:00-{(peak_hour+1)%24:02d}:00"
        return "N/A"
    
    def check_clipboard(self):
        """Check clipboard for changes"""
        if not self.pasteboard:
            self.pasteboard = NSPasteboard.generalPasteboard()
        
        # Get current clipboard content
        content = self.pasteboard.stringForType_(NSPasteboardTypeString)
        
        if content and content != self.last_clipboard:
            self.last_clipboard = content
            self.process_clipboard(content)
    
    def start_tracking(self):
        """Start clipboard monitoring"""
        if not MACOS_AVAILABLE:
            print("❌ macOS clipboard API not available")
            return False
        
        print("🚀 Starting Clipboard Tracker...")
        print("   📋 Monitoring clipboard activity")
        print("   🔒 Privacy protection enabled")
        print("   📊 Analytics running")
        print(f"   📁 Logging to {self.log_dir}")
        print("   Press Ctrl+C to stop\n")
        
        self.running = True
        self.pasteboard = NSPasteboard.generalPasteboard()
        
        # Set up timer to check clipboard every 0.5 seconds
        timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            0.5,  # Check every 500ms
            self,
            'check_clipboard',
            None,
            True
        )
        
        # Set up signal handler
        signal.signal(signal.SIGINT, self.stop_tracking)
        
        # Run the event loop
        try:
            NSRunLoop.currentRunLoop().run()
        except KeyboardInterrupt:
            self.stop_tracking()
        
        return True
    
    def stop_tracking(self, signum=None, frame=None):
        """Stop tracking and show summary"""
        self.running = False
        self.print_summary()
        self.save_data()
        print("\n✅ Data saved")
        sys.exit(0)
    
    def print_summary(self):
        """Print session summary"""
        duration = (datetime.now() - self.session_start).total_seconds() / 60
        
        print("\n" + "="*60)
        print("📋 CLIPBOARD SESSION SUMMARY")
        print("="*60)
        
        print(f"\n📊 Statistics:")
        print(f"   Duration: {int(duration)} minutes")
        print(f"   Total copies: {self.copy_count}")
        print(f"   Unique items: {len(set(h['hash'] for h in self.clipboard_history))}")
        
        if self.content_types:
            print(f"\n📝 Content Types:")
            for content_type, count in self.content_types.most_common(5):
                percentage = (count / self.copy_count * 100) if self.copy_count > 0 else 0
                print(f"   {content_type:12} {count:3} ({percentage:.1f}%)")
        
        if self.domains:
            print(f"\n🌐 Top Domains:")
            for domain, count in self.domains.most_common(5):
                print(f"   {domain[:30]:30} {count:3}")
        
        if self.content_lengths:
            print(f"\n📏 Content Sizes:")
            print(f"   Average: {int(sum(self.content_lengths)/len(self.content_lengths))} chars")
            print(f"   Largest: {max(self.content_lengths)} chars")
            print(f"   Smallest: {min(self.content_lengths)} chars")
        
        print(f"\n⚡ Activity:")
        print(f"   Copy rate: {self._calculate_copy_rate()} per hour")
        print(f"   Peak time: {self._find_peak_time()}")
        
        print("="*60)

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Clipboard Tracker - Monitor clipboard patterns")
    parser.add_argument('--no-hash', action='store_true', help='Store full content (less privacy)')
    parser.add_argument('--log-dir', type=Path, help='Custom log directory')
    
    args = parser.parse_args()
    
    tracker = ClipboardTracker(args.log_dir)
    if args.no_hash:
        tracker.hash_sensitive = False
    
    tracker.start_tracking()

if __name__ == "__main__":
    main()