# Purrsonal - Terminal Knowledge Super App 🚀

A blazing-fast, local-first, terminal-based knowledge management system that combines the power of modern CLI tools with a beautiful TUI interface. Built with Python's Textual framework for a responsive, SSH-friendly experience.

## ✨ Features

### Core Functionality (✅ Implemented)
- ⚡ **Lightning-fast search** - Powered by `ripgrep` and `fd` for instant results
- 📝 **Beautiful markdown preview** - Real-time rendering with `glow`
- 🎨 **Rich TUI interface** - Split-pane layout with Textual framework
- 🔍 **Smart search modes** - Fuzzy file search and deep content search
- 📁 **Template system** - Quick note creation (daily, meeting, project)
- ⌨️ **Keyboard-driven** - Vim-style keybindings for efficiency
- 🏠 **Local-first** - Your data stays on your machine
- 🖥️ **SSH-friendly** - Works perfectly over remote connections

### Coming Soon
- 🤖 **Agent API** - BasementAGI integration for automation
- 🧠 **Semantic search** - Vector embeddings with ChromaDB
- 🔌 **Plugin system** - Extend with custom functionality
- 📊 **Knowledge graph** - Visualize note connections
- 🔄 **Git integration** - Auto-commit and version control

## 🚀 Installation

### Prerequisites

```bash
# macOS (Homebrew)
brew install fzf ripgrep glow fd

# Linux (apt)
sudo apt install fzf ripgrep fd-find
# Install glow from https://github.com/charmbracelet/glow

# Verify installation
which fzf rg glow fd
```

### Install Purrsonal

```bash
# Navigate to MuhTUI directory
cd /path/to/MuhTUI

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install in development mode (optional)
pip install -e .
```

## 🎯 Quick Start

```bash
# Initialize Purrsonal (one-time setup)
./scripts/purr init

# Launch the TUI application
./scripts/purr

# Or use CLI commands directly
./scripts/purr daily          # Create/open today's daily note
./scripts/purr search         # Interactive file search with preview
./scripts/purr grep "term"    # Search content across all notes
./scripts/purr new meeting    # Create new note from template
```

## ⌨️ TUI Keybindings

| Key | Action | Description |
|-----|--------|-------------|
| `Q` | Quit | Exit the application |
| `N` | New Note | Create a new note from template |
| `E` | Edit | Open selected note in your editor |
| `R` | Refresh | Reload the file list |
| `/` | Search | Focus the search input |
| `?` | Help | Show help information |
| `↑↓` | Navigate | Move through file list |
| `Enter` | Select | Preview selected file |

## 🔍 Search Modes

### File Search
- Start typing to search file names in real-time
- Uses fuzzy matching for flexible results
- Example: `daily` finds all daily notes

### Content Search
- Start with `/` to search inside files
- Powered by ripgrep for speed
- Example: `/TODO` finds all TODO items across notes

## Configuration

Edit `~/.purr/config.toml` to customize:
- Notes directory
- Editor preference
- Keybindings
- Templates

## CLI Commands

```bash
purr                  # Launch TUI
purr search [query]   # Search files/content
purr grep <query>     # Search content
purr new <template>   # Create from template
purr daily           # Open daily note
purr list            # List all notes
purr preview         # Preview with fzf
purr edit            # Select and edit
purr config          # Edit configuration
```

## Templates

- `daily` - Daily journal entry
- `meeting` - Meeting notes
- `project` - Project documentation

## Development

```bash
# Run in dev mode with auto-reload
textual run --dev purrsonal.app:PurrsonalApp
```

## Roadmap

- [ ] Plugin system
- [ ] Semantic search with embeddings
- [ ] Git integration
- [ ] Agent API
- [ ] Graph visualization
- [ ] Export functionality

## License

MIT