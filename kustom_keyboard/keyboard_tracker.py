#!/usr/bin/env python3
import os
import json
import time
from datetime import datetime
from collections import Counter
from pathlib import Path

try:
    from Quartz import CGEventTapCreate, CGEventMaskBit, kCGEventKeyDown, \
        CGEventTapEnable, CFMachPortCreateRunLoopSource, CFRunLoopAddSource, \
        CFRunLoopRun, kCFRunLoopDefaultMode
    from Quartz import CGEventGetIntegerValueField, kCGKeyboardEventKeycode
except ImportError:
    raise SystemExit("❌ Requires pyobjc-framework-Quartz (install via pip)")

# Paths
ROOT_DIR = Path.home() / "Purrsonal" / "keyboard_logs"
ROOT_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = ROOT_DIR / f"keys_{datetime.now().strftime('%Y-%m-%d')}.json"

# Mapping table (can be extended with ASCII keyboard layer mapping)
KEY_MAP = {
    0: "a", 11: "b", 8: "c", 2: "d", 14: "e", 3: "f",
    5: "g", 4: "h", 34: "i", 38: "j", 40: "k", 37: "l",
    46: "m", 45: "n", 31: "o", 35: "p", 12: "q", 15: "r",
    1: "s", 17: "t", 32: "u", 9: "v", 13: "w", 7: "x",
    16: "y", 6: "z", 49: "space", 36: "return", 51: "delete"
}

# Counters
counts = Counter()

def log_to_file():
    data = {
        "timestamp": datetime.now().isoformat(),
        "counts": counts
    }
    with open(LOG_FILE, "w") as f:
        json.dump(data, f, indent=2)

def event_callback(proxy, event_type, event, refcon):
    if event_type == kCGEventKeyDown:
        keycode = CGEventGetIntegerValueField(event, kCGKeyboardEventKeycode)
        key = KEY_MAP.get(keycode, f"keycode_{keycode}")
        counts[key] += 1
        log_to_file()
    return event

def main():
    print(f"📝 Keyboard tracker logging to {LOG_FILE}")
    tap = CGEventTapCreate(
        0,  # kCGSessionEventTap
        0,  # kCGHeadInsertEventTap
        0,
        CGEventMaskBit(kCGEventKeyDown),
        event_callback,
        None
    )
    if not tap:
        raise SystemExit("❌ Failed to create event tap. Check Accessibility permissions.")
    
    CGEventTapEnable(tap, True)
    run_loop_source = CFMachPortCreateRunLoopSource(None, tap, 0)
    CFRunLoopAddSource(
        os.CFRunLoopGetCurrent(),
        run_loop_source,
        kCFRunLoopDefaultMode
    )
    CFRunLoopRun()

if __name__ == "__main__":
    main()


