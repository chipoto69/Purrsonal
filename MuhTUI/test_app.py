#!/usr/bin/env python3
"""Test minimal app to debug freezing issue"""

from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static
from textual.binding import Binding

class TestApp(App):
    """Minimal test app"""
    
    TITLE = "Test App - Press Q to quit"
    
    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("ctrl+c", "quit", "Quit"),
    ]
    
    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("Test App Running\n\nPress Q to quit")
        yield Footer()
    
    def action_quit(self):
        """Quit the application"""
        print("Quit action called")
        self.exit()

if __name__ == "__main__":
    app = TestApp()
    app.run()
    print("App exited cleanly")