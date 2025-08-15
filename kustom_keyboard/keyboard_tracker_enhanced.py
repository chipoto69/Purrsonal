#!/usr/bin/env python3
"""
Keyboard Output Tracker - Enhanced Version
Tracks keyboard usage with CLI, CSV export, and live stats
"""
import os
import sys
import json
import csv
import argparse
from datetime import datetime, timedelta
from collections import Counter
from pathlib import Path
from typing import Dict, Optional
import signal

try:
    from Quartz import (
        CGEventTapCreate, CGEventMaskBit, kCGEventKeyDown,
        CGEventTapEnable, CFMachPortCreateRunLoopSource, 
        CFRunLoopAddSource, CFRunLoopRun, CFRunLoopStop,
        kCFRunLoopDefaultMode, CFRunLoopGetCurrent
    )
    from Quartz import CGEventGetIntegerValueField, kCGKeyboardEventKeycode
    MACOS_AVAILABLE = True
except ImportError:
    MACOS_AVAILABLE = False

# Configuration
CONFIG = {
    "root_dir": Path.home() / "Purrsonal" / "keyboard_logs",
    "ascii_presets_dir": Path.home() / "Purrsonal" / "ascii_presets",
    "log_interval": 10,  # Save to disk every N keystrokes
    "auto_backup": True,
    "backup_days": 7
}

# Extended key mapping (includes special keys and modifiers)
KEY_MAP = {
    # Letters
    0: "a", 11: "b", 8: "c", 2: "d", 14: "e", 3: "f",
    5: "g", 4: "h", 34: "i", 38: "j", 40: "k", 37: "l",
    46: "m", 45: "n", 31: "o", 35: "p", 12: "q", 15: "r",
    1: "s", 17: "t", 32: "u", 9: "v", 13: "w", 7: "x",
    16: "y", 6: "z",
    
    # Numbers
    18: "1", 19: "2", 20: "3", 21: "4", 23: "5",
    22: "6", 26: "7", 28: "8", 25: "9", 29: "0",
    
    # Special keys
    49: "space", 36: "return", 51: "delete", 53: "escape",
    48: "tab", 55: "cmd", 56: "shift", 58: "option", 59: "control",
    
    # Punctuation
    33: "[", 30: "]", 42: "\\", 41: ";", 39: "'",
    43: ",", 47: ".", 44: "/", 27: "-", 24: "=",
    
    # Function keys
    122: "f1", 120: "f2", 99: "f3", 118: "f4", 96: "f5",
    97: "f6", 98: "f7", 100: "f8", 101: "f9", 109: "f10",
    
    # Arrow keys
    123: "left", 124: "right", 125: "down", 126: "up"
}

class KeyboardTracker:
    def __init__(self, config: Dict = CONFIG):
        self.config = config
        self.root_dir = config["root_dir"]
        self.root_dir.mkdir(parents=True, exist_ok=True)
        
        self.session_start = datetime.now()
        self.counts = Counter()
        self.stroke_count = 0
        self.last_save = datetime.now()
        self.running = False
        self.run_loop = None
        
        # Load existing data for today
        self.load_today_data()
        
    def load_today_data(self):
        """Load existing data from today's log file"""
        today_file = self.get_log_file()
        if today_file.exists():
            try:
                with open(today_file, 'r') as f:
                    data = json.load(f)
                    if isinstance(data, dict) and 'counts' in data:
                        self.counts = Counter(data['counts'])
            except (json.JSONDecodeError, KeyError):
                pass
    
    def get_log_file(self, date: Optional[datetime] = None) -> Path:
        """Get log file path for given date"""
        if date is None:
            date = datetime.now()
        return self.root_dir / f"keys_{date.strftime('%Y-%m-%d')}.json"
    
    def save_data(self):
        """Save current counts to JSON file"""
        data = {
            "timestamp": datetime.now().isoformat(),
            "session_start": self.session_start.isoformat(),
            "total_keystrokes": sum(self.counts.values()),
            "unique_keys": len(self.counts),
            "counts": dict(self.counts),
            "top_10": dict(self.counts.most_common(10))
        }
        
        log_file = self.get_log_file()
        with open(log_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        # Auto-backup old files
        if self.config.get("auto_backup"):
            self.backup_old_logs()
    
    def backup_old_logs(self):
        """Move logs older than backup_days to archive"""
        archive_dir = self.root_dir / "archive"
        archive_dir.mkdir(exist_ok=True)
        
        cutoff = datetime.now() - timedelta(days=self.config["backup_days"])
        for log_file in self.root_dir.glob("keys_*.json"):
            try:
                date_str = log_file.stem.replace("keys_", "")
                file_date = datetime.strptime(date_str, "%Y-%m-%d")
                if file_date < cutoff:
                    log_file.rename(archive_dir / log_file.name)
            except ValueError:
                continue
    
    def export_csv(self, output_file: Optional[Path] = None):
        """Export current data to CSV"""
        if output_file is None:
            output_file = self.root_dir / f"keys_{datetime.now().strftime('%Y-%m-%d')}.csv"
        
        with open(output_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["Key", "Count", "Percentage"])
            
            total = sum(self.counts.values())
            for key, count in self.counts.most_common():
                percentage = (count / total * 100) if total > 0 else 0
                writer.writerow([key, count, f"{percentage:.2f}%"])
        
        return output_file
    
    def print_stats(self):
        """Print current statistics"""
        total = sum(self.counts.values())
        unique = len(self.counts)
        
        print("\n📊 Keyboard Statistics")
        print("=" * 40)
        print(f"Session started: {self.session_start.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Total keystrokes: {total:,}")
        print(f"Unique keys used: {unique}")
        
        if self.counts:
            print("\n🔝 Top 10 Keys:")
            for i, (key, count) in enumerate(self.counts.most_common(10), 1):
                percentage = (count / total * 100) if total > 0 else 0
                print(f"  {i:2}. {key:10} {count:6,} ({percentage:5.2f}%)")
        
        print("\n📁 Log location:", self.get_log_file())
    
    def print_heatmap(self):
        """Print ASCII heatmap of keyboard usage"""
        # Simplified QWERTY layout for visualization
        rows = [
            "1234567890-=",
            "qwertyuiop[]",
            "asdfghjkl;'",
            "zxcvbnm,./"
        ]
        
        total = sum(self.counts.values())
        if total == 0:
            print("No data to display")
            return
        
        print("\n🔥 Keyboard Heatmap (darker = more used)")
        print("=" * 40)
        
        for row in rows:
            line = ""
            for char in row:
                count = self.counts.get(char, 0)
                intensity = min(int(count / total * 100), 9) if total > 0 else 0
                
                # Use different characters for intensity levels
                if intensity == 0:
                    line += "·"
                elif intensity <= 2:
                    line += "░"
                elif intensity <= 4:
                    line += "▒"
                elif intensity <= 6:
                    line += "▓"
                else:
                    line += "█"
                line += " "
            print(line)
    
    def event_callback(self, proxy, event_type, event, refcon):
        """Handle keyboard events"""
        if event_type == kCGEventKeyDown:
            keycode = CGEventGetIntegerValueField(event, kCGKeyboardEventKeycode)
            key = KEY_MAP.get(keycode, f"keycode_{keycode}")
            
            self.counts[key] += 1
            self.stroke_count += 1
            
            # Save periodically
            if self.stroke_count % self.config["log_interval"] == 0:
                self.save_data()
        
        return event
    
    def start_tracking(self):
        """Start the keyboard event tap"""
        if not MACOS_AVAILABLE:
            print("❌ macOS event tap not available. Install pyobjc-framework-Quartz")
            return False
        
        print("🚀 Starting keyboard tracker...")
        
        # Set up signal handler for clean shutdown
        signal.signal(signal.SIGINT, self.stop_tracking)
        
        tap = CGEventTapCreate(
            0,  # kCGSessionEventTap
            0,  # kCGHeadInsertEventTap
            0,  # kCGEventTapOptionDefault
            CGEventMaskBit(kCGEventKeyDown),
            self.event_callback,
            None
        )
        
        if not tap:
            print("❌ Failed to create event tap.")
            print("   Grant Accessibility permissions in System Preferences")
            return False
        
        CGEventTapEnable(tap, True)
        run_loop_source = CFMachPortCreateRunLoopSource(None, tap, 0)
        self.run_loop = CFRunLoopGetCurrent()
        
        CFRunLoopAddSource(
            self.run_loop,
            run_loop_source,
            kCFRunLoopDefaultMode
        )
        
        self.running = True
        print(f"📝 Logging to {self.get_log_file()}")
        print("   Press Ctrl+C to stop\n")
        
        try:
            CFRunLoopRun()
        finally:
            self.save_data()
            print("\n✅ Tracker stopped. Data saved.")
        
        return True
    
    def stop_tracking(self, signum=None, frame=None):
        """Stop the event tap"""
        if self.running and self.run_loop:
            CFRunLoopStop(self.run_loop)
            self.running = False

def main():
    parser = argparse.ArgumentParser(
        description="Keyboard Output Tracker - Track your typing patterns",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Track command
    track_parser = subparsers.add_parser('track', help='Start tracking keyboard input')
    
    # Stats command
    stats_parser = subparsers.add_parser('stats', help='Show current statistics')
    stats_parser.add_argument('--date', help='Date to show stats for (YYYY-MM-DD)')
    
    # Export command
    export_parser = subparsers.add_parser('export', help='Export data to CSV')
    export_parser.add_argument('--output', '-o', help='Output file path')
    export_parser.add_argument('--date', help='Date to export (YYYY-MM-DD)')
    
    # Heatmap command
    heatmap_parser = subparsers.add_parser('heatmap', help='Show keyboard heatmap')
    heatmap_parser.add_argument('--date', help='Date to show heatmap for (YYYY-MM-DD)')
    
    # Clean command
    clean_parser = subparsers.add_parser('clean', help='Archive old log files')
    clean_parser.add_argument('--days', type=int, default=7, help='Keep logs from last N days')
    
    args = parser.parse_args()
    
    # Default to track if no command specified
    if not args.command:
        args.command = 'track'
    
    tracker = KeyboardTracker()
    
    if args.command == 'track':
        tracker.start_tracking()
    
    elif args.command == 'stats':
        if hasattr(args, 'date') and args.date:
            # Load specific date's data
            try:
                date = datetime.strptime(args.date, '%Y-%m-%d')
                log_file = tracker.get_log_file(date)
                if log_file.exists():
                    with open(log_file, 'r') as f:
                        data = json.load(f)
                        tracker.counts = Counter(data.get('counts', {}))
                        tracker.session_start = datetime.fromisoformat(
                            data.get('session_start', datetime.now().isoformat())
                        )
            except (ValueError, json.JSONDecodeError):
                print(f"❌ Could not load data for {args.date}")
                return
        
        tracker.print_stats()
    
    elif args.command == 'export':
        output = Path(args.output) if args.output else None
        exported = tracker.export_csv(output)
        print(f"✅ Exported to {exported}")
    
    elif args.command == 'heatmap':
        if hasattr(args, 'date') and args.date:
            try:
                date = datetime.strptime(args.date, '%Y-%m-%d')
                log_file = tracker.get_log_file(date)
                if log_file.exists():
                    with open(log_file, 'r') as f:
                        data = json.load(f)
                        tracker.counts = Counter(data.get('counts', {}))
            except (ValueError, json.JSONDecodeError):
                print(f"❌ Could not load data for {args.date}")
                return
        
        tracker.print_heatmap()
    
    elif args.command == 'clean':
        tracker.config['backup_days'] = args.days
        tracker.backup_old_logs()
        print(f"✅ Archived logs older than {args.days} days")

if __name__ == "__main__":
    main()