"""Simplified Purrsonal app without async file operations"""

from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Input, Static, ListView, ListItem, Label
from textual.containers import Horizontal, Vertical, ScrollableContainer
from textual.binding import Binding
from pathlib import Path
import os
import subprocess

from .config import Config

class SimpleApp(App):
    """Simplified Purrsonal application"""
    
    TITLE = "Purrsonal - Simple Mode"
    
    CSS = """
    Input {
        dock: top;
        height: 3;
    }
    
    #files {
        width: 40%;
        border: solid green;
    }
    
    #preview {
        width: 60%;
        border: solid blue;
    }
    """
    
    BINDINGS = [
        ("q", "quit", "Quit"),
        ("ctrl+c", "quit", "Quit"),
        ("/", "search", "Search"),
        ("r", "refresh", "Refresh"),
        ("e", "edit", "Edit"),
        ("d", "daily", "Daily Note"),
    ]
    
    def __init__(self):
        super().__init__()
        self.config = Config()
        self.notes_dir = Path.home() / "Purrsonal"
        self.notes_dir.mkdir(exist_ok=True)
        self.files = []
        self.selected_file = None
    
    def compose(self) -> ComposeResult:
        yield Header()
        yield Input(placeholder="Search files...", id="search")
        with Horizontal():
            yield ListView(id="files")
            yield ScrollableContainer(Static("Select a file to preview", id="preview_text"), id="preview")
        yield Footer()
    
    def on_mount(self):
        """Initialize on mount"""
        self.refresh_files()
    
    def refresh_files(self, pattern=""):
        """Refresh file list synchronously"""
        try:
            # Simple file listing
            files = []
            for file in self.notes_dir.glob("**/*.md"):
                if pattern.lower() in file.name.lower():
                    files.append(file)
            
            # Update list
            self.files = sorted(files)[:50]  # Limit to 50 files
            list_view = self.query_one("#files", ListView)
            list_view.clear()
            
            for file in self.files:
                list_view.append(ListItem(Label(file.name)))
            
            self.notify(f"Found {len(self.files)} files", timeout=2)
        except Exception as e:
            self.notify(f"Error: {e}", severity="error")
    
    def on_list_view_selected(self, event):
        """Handle file selection"""
        index = event.item.index
        if 0 <= index < len(self.files):
            self.selected_file = self.files[index]
            self.update_preview()
    
    def update_preview(self):
        """Update preview pane"""
        if self.selected_file and self.selected_file.exists():
            try:
                content = self.selected_file.read_text()[:1000]  # First 1000 chars
                preview = self.query_one("#preview_text", Static)
                preview.update(content)
            except Exception as e:
                self.notify(f"Error reading file: {e}", severity="error")
    
    def on_input_changed(self, event):
        """Handle search input"""
        self.refresh_files(event.value)
    
    def action_quit(self):
        """Quit application"""
        self.exit()
    
    def action_search(self):
        """Focus search"""
        self.query_one("#search", Input).focus()
    
    def action_refresh(self):
        """Refresh files"""
        self.refresh_files()
    
    def action_edit(self):
        """Edit selected file"""
        if self.selected_file:
            # Try to open in default editor
            editor = os.environ.get("EDITOR", "nano")
            self.notify(f"Opening in {editor}...", timeout=2)
            try:
                # Use subprocess.call for blocking edit
                subprocess.call([editor, str(self.selected_file)])
                self.refresh_files()
                self.update_preview()
            except Exception as e:
                self.notify(f"Error: {e}", severity="error")
    
    def action_daily(self):
        """Create/open daily note"""
        from datetime import datetime
        date = datetime.now().strftime("%Y-%m-%d")
        daily_file = self.notes_dir / f"daily-{date}.md"
        
        if not daily_file.exists():
            daily_file.write_text(f"# Daily Note - {date}\n\n## Tasks\n- [ ] \n\n## Notes\n\n")
        
        self.selected_file = daily_file
        self.action_edit()

def run_simple():
    """Run the simple app"""
    app = SimpleApp()
    app.run()

if __name__ == "__main__":
    run_simple()