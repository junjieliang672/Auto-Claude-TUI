#!/usr/bin/env python3
"""
Auto Claude TUI - Entry Point.

This is the main entry point for the Auto Claude Terminal User Interface.
Run this file to start the TUI application:

    python main.py

For development with hot reloading:

    textual run --dev main.py
"""

import sys
from pathlib import Path

# Add the apps directory to path for imports
apps_dir = Path(__file__).parent.parent
if str(apps_dir) not in sys.path:
    sys.path.insert(0, str(apps_dir))

from app import AutoClaudeApp


def main() -> None:
    """Run the Auto Claude TUI application."""
    app = AutoClaudeApp()
    app.run()


if __name__ == "__main__":
    main()
