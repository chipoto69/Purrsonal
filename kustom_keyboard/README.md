# Keyboard Output Tracker

Clean, standalone keyboard tracking system with no shell dependencies.

## ✅ Clean Setup Verified

- **No .zshrc dependencies** - Everything runs in isolated virtual environment
- **No global installs** - All dependencies contained in project venv
- **No PATH modifications** - Uses local launcher scripts
- **Self-contained logs** - All data stored in `~/Purrsonal/keyboard_logs/`

## 🚀 Quick Start

```bash
# One-time setup
./setup.sh

# Run tracker
./run_tracker.sh track
```

## 📁 Project Structure

```
kustom_keyboard/
├── keyboard_tracker.py           # Original basic tracker
├── keyboard_tracker_enhanced.py  # Enhanced CLI version
├── ascii_integration.py          # ASCII keyboard preset integration
├── requirements.txt              # Python dependencies
├── setup.sh                      # Setup script (no shell mods)
├── run_tracker.sh               # Launcher (created by setup)
└── venv/                        # Virtual environment (created by setup)
```

## 🎯 Features

### Enhanced Tracker
- **CLI Commands**: track, stats, heatmap, export, clean
- **CSV Export**: Export usage data for analysis
- **Heatmap Visualization**: ASCII-based keyboard usage heatmap
- **Auto-archiving**: Automatic backup of old logs
- **Session Management**: Clean start/stop with Ctrl+C

### ASCII Integration
- Analyzes ASCII art pattern usage
- Suggests keyboard layout optimizations
- Generates presets from usage patterns
- Exports telemetry for agent consumption

## 📊 Commands

```bash
# Start tracking
./run_tracker.sh track

# View statistics
./run_tracker.sh stats
./run_tracker.sh stats --date 2024-01-15

# Show keyboard heatmap
./run_tracker.sh heatmap

# Export to CSV
./run_tracker.sh export
./run_tracker.sh export -o my_data.csv

# Archive old logs
./run_tracker.sh clean --days 30

# ASCII integration
python3 ascii_integration.py analyze
python3 ascii_integration.py optimize
python3 ascii_integration.py export
python3 ascii_integration.py preset my_preset_name
```

## 📦 Data Locations

- **Logs**: `~/Purrsonal/keyboard_logs/`
- **Archives**: `~/Purrsonal/keyboard_logs/archive/`
- **Telemetry**: `~/Purrsonal/keyboard_logs/telemetry/`
- **ASCII Presets**: `~/Purrsonal/ascii_presets/`

## 🔐 Permissions

Grant Accessibility access to Terminal:
1. System Preferences → Security & Privacy
2. Privacy tab → Accessibility
3. Add Terminal.app (or your terminal)
4. Restart terminal after granting access

## 🤖 Agent Integration

The tracker produces JSON logs that agents can consume:

```python
# Example: Read today's tracking data
import json
from pathlib import Path
from datetime import datetime

log_file = Path.home() / "Purrsonal" / "keyboard_logs" / f"keys_{datetime.now():%Y-%m-%d}.json"
with open(log_file) as f:
    data = json.load(f)
    print(f"Total keystrokes: {data['total_keystrokes']}")
    print(f"Top keys: {data['top_10']}")
```

## 🧹 No Dependencies Left Behind

This setup ensures:
- No modifications to ~/.zshrc, ~/.bashrc, or any shell configs
- No global Python packages installed
- No system PATH changes
- All processes cleanly terminable
- Virtual environment isolation

## 📝 Notes

- Tracker saves every 10 keystrokes (configurable)
- Automatic daily log rotation
- Old logs auto-archive after 7 days
- All data stays local in `~/Purrsonal/`