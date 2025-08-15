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

## ⚙️ Configuration

Configuration file: `~/.purr/config.toml`

```toml
[general]
notes_dir = "~/Purrsonal"
editor = "nvim"  # or "code", "vim", etc.
theme = "dark"

[search]
preview_lines = 20
max_results = 100
ignore_patterns = [".git", ".DS_Store"]

[templates]
daily = "# Daily Note - {date}\n\n## Tasks\n- [ ] \n\n## Notes\n"
meeting = "# Meeting - {title}\n**Date:** {date}\n\n## Agenda\n"
```

## 📚 CLI Commands

| Command | Description | Example |
|---------|-------------|---------|
| `purr` | Launch TUI application | `purr` |
| `purr search [query]` | Interactive file search | `purr search project` |
| `purr grep <query>` | Search content in all notes | `purr grep TODO` |
| `purr new <template>` | Create from template | `purr new meeting` |
| `purr daily` | Open/create today's daily note | `purr daily` |
| `purr list` | List all markdown files | `purr list` |
| `purr preview` | Browse with preview | `purr preview` |
| `purr edit` | Select and edit a note | `purr edit` |
| `purr config` | Edit configuration | `purr config` |
| `purr init` | Initialize Purrsonal | `purr init` |

## 📝 Note Templates

| Template | Use Case | Shortcut |
|----------|----------|----------|
| `daily` | Daily journal entries | `purr daily` |
| `meeting` | Meeting notes with agenda | `purr new meeting` |
| `project` | Project documentation | `purr new project` |

## 🛠️ Development

```bash
# Run TUI in development mode with auto-reload
textual run --dev purrsonal.app:PurrsonalApp

# Run tests (coming soon)
pytest tests/

# Check code style
black purrsonal/
pylint purrsonal/
```

## 📋 Project Structure

```
MuhTUI/
├── purrsonal/          # Main application package
│   ├── app.py         # Textual TUI application
│   ├── config.py      # Configuration management
│   ├── search.py      # Search engine (fd/rg wrapper)
│   ├── preview.py     # Markdown preview handler
│   └── plugins/       # Plugin system (coming soon)
├── scripts/
│   └── purr          # CLI wrapper script
├── config/           # Default configurations
├── requirements.txt  # Python dependencies
└── setup.py         # Package setup
```

## 🗺️ Roadmap

### Phase 1: Core (✅ Complete)
- [x] Basic TUI with search and preview
- [x] CLI commands and templates
- [x] Configuration system

### Phase 2: Enhanced Features (🚧 In Progress)
- [ ] Multi-pane layouts
- [ ] Advanced keybindings
- [ ] Git auto-commit

### Phase 3: Plugin System
- [ ] Plugin architecture
- [ ] LLM integration
- [ ] Semantic search with embeddings

### Phase 4: Super App Features
- [ ] Knowledge graph visualization
- [ ] Agent API (BasementAGI)
- [ ] Export to various formats
- [ ] Voice notes transcription

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

MIT License - See LICENSE file for details

## 🙏 Acknowledgments

Built with amazing open-source tools:
- [Textual](https://textual.textualize.io/) - Terminal UI framework
- [ripgrep](https://github.com/BurntSushi/ripgrep) - Fast text search
- [fd](https://github.com/sharkdp/fd) - Fast file finder
- [glow](https://github.com/charmbracelet/glow) - Markdown renderer
- [fzf](https://github.com/junegunn/fzf) - Fuzzy finder