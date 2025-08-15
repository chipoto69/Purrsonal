#!/bin/bash
# Keyboard Tracker Launcher
# Double-click this file to run the tracker

cd "$(dirname "$0")"
source venv/bin/activate
echo "🚀 Starting Keyboard Tracker Ultra..."
echo ""
echo "⚠️  If this fails, grant Accessibility permissions to Terminal:"
echo "   System Settings → Privacy & Security → Accessibility"
echo ""
python3 keyboard_tracker_ultra.py