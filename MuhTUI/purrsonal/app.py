"""Main Textual application for Purrsonal"""

from textual import on
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, ScrollableContainer
from textual.widgets import Header, Footer, Input, Static, ListView, ListItem, Label
from textual.reactive import reactive
from textual.binding import Binding
from textual.screen import Screen
from pathlib import Path
import asyncio
from datetime import datetime
import subprocess

from .config import Config
from .search import SearchEngine
from .preview import MarkdownPreview

class SearchInput(Input):
    """Custom search input widget"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(
            placeholder="Search files and content...",
            *args, **kwargs
        )

class FileList(ListView):
    """File list widget"""
    
    selected_file = reactive(None)
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.files = []
    
    def update_files(self, files):
        """Update the file list"""
        self.clear()
        self.files = files
        for file in files:
            # Show relative path from notes dir
            display_name = file.name
            if file.parent.name != '.':
                display_name = f"{file.parent.name}/{display_name}"
            self.append(ListItem(Label(display_name)))
    
    def on_list_view_selected(self, event):
        """Handle file selection"""
        if 0 <= event.item.index < len(self.files):
            self.selected_file = self.files[event.item.index]

class PreviewPane(ScrollableContainer):
    """Markdown preview pane"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.preview = MarkdownPreview()
        self.current_file = None
        self.static_widget = Static("Select a file to preview", id="preview-content")
        
    def compose(self) -> ComposeResult:
        yield self.static_widget
    
    def update_preview(self, file_path: Path):
        """Update preview with file content"""
        if not file_path or not file_path.exists():
            self.static_widget.update("File not found")
            return
        
        self.current_file = file_path
        
        # Try to render with glow first
        preview_text = self.preview.render_with_glow(file_path)
        
        if "Error" in preview_text:
            # Fallback to rich rendering
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            preview_text = self.preview.render_with_rich(content)
        
        self.static_widget.update(preview_text)

class StatusBar(Static):
    """Status bar widget"""
    
    def __init__(self, *args, **kwargs):
        super().__init__("Ready", *args, **kwargs)
        self.file_count = 0
        self.current_file = None
    
    def update_status(self, message: str = None, file_count: int = None, current_file: Path = None):
        """Update status bar"""
        if file_count is not None:
            self.file_count = file_count
        if current_file is not None:
            self.current_file = current_file
        
        if message:
            status = message
        else:
            status = f"Files: {self.file_count}"
            if self.current_file:
                status += f" | Current: {self.current_file.name}"
        
        self.update(status)

class MainScreen(Screen):
    """Main application screen"""
    
    CSS = """
    SearchInput {
        dock: top;
        height: 3;
        margin: 0 1;
    }
    
    #file-list {
        width: 40%;
        border: solid $accent;
        margin: 0 1;
    }
    
    #preview-pane {
        width: 60%;
        border: solid $accent;
        margin: 0 1;
    }
    
    #status-bar {
        dock: bottom;
        height: 1;
        background: $surface;
        color: $text;
        padding: 0 1;
    }
    
    #content-area {
        height: 100%;
    }
    """
    
    def __init__(self, config: Config, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.config = config
        self.search_engine = SearchEngine(config.notes_dir)
        self.search_input = SearchInput(id="search-input")
        self.file_list = FileList(id="file-list")
        self.preview_pane = PreviewPane(id="preview-pane")
        self.status_bar = StatusBar(id="status-bar")
    
    def compose(self) -> ComposeResult:
        """Compose the UI"""
        yield Header(show_clock=True)
        yield self.search_input
        with Horizontal(id="content-area"):
            yield self.file_list
            yield self.preview_pane
        yield self.status_bar
        yield Footer()
    
    async def on_mount(self):
        """Initialize on mount"""
        # Load initial file list
        await self.refresh_files()
        self.search_input.focus()
    
    async def refresh_files(self, pattern: str = ""):
        """Refresh file list"""
        files = await self.search_engine.search_files(pattern)
        self.file_list.update_files(files)
        self.status_bar.update_status(file_count=len(files))
    
    @on(Input.Changed, "#search-input")
    async def on_search_changed(self, event: Input.Changed):
        """Handle search input changes"""
        query = event.value
        if query.startswith('/'):
            # Content search
            query = query[1:]
            if len(query) >= 2:
                results = await self.search_engine.search_content(query)
                # Convert results to file list
                files = list(set(r[0] for r in results))
                self.file_list.update_files(files)
                self.status_bar.update_status(f"Found {len(results)} matches in {len(files)} files")
        else:
            # File search
            await self.refresh_files(query)
    
    @on(FileList.selected_file)
    def on_file_selected(self, event):
        """Handle file selection"""
        if self.file_list.selected_file:
            self.preview_pane.update_preview(self.file_list.selected_file)
            self.status_bar.update_status(current_file=self.file_list.selected_file)

class PurrsonalApp(App):
    """Main Purrsonal application"""
    
    # CSS_PATH = "app.tcss"  # Commented out - using inline CSS instead
    TITLE = "Purrsonal - Terminal Knowledge Manager"
    
    BINDINGS = [
        Binding("q", "quit", "Quit", key_display="Q"),
        Binding("ctrl+c", "quit", "Quit", show=False),
        Binding("ctrl+q", "quit", "Force Quit", show=False),
        Binding("escape", "escape_action", "Back/Cancel", show=False),
        Binding("n", "new_note", "New Note", key_display="N"),
        Binding("e", "edit_note", "Edit", key_display="E"),
        Binding("r", "refresh", "Refresh", key_display="R"),
        Binding("/", "search", "Search", key_display="/"),
        Binding("?", "help", "Help", key_display="?"),
    ]
    
    def __init__(self, config_path: Path = None):
        super().__init__()
        self.config = Config(config_path)
        self.main_screen = MainScreen(self.config)
    
    def on_mount(self):
        """Initialize app on mount"""
        self.push_screen(self.main_screen)
    
    def action_new_note(self):
        """Create a new note"""
        try:
            # For now, create a daily note
            date_str = datetime.now().strftime("%Y-%m-%d")
            file_path = self.config.notes_dir / f"daily-{date_str}.md"
            
            if not file_path.exists():
                template = self.config.get("templates.daily", "# Daily Note\n\n")
                content = template.format(date=date_str)
                file_path.write_text(content)
            
            # Open in editor (non-blocking)
            editor = self.config.get("general.editor", "nvim")
            subprocess.Popen([editor, str(file_path)])
            
            # Show notification
            self.notify(f"Opening {file_path.name} in {editor}", timeout=3)
            
            # Refresh file list after a delay
            self.set_timer(2, self.main_screen.refresh_files)
        except Exception as e:
            self.notify(f"Error creating note: {e}", severity="error")
    
    def action_edit_note(self):
        """Edit selected note"""
        try:
            if self.main_screen.file_list.selected_file:
                editor = self.config.get("general.editor", "nvim")
                file_path = self.main_screen.file_list.selected_file
                
                # Open in editor (non-blocking)
                subprocess.Popen([editor, str(file_path)])
                
                # Show notification
                self.notify(f"Opening {file_path.name} in {editor}", timeout=3)
                
                # Refresh preview after a delay
                self.set_timer(2, lambda: self.main_screen.preview_pane.update_preview(file_path))
            else:
                self.notify("No file selected", severity="warning")
        except Exception as e:
            self.notify(f"Error opening file: {e}", severity="error")
    
    def action_refresh(self):
        """Refresh file list"""
        self.call_later(self.main_screen.refresh_files)
    
    def action_search(self):
        """Focus search input"""
        self.main_screen.search_input.focus()
    
    def action_quit(self):
        """Quit the application"""
        self.exit()
    
    def action_escape_action(self):
        """Handle escape key - clear search or unfocus"""
        # Clear search input if it has content
        if self.main_screen.search_input.value:
            self.main_screen.search_input.value = ""
            self.call_later(self.main_screen.refresh_files)
        # Otherwise unfocus the search input
        elif self.main_screen.search_input.has_focus:
            self.main_screen.file_list.focus()
        # If nothing is focused on search, ask to quit
        else:
            self.notify("Press Q to quit", timeout=2)
    
    def action_help(self):
        """Show help"""
        help_text = """
        Purrsonal Help
        ==============
        
        Keybindings:
        Q - Quit
        N - New Note
        E - Edit Selected Note
        R - Refresh File List
        / - Focus Search
        ? - Show This Help
        
        Search:
        - Type to search file names
        - Start with / to search content (e.g., /keyword)
        """
        self.notify(help_text, title="Help", timeout=10)

def main():
    """Main entry point"""
    app = PurrsonalApp()
    app.run()

if __name__ == "__main__":
    main()