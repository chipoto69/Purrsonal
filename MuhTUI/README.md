# Purrsonal - Terminal Knowledge Super App 🚀

A blazing-fast, terminal-based knowledge management system built with Textual.

## Features

- ⚡ Lightning-fast search with `ripgrep` and `fd`
- 📝 Beautiful markdown preview with `glow`
- 🎨 Rich TUI interface with Textual
- 🔍 Fuzzy file search and content search
- 📁 Template system for quick note creation
- ⌨️ Vim-style keybindings
- 🤖 Agent-ready API for automation

## Installation

### Prerequisites

```bash
# Install required CLI tools
brew install fzf ripgrep glow fd
```

### Install Purrsonal

```bash
# Clone the repository
cd /path/to/MuhTUI

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install in development mode
pip install -e .
```

## Quick Start

```bash
# Initialize Purrsonal
./scripts/purr init

# Launch the TUI
./scripts/purr

# Or use CLI commands
./scripts/purr daily          # Create/open daily note
./scripts/purr search         # Interactive search
./scripts/purr new meeting    # Create from template
```

## Keybindings

- `Q` - Quit
- `N` - New note
- `E` - Edit selected note
- `R` - Refresh file list
- `/` - Focus search
- `?` - Show help

## Search

- Type to search file names
- Start with `/` to search content (e.g., `/keyword`)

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