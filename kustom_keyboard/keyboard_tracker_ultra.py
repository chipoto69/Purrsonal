#!/usr/bin/env python3
"""
Keyboard Tracker Ultra - Rich data collection with timing, patterns, and speed
Captures individual keystroke timestamps for detailed analytics
"""
import os
import sys
import json
import time
from datetime import datetime, timedelta
from collections import Counter, deque
from pathlib import Path
from typing import Dict, List, Optional, Tuple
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

# Enhanced key mapping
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
}

class KeyboardTrackerUltra:
    def __init__(self, log_dir: Path = None):
        self.log_dir = log_dir or (Path.home() / "Purrsonal" / "keyboard_logs")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Session data
        self.session_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.session_start = time.time()
        self.last_key_time = time.time()
        
        # Counters
        self.key_counts = Counter()
        self.total_keystrokes = 0
        
        # Rich data structures
        self.keystroke_times = deque(maxlen=10000)  # Last 10k keystroke timestamps
        self.key_intervals = deque(maxlen=1000)     # Time between keystrokes
        self.burst_speeds = []                       # Speed bursts (10 key windows)
        self.session_chunks = []                     # 5-minute chunks of activity
        
        # Pattern tracking
        self.bigrams = Counter()  # Two-key sequences
        self.trigrams = Counter()  # Three-key sequences
        self.last_keys = deque(maxlen=3)
        
        # Speed tracking
        self.current_chunk_start = time.time()
        self.current_chunk_keys = 0
        self.chunk_duration = 300  # 5 minutes
        
        # Error tracking
        self.backspace_sequences = []
        self.corrections = 0
        
        self.running = False
        self.run_loop = None
    
    def calculate_current_speed(self) -> Dict:
        """Calculate current typing speed metrics"""
        now = time.time()
        
        # CPM over last 60 seconds
        recent_times = [t for t in self.keystroke_times if now - t < 60]
        cpm_60s = len(recent_times) if recent_times else 0
        
        # CPM over last 10 seconds (burst speed)
        burst_times = [t for t in self.keystroke_times if now - t < 10]
        cpm_burst = len(burst_times) * 6 if burst_times else 0
        
        # Average interval between keys
        if self.key_intervals:
            avg_interval = sum(self.key_intervals) / len(self.key_intervals)
            theoretical_max_cpm = int(60 / avg_interval) if avg_interval > 0 else 0
        else:
            avg_interval = 0
            theoretical_max_cpm = 0
        
        return {
            'cpm_60s': cpm_60s,
            'cpm_burst': cpm_burst,
            'avg_interval_ms': int(avg_interval * 1000),
            'theoretical_max_cpm': theoretical_max_cpm
        }
    
    def detect_patterns(self):
        """Detect typing patterns and habits"""
        patterns = {
            'common_bigrams': dict(self.bigrams.most_common(20)),
            'common_trigrams': dict(self.trigrams.most_common(10)),
            'error_rate': (self.corrections / self.total_keystrokes * 100) if self.total_keystrokes > 0 else 0,
            'space_ratio': (self.key_counts.get('space', 0) / self.total_keystrokes * 100) if self.total_keystrokes > 0 else 0,
        }
        
        # Detect typing rhythm
        if len(self.key_intervals) > 100:
            import statistics
            patterns['rhythm'] = {
                'median_interval_ms': int(statistics.median(self.key_intervals) * 1000),
                'stdev_interval_ms': int(statistics.stdev(self.key_intervals) * 1000),
                'consistency_score': min(100, int(100 - statistics.stdev(self.key_intervals) * 100))
            }
        
        return patterns
    
    def save_rich_data(self):
        """Save comprehensive session data"""
        now = time.time()
        session_duration = now - self.session_start
        
        # Calculate final metrics
        speed_metrics = self.calculate_current_speed()
        patterns = self.detect_patterns()
        
        # Build rich data structure
        data = {
            'session': {
                'id': self.session_id,
                'start': datetime.fromtimestamp(self.session_start).isoformat(),
                'end': datetime.now().isoformat(),
                'duration_seconds': int(session_duration),
                'duration_minutes': round(session_duration / 60, 1)
            },
            'totals': {
                'keystrokes': self.total_keystrokes,
                'unique_keys': len(self.key_counts),
                'estimated_words': self.key_counts.get('space', 0),
                'corrections': self.corrections
            },
            'speed': {
                'average_cpm': int(self.total_keystrokes / (session_duration / 60)) if session_duration > 0 else 0,
                'average_wpm': int(self.key_counts.get('space', 0) / (session_duration / 60) / 5) if session_duration > 0 else 0,
                'peak_cpm': max(self.burst_speeds) if self.burst_speeds else 0,
                'current': speed_metrics
            },
            'keys': {
                'counts': dict(self.key_counts),
                'top_10': dict(self.key_counts.most_common(10))
            },
            'patterns': patterns,
            'activity': {
                'chunks': self.session_chunks,
                'active_time_ratio': self._calculate_active_ratio()
            }
        }
        
        # Save main log
        log_file = self.log_dir / f"keys_{datetime.now().strftime('%Y-%m-%d')}_ultra.json"
        with open(log_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        # Save detailed session file
        session_file = self.log_dir / "sessions" / f"session_{self.session_id}.json"
        session_file.parent.mkdir(exist_ok=True)
        with open(session_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        return log_file
    
    def _calculate_active_ratio(self) -> float:
        """Calculate ratio of active vs idle time"""
        if len(self.keystroke_times) < 2:
            return 0
        
        active_time = 0
        last_time = self.keystroke_times[0]
        
        for key_time in self.keystroke_times:
            interval = key_time - last_time
            if interval < 5:  # Consider active if less than 5 seconds between keys
                active_time += interval
            last_time = key_time
        
        total_time = time.time() - self.session_start
        return round(active_time / total_time, 2) if total_time > 0 else 0
    
    def event_callback(self, proxy, event_type, event, refcon):
        """Enhanced event callback with timing and pattern detection"""
        if event_type == kCGEventKeyDown:
            now = time.time()
            keycode = CGEventGetIntegerValueField(event, kCGKeyboardEventKeycode)
            key = KEY_MAP.get(keycode, f"keycode_{keycode}")
            
            # Update counters
            self.key_counts[key] += 1
            self.total_keystrokes += 1
            
            # Track timing
            self.keystroke_times.append(now)
            interval = now - self.last_key_time
            if interval < 10:  # Ignore long pauses
                self.key_intervals.append(interval)
            self.last_key_time = now
            
            # Track patterns
            self.last_keys.append(key)
            if len(self.last_keys) >= 2:
                bigram = f"{self.last_keys[-2]}_{key}"
                self.bigrams[bigram] += 1
            if len(self.last_keys) >= 3:
                trigram = f"{self.last_keys[-3]}_{self.last_keys[-2]}_{key}"
                self.trigrams[trigram] += 1
            
            # Track corrections
            if key == "delete":
                self.corrections += 1
                if len(self.backspace_sequences) == 0 or now - self.backspace_sequences[-1][-1] > 2:
                    self.backspace_sequences.append([now])
                else:
                    self.backspace_sequences[-1].append(now)
            
            # Track speed bursts
            if len(self.keystroke_times) >= 10:
                recent = [t for t in self.keystroke_times if now - t < 2]
                if len(recent) >= 10:
                    burst_cpm = len(recent) * 30  # 10 keys in 2 seconds = X keys per minute
                    self.burst_speeds.append(burst_cpm)
            
            # Track 5-minute chunks
            if now - self.current_chunk_start > self.chunk_duration:
                if self.current_chunk_keys > 0:
                    self.session_chunks.append({
                        'time': datetime.fromtimestamp(self.current_chunk_start).strftime('%H:%M'),
                        'keystrokes': self.current_chunk_keys,
                        'kpm': int(self.current_chunk_keys / 5)  # Keys per minute for this chunk
                    })
                self.current_chunk_start = now
                self.current_chunk_keys = 0
            
            self.current_chunk_keys += 1
            
            # Auto-save every 100 keystrokes
            if self.total_keystrokes % 100 == 0:
                self.save_rich_data()
        
        return event
    
    def start_tracking(self):
        """Start tracking with rich data collection"""
        if not MACOS_AVAILABLE:
            print("❌ macOS event tap not available")
            return False
        
        print("🚀 Starting Keyboard Tracker Ultra...")
        print("   📊 Rich analytics enabled")
        print("   ⚡ Real-time speed tracking")
        print("   🎯 Pattern detection active")
        
        signal.signal(signal.SIGINT, self.stop_tracking)
        
        tap = CGEventTapCreate(
            0, 0, 0,
            CGEventMaskBit(kCGEventKeyDown),
            self.event_callback,
            None
        )
        
        if not tap:
            print("❌ Failed to create event tap (check Accessibility permissions)")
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
        print(f"   📁 Logging to {self.log_dir}")
        print("   Press Ctrl+C to stop and view summary\n")
        
        try:
            CFRunLoopRun()
        finally:
            self.print_session_summary()
            self.save_rich_data()
            print("\n✅ Session data saved")
        
        return True
    
    def stop_tracking(self, signum=None, frame=None):
        """Stop tracking and save data"""
        if self.running and self.run_loop:
            CFRunLoopStop(self.run_loop)
            self.running = False
    
    def print_session_summary(self):
        """Print comprehensive session summary"""
        duration = time.time() - self.session_start
        speed = self.calculate_current_speed()
        patterns = self.detect_patterns()
        
        print("\n" + "="*60)
        print("⌨️  SESSION SUMMARY")
        print("="*60)
        
        print(f"\n📊 Statistics:")
        print(f"   Duration: {int(duration//60)}m {int(duration%60)}s")
        print(f"   Total keystrokes: {self.total_keystrokes:,}")
        print(f"   Unique keys: {len(self.key_counts)}")
        print(f"   Estimated words: {self.key_counts.get('space', 0):,}")
        
        print(f"\n⚡ Speed Metrics:")
        print(f"   Average: {int(self.total_keystrokes / (duration / 60))} CPM")
        print(f"   Peak burst: {max(self.burst_speeds) if self.burst_speeds else 0} CPM")
        print(f"   Last minute: {speed['cpm_60s']} CPM")
        
        print(f"\n🎯 Patterns:")
        print(f"   Error rate: {patterns['error_rate']:.1f}%")
        print(f"   Typing consistency: {patterns.get('rhythm', {}).get('consistency_score', 'N/A')}%")
        print(f"   Active time: {self._calculate_active_ratio()*100:.1f}%")
        
        if self.bigrams:
            print(f"\n🔤 Top 5 Key Combinations:")
            for i, (bigram, count) in enumerate(self.bigrams.most_common(5), 1):
                keys = bigram.replace('_', '→')
                print(f"   {i}. {keys}: {count}")
        
        print("\n" + "="*60)

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Keyboard Tracker Ultra - Rich analytics tracking")
    parser.add_argument('--log-dir', type=Path, help='Custom log directory')
    
    args = parser.parse_args()
    
    tracker = KeyboardTrackerUltra(args.log_dir)
    tracker.start_tracking()

if __name__ == "__main__":
    main()