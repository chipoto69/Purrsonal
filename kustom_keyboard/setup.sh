#!/bin/bash

# Keyboard Tracker Setup Script
# Sets up the environment without modifying shell configs

echo "🚀 Setting up Keyboard Output Tracker..."

# Create virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv venv

# Activate and install dependencies
echo "📥 Installing dependencies..."
source venv/bin/activate
pip install -r requirements.txt

# Create directories
echo "📁 Creating log directories..."
mkdir -p ~/Purrsonal/keyboard_logs
mkdir -p ~/Purrsonal/keyboard_logs/archive
mkdir -p ~/Purrsonal/ascii_presets

# Create launcher script
echo "🔧 Creating launcher script..."
cat > run_tracker.sh << 'EOF'
#!/bin/bash
# Activate virtual environment and run tracker
source "$(dirname "$0")/venv/bin/activate"
python3 "$(dirname "$0")/keyboard_tracker_enhanced.py" "$@"
EOF

chmod +x run_tracker.sh

# Create desktop shortcut (optional)
if [[ -d ~/Desktop ]]; then
    cat > ~/Desktop/KeyboardTracker.command << 'EOF'
#!/bin/bash
cd "$(dirname "$0")/../ORGANIZED/ACTIVE_PROJECTS/Purrsonal/kustom_keyboard"
./run_tracker.sh track
EOF
    chmod +x ~/Desktop/KeyboardTracker.command
    echo "💻 Created desktop shortcut"
fi

echo "✅ Setup complete!"
echo ""
echo "Usage:"
echo "  ./run_tracker.sh track        # Start tracking"
echo "  ./run_tracker.sh stats        # View statistics"
echo "  ./run_tracker.sh heatmap      # Show keyboard heatmap"
echo "  ./run_tracker.sh export       # Export to CSV"
echo ""
echo "⚠️  Remember to grant Accessibility permissions to Terminal"
echo "   System Preferences → Security & Privacy → Privacy → Accessibility"