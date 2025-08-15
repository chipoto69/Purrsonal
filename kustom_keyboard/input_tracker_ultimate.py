#!/usr/bin/env python3
"""
Input Tracker Ultimate - Complete input monitoring suite
Tracks keyboard, mouse, and clipboard with rich analytics and visualizations
"""
import os
import sys
import json
import time
import hashlib
import re
from datetime import datetime, timedelta
from collections import Counter, deque, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import signal
import math

try:
    from Quartz import (
        CGEventTapCreate, CGEventMaskBit, kCGEventKeyDown, kCGEventLeftMouseDown,
        kCGEventRightMouseDown, kCGEventMouseMoved, kCGEventScrollWheel,
        CGEventTapEnable, CFMachPortCreateRunLoopSource, CFRunLoopAddSource,
        CFRunLoopRun, CFRunLoopStop, kCFRunLoopDefaultMode, CFRunLoopGetCurrent,
        CGEventGetIntegerValueField, kCGKeyboardEventKeycode,
        CGEventGetLocation, CGDisplayBounds, CGMainDisplayID
    )
    from AppKit import NSPasteboard, NSPasteboardTypeString, NSScreen
    MACOS_AVAILABLE = True
except ImportError:
    MACOS_AVAILABLE = False

# Key mapping
KEY_MAP = {
    0: "a", 11: "b", 8: "c", 2: "d", 14: "e", 3: "f",
    5: "g", 4: "h", 34: "i", 38: "j", 40: "k", 37: "l",
    46: "m", 45: "n", 31: "o", 35: "p", 12: "q", 15: "r",
    1: "s", 17: "t", 32: "u", 9: "v", 13: "w", 7: "x",
    16: "y", 6: "z", 49: "space", 36: "return", 51: "delete"
}

class InputTrackerUltimate:
    def __init__(self, log_dir: Path = None):
        self.log_dir = log_dir or (Path.home() / "Purrsonal" / "input_logs")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Session
        self.session_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.session_start = time.time()
        
        # Keyboard tracking
        self.key_counts = Counter()
        self.total_keystrokes = 0
        self.keystroke_times = deque(maxlen=10000)
        self.key_intervals = deque(maxlen=1000)
        self.last_key_time = time.time()
        
        # Mouse tracking
        self.mouse_clicks = {
            'left': 0,
            'right': 0,
            'middle': 0,
            'total': 0
        }
        self.click_positions = []  # Store click coordinates
        self.mouse_distance = 0  # Total distance traveled
        self.last_mouse_pos = None
        self.mouse_speed_samples = deque(maxlen=100)
        self.scroll_events = 0
        
        # Click heatmap grid (divide screen into zones)
        self.screen_width = 1920  # Will update dynamically
        self.screen_height = 1080
        self.heatmap_grid = defaultdict(int)  # 50x50 pixel zones
        self.grid_size = 50
        
        # Clipboard tracking
        self.clipboard_history = []
        self.last_clipboard = ""
        self.last_clipboard_hash = ""
        self.copy_count = 0
        self.pasteboard = None
        
        # Activity patterns
        self.activity_timeline = []  # Track activity intensity over time
        self.idle_periods = []
        self.last_activity = time.time()
        
        # Combined metrics
        self.click_to_key_ratio = 0
        self.activity_score = 0
        
        self.running = False
        self.run_loop = None
        
        # Get actual screen dimensions
        self._update_screen_dimensions()
    
    def _update_screen_dimensions(self):
        """Get actual screen dimensions"""
        if MACOS_AVAILABLE:
            try:
                main_display = CGMainDisplayID()
                bounds = CGDisplayBounds(main_display)
                self.screen_width = int(bounds.size.width)
                self.screen_height = int(bounds.size.height)
            except:
                pass  # Keep defaults
    
    def process_mouse_click(self, x: float, y: float, button: str):
        """Process mouse click event"""
        self.mouse_clicks[button] += 1
        self.mouse_clicks['total'] += 1
        
        # Store position
        self.click_positions.append({
            'x': int(x),
            'y': int(y),
            'button': button,
            'time': time.time()
        })
        
        # Update heatmap grid
        grid_x = int(x / self.grid_size)
        grid_y = int(y / self.grid_size)
        self.heatmap_grid[(grid_x, grid_y)] += 1
        
        # Keep only last 1000 clicks for memory efficiency
        if len(self.click_positions) > 1000:
            self.click_positions.pop(0)
    
    def process_mouse_move(self, x: float, y: float):
        """Track mouse movement distance"""
        if self.last_mouse_pos:
            # Calculate distance
            dx = x - self.last_mouse_pos[0]
            dy = y - self.last_mouse_pos[1]
            distance = math.sqrt(dx*dx + dy*dy)
            
            # Update total distance (in pixels)
            self.mouse_distance += distance
            
            # Calculate speed (pixels per second)
            if distance > 0:
                speed = distance * 2  # Since we sample at 500ms intervals
                self.mouse_speed_samples.append(speed)
        
        self.last_mouse_pos = (x, y)
    
    def generate_click_heatmap(self) -> str:
        """Generate ASCII heatmap of click positions"""
        if not self.heatmap_grid:
            return "No click data yet"
        
        # Create ASCII visualization
        max_clicks = max(self.heatmap_grid.values()) if self.heatmap_grid else 1
        
        # Create a simplified 40x20 grid for display
        display_grid = [[0 for _ in range(40)] for _ in range(20)]
        
        for (grid_x, grid_y), count in self.heatmap_grid.items():
            # Map to display grid
            display_x = min(int(grid_x * 40 / (self.screen_width / self.grid_size)), 39)
            display_y = min(int(grid_y * 20 / (self.screen_height / self.grid_size)), 19)
            display_grid[display_y][display_x] += count
        
        # Convert to ASCII
        heatmap = []
        intensity_chars = " ·░▒▓█"
        
        for row in display_grid:
            line = ""
            for value in row:
                intensity = min(int(value / max_clicks * 5), 5) if max_clicks > 0 else 0
                line += intensity_chars[intensity]
            heatmap.append(line)
        
        return "\n".join(heatmap)
    
    def check_clipboard(self):
        """Check for clipboard changes"""
        if not self.pasteboard:
            self.pasteboard = NSPasteboard.generalPasteboard()
        
        content = self.pasteboard.stringForType_(NSPasteboardTypeString)
        if content:
            content_hash = hashlib.md5(content.encode()).hexdigest()
            if content_hash != self.last_clipboard_hash:
                self.last_clipboard_hash = content_hash
                self.copy_count += 1
                
                # Store clipboard entry
                self.clipboard_history.append({
                    'time': time.time(),
                    'length': len(content),
                    'type': self._detect_content_type(content),
                    'preview': content[:50] if len(content) <= 50 else content[:50] + "..."
                })
    
    def _detect_content_type(self, content: str) -> str:
        """Detect type of clipboard content"""
        if re.match(r'^https?://', content):
            return 'url'
        elif re.match(r'^[/~][\w/.-]+', content):
            return 'path'
        elif re.search(r'(def |class |function |import |const |var |let )', content):
            return 'code'
        elif len(content.split()) > 5:
            return 'text'
        else:
            return 'snippet'
    
    def calculate_activity_score(self) -> float:
        """Calculate overall activity intensity score"""
        now = time.time()
        
        # Recent activity in last minute
        recent_keys = len([t for t in self.keystroke_times if now - t < 60])
        recent_clicks = len([c for c in self.click_positions if now - c['time'] < 60])
        
        # Normalize to 0-100 scale
        key_score = min(recent_keys / 3, 100)  # 180 keys/min = 100%
        click_score = min(recent_clicks / 0.5, 100)  # 30 clicks/min = 100%
        
        return (key_score + click_score) / 2
    
    def event_callback(self, proxy, event_type, event, refcon):
        """Handle all input events"""
        now = time.time()
        
        # Update activity tracking
        if now - self.last_activity > 30:  # 30 second idle threshold
            self.idle_periods.append({
                'start': self.last_activity,
                'end': now,
                'duration': now - self.last_activity
            })
        self.last_activity = now
        
        # Keyboard events
        if event_type == kCGEventKeyDown:
            keycode = CGEventGetIntegerValueField(event, kCGKeyboardEventKeycode)
            key = KEY_MAP.get(keycode, f"keycode_{keycode}")
            
            self.key_counts[key] += 1
            self.total_keystrokes += 1
            self.keystroke_times.append(now)
            
            # Track intervals
            interval = now - self.last_key_time
            if interval < 10:
                self.key_intervals.append(interval)
            self.last_key_time = now
        
        # Mouse click events
        elif event_type == kCGEventLeftMouseDown:
            location = CGEventGetLocation(event)
            self.process_mouse_click(location.x, location.y, 'left')
        
        elif event_type == kCGEventRightMouseDown:
            location = CGEventGetLocation(event)
            self.process_mouse_click(location.x, location.y, 'right')
        
        # Mouse movement
        elif event_type == kCGEventMouseMoved:
            location = CGEventGetLocation(event)
            self.process_mouse_move(location.x, location.y)
        
        # Scroll events
        elif event_type == kCGEventScrollWheel:
            self.scroll_events += 1
        
        # Periodic saves and clipboard check
        if (self.total_keystrokes + self.mouse_clicks['total']) % 50 == 0:
            self.check_clipboard()
            self.save_data()
        
        return event
    
    def save_data(self):
        """Save comprehensive input data"""
        now = time.time()
        duration = now - self.session_start
        
        # Calculate metrics
        self.activity_score = self.calculate_activity_score()
        self.click_to_key_ratio = (self.mouse_clicks['total'] / self.total_keystrokes) if self.total_keystrokes > 0 else 0
        
        # Calculate typing speed
        if self.keystroke_times:
            recent_keys = len([t for t in self.keystroke_times if now - t < 60])
            cpm = recent_keys if recent_keys else 0
        else:
            cpm = 0
        
        # Calculate mouse speed
        avg_mouse_speed = sum(self.mouse_speed_samples) / len(self.mouse_speed_samples) if self.mouse_speed_samples else 0
        
        data = {
            'session': {
                'id': self.session_id,
                'start': datetime.fromtimestamp(self.session_start).isoformat(),
                'end': datetime.now().isoformat(),
                'duration_minutes': round(duration / 60, 1)
            },
            'keyboard': {
                'total_keystrokes': self.total_keystrokes,
                'unique_keys': len(self.key_counts),
                'top_keys': dict(self.key_counts.most_common(10)),
                'current_cpm': cpm,
                'avg_cpm': int(self.total_keystrokes / (duration / 60)) if duration > 0 else 0
            },
            'mouse': {
                'clicks': dict(self.mouse_clicks),
                'distance_pixels': int(self.mouse_distance),
                'distance_meters': round(self.mouse_distance * 0.0264583333 / 100, 2),  # Assuming 96 DPI
                'avg_speed_pps': int(avg_mouse_speed),
                'scroll_events': self.scroll_events,
                'click_zones': dict(Counter(self.heatmap_grid).most_common(10))
            },
            'clipboard': {
                'copies': self.copy_count,
                'recent_types': Counter([c['type'] for c in self.clipboard_history[-20:]]),
                'avg_length': int(sum(c['length'] for c in self.clipboard_history) / len(self.clipboard_history)) if self.clipboard_history else 0
            },
            'patterns': {
                'activity_score': round(self.activity_score, 1),
                'click_to_key_ratio': round(self.click_to_key_ratio, 2),
                'idle_periods': len(self.idle_periods),
                'total_idle_minutes': round(sum(p['duration'] for p in self.idle_periods) / 60, 1) if self.idle_periods else 0
            }
        }
        
        # Save main log
        log_file = self.log_dir / f"input_{datetime.now().strftime('%Y-%m-%d')}.json"
        with open(log_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        # Save detailed session
        session_file = self.log_dir / "sessions" / f"session_{self.session_id}.json"
        session_file.parent.mkdir(exist_ok=True)
        
        detailed_data = data.copy()
        detailed_data['click_heatmap'] = self.generate_click_heatmap()
        
        with open(session_file, 'w') as f:
            json.dump(detailed_data, f, indent=2)
        
        return log_file
    
    def start_tracking(self):
        """Start comprehensive input tracking"""
        if not MACOS_AVAILABLE:
            print("❌ macOS APIs not available")
            return False
        
        print("🚀 Starting Input Tracker Ultimate")
        print("="*50)
        print("   ⌨️  Keyboard tracking: ON")
        print("   🖱️  Mouse tracking: ON") 
        print("   📋 Clipboard monitoring: ON")
        print("   📊 Real-time analytics: ON")
        print("   🗺️  Click heatmap: ON")
        print("="*50)
        print(f"   📁 Logging to {self.log_dir}")
        print("   Press Ctrl+C to stop and view summary\n")
        
        signal.signal(signal.SIGINT, self.stop_tracking)
        
        # Create event tap for keyboard and mouse
        event_mask = (
            CGEventMaskBit(kCGEventKeyDown) |
            CGEventMaskBit(kCGEventLeftMouseDown) |
            CGEventMaskBit(kCGEventRightMouseDown) |
            CGEventMaskBit(kCGEventMouseMoved) |
            CGEventMaskBit(kCGEventScrollWheel)
        )
        
        tap = CGEventTapCreate(
            0, 0, 0,
            event_mask,
            self.event_callback,
            None
        )
        
        if not tap:
            print("❌ Failed to create event tap")
            print("   Grant Accessibility permissions in System Settings")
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
        self.pasteboard = NSPasteboard.generalPasteboard()
        
        try:
            CFRunLoopRun()
        finally:
            self.print_summary()
            self.save_data()
            print("\n✅ Session saved")
        
        return True
    
    def stop_tracking(self, signum=None, frame=None):
        """Stop tracking"""
        if self.running and self.run_loop:
            CFRunLoopStop(self.run_loop)
            self.running = False
    
    def print_summary(self):
        """Print comprehensive session summary"""
        duration = time.time() - self.session_start
        
        print("\n" + "="*60)
        print("🎯 INPUT TRACKING SESSION SUMMARY")
        print("="*60)
        
        print(f"\n⏱️  Duration: {int(duration//60)}m {int(duration%60)}s")
        print(f"📊 Activity Score: {self.calculate_activity_score():.1f}/100")
        
        print(f"\n⌨️  KEYBOARD:")
        print(f"   Total keystrokes: {self.total_keystrokes:,}")
        print(f"   Average CPM: {int(self.total_keystrokes / (duration / 60)) if duration > 0 else 0}")
        print(f"   Top 3 keys: {', '.join([f'{k}({v})' for k,v in self.key_counts.most_common(3)])}")
        
        print(f"\n🖱️  MOUSE:")
        print(f"   Total clicks: {self.mouse_clicks['total']:,}")
        print(f"   Left/Right: {self.mouse_clicks['left']}/{self.mouse_clicks['right']}")
        print(f"   Distance traveled: {self.mouse_distance * 0.0264583333 / 100:.1f} meters")
        print(f"   Scroll events: {self.scroll_events}")
        
        print(f"\n📋 CLIPBOARD:")
        print(f"   Copies: {self.copy_count}")
        if self.clipboard_history:
            types = Counter([c['type'] for c in self.clipboard_history])
            print(f"   Types: {', '.join([f'{k}({v})' for k,v in types.most_common()])}")
        
        print(f"\n🗺️  CLICK HEATMAP (darker = more clicks):")
        print("   " + "─" * 40)
        heatmap = self.generate_click_heatmap()
        for line in heatmap.split('\n')[:10]:  # Show first 10 lines
            print(f"   {line}")
        
        print(f"\n💤 IDLE TIME:")
        total_idle = sum(p['duration'] for p in self.idle_periods)
        print(f"   Idle periods: {len(self.idle_periods)}")
        print(f"   Total idle: {int(total_idle/60)}m {int(total_idle%60)}s")
        print(f"   Active ratio: {100 - (total_idle/duration*100):.1f}%")
        
        print("="*60)

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Input Tracker Ultimate - Complete input monitoring")
    parser.add_argument('--log-dir', type=Path, help='Custom log directory')
    
    args = parser.parse_args()
    
    tracker = InputTrackerUltimate(args.log_dir)
    tracker.start_tracking()

if __name__ == "__main__":
    main()