#!/usr/bin/env python3
"""Debug key event flow."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app import AutoClaudeApp
from textual.widgets import Button, Input


async def test_key_events():
    """Test where key events are going."""
    app = AutoClaudeApp()

    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause(0.5)

        print("=== Initial State ===")
        print(f"Active view: {app.active_view}")
        focused = app.focused
        print(f"Focused: {focused}")

        # Check all focusable widgets
        print("\n=== All focusable widgets ===")
        for widget in app.query("*"):
            if hasattr(widget, 'can_focus') and widget.can_focus:
                print(f"  - {widget.__class__.__name__}(id={widget.id})")

        # Navigate to Insights
        print("\n=== Navigating to Insights ===")
        await pilot.press('n')
        await pilot.pause(0.5)

        print(f"Active view: {app.active_view}")
        focused = app.focused
        print(f"Focused: {focused}")

        # Check focusable widgets after Insights loads
        print("\n=== Focusable widgets after Insights ===")
        for widget in app.query("*"):
            if hasattr(widget, 'can_focus') and widget.can_focus:
                print(f"  - {widget.__class__.__name__}(id={widget.id})")

        # Check if Insights screen has BINDINGS
        print("\n=== Checking Insights screen bindings ===")
        try:
            container = app.query_one("#view-container")
            if container.children:
                insights_widget = container.children[0]
                print(f"Insights widget: {insights_widget}")
                if hasattr(insights_widget, 'BINDINGS'):
                    print(f"BINDINGS: {insights_widget.BINDINGS}")
        except Exception as e:
            print(f"Error: {e}")

        # Try pressing 'd'
        print("\n=== Pressing 'd' for Roadmap ===")
        await pilot.press('d')
        await pilot.pause(0.5)
        print(f"Active view: {app.active_view}")

        if app.active_view == 'insights':
            print("❌ STUCK on insights!")

            # Check what has focus now
            focused = app.focused
            print(f"Current focus: {focused}")

            # Try to see if the key reached the app
            print("\nTrying programmatic switch...")
            app.action_switch_view('roadmap')
            await pilot.pause(0.5)
            print(f"Active view after programmatic: {app.active_view}")


if __name__ == "__main__":
    asyncio.run(test_key_events())
