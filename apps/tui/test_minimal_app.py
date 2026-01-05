#!/usr/bin/env python3
"""Minimal test app to isolate CSS issues"""

from textual.app import App
from textual.widgets import Header, Footer

class MinimalApp(App):
    CSS_PATH = ["styles/main_clean.tcss"]
    TITLE = "Test App"

    def compose(self):
        yield Header()
        yield Footer()

if __name__ == "__main__":
    app = MinimalApp()
    app.run()
