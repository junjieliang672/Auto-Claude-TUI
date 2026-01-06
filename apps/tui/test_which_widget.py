#!/usr/bin/env python3
"""Find which widget is consuming keys."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app import AutoClaudeApp


async def test_which_widget():
    """Test which widget consumes the 'd' key."""
    app = AutoClaudeApp()

    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause(0.5)

        # Navigate to Insights
        print("Navigating to Insights...")
        await pilot.press('n')
        await pilot.pause(0.5)

        print(f"Active view: {app.active_view}")
        focused = app.focused
        print(f"Focused widget: {focused}")
        print(f"  ID: {focused.id if focused else 'None'}")
        print(f"  Class: {focused.__class__.__name__ if focused else 'None'}")

        # Check if this widget has key bindings
        if focused and hasattr(focused, 'BINDINGS'):
            print(f"  BINDINGS: {focused.BINDINGS}")

        # Check if the widget is disabled
        if focused and hasattr(focused, 'disabled'):
            print(f"  Disabled: {focused.disabled}")

        # Try setting focus to None (app level)
        print("\nRemoving focus from all widgets...")
        app.set_focus(None)
        await pilot.pause(0.2)

        focused = app.focused
        print(f"Focused after set_focus(None): {focused}")

        # Now try pressing 'd'
        print("\nPressing 'd' after removing focus...")
        await pilot.press('d')
        await pilot.pause(0.5)
        print(f"Active view: {app.active_view}")

        if app.active_view == 'roadmap':
            print("✅ SUCCESS! Navigation worked when no widget had focus!")
        else:
            print("❌ Still stuck")


if __name__ == "__main__":
    asyncio.run(test_which_widget())
