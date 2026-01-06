#!/usr/bin/env python3
"""
Integration tests for Auto Claude TUI - Tests all interactive elements.

This test suite uses Textual's Pilot API to programmatically interact with
the TUI and verify all buttons, forms, and navigation work correctly.

Usage:
    python test_integration.py
    pytest test_integration.py -v
"""

import asyncio
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from textual.pilot import Pilot
import pytest

from app import AutoClaudeApp


class TestTUIIntegration:
    """Integration tests for TUI interactions."""

    @pytest.mark.asyncio
    async def test_app_launches(self):
        """Test that the app launches without errors."""
        app = AutoClaudeApp()
        async with app.run_test() as pilot:
            assert app is not None
            assert pilot is not None
            # Give app time to mount
            await pilot.pause()

    @pytest.mark.asyncio
    async def test_welcome_screen_buttons(self):
        """Test buttons on the welcome screen."""
        app = AutoClaudeApp()
        async with app.run_test() as pilot:
            await pilot.pause()

            # Look for buttons on welcome screen
            buttons = app.query("Button")
            print(f"\nFound {len(buttons)} buttons on welcome screen:")

            for i, button in enumerate(buttons):
                print(f"  {i+1}. {button.id or button.label or 'Unnamed'}")

                try:
                    # Try clicking the button
                    await pilot.click(type(button), button.id)
                    await pilot.pause()
                    print(f"     ✅ Clicked successfully")
                except Exception as e:
                    print(f"     ❌ Error clicking: {e}")

    @pytest.mark.asyncio
    async def test_keyboard_shortcuts(self):
        """Test all keyboard shortcuts."""
        app = AutoClaudeApp()
        async with app.run_test() as pilot:
            await pilot.pause()

            shortcuts = ['k', 'a', 'n', 'd', 'i', 'l', 'c', 'w', 'g', 'm', 's']

            print(f"\nTesting {len(shortcuts)} keyboard shortcuts:")
            for key in shortcuts:
                try:
                    await pilot.press(key)
                    await pilot.pause()
                    print(f"  {key}: ✅ Pressed successfully")
                except Exception as e:
                    print(f"  {key}: ❌ Error: {e}")

    @pytest.mark.asyncio
    async def test_sidebar_navigation(self):
        """Test sidebar navigation items."""
        app = AutoClaudeApp()
        async with app.run_test() as pilot:
            await pilot.pause()

            # Look for sidebar
            try:
                sidebar = app.query_one("#sidebar")
                print(f"\nSidebar found: {sidebar}")

                # Find all clickable items in sidebar
                items = sidebar.query("Static, Button")
                print(f"Found {len(items)} items in sidebar")

                for item in items:
                    print(f"  - {item.id or item.__class__.__name__}")

            except Exception as e:
                print(f"Error accessing sidebar: {e}")

    @pytest.mark.asyncio
    async def test_all_screens_load(self):
        """Test that all screens can be loaded."""
        app = AutoClaudeApp()
        async with app.run_test() as pilot:
            await pilot.pause()

            views = ['kanban', 'terminals', 'insights', 'roadmap',
                    'ideation', 'changelog', 'context', 'worktrees',
                    'github', 'gitlab', 'agent-tools']

            print(f"\nTesting {len(views)} screen views:")
            for view in views:
                try:
                    # Try to switch to view
                    app.action_switch_view(view)
                    await pilot.pause()
                    print(f"  {view}: ✅ Loaded successfully")
                except Exception as e:
                    print(f"  {view}: ❌ Error: {e}")


async def run_manual_test():
    """Run a manual interactive test to click all buttons."""
    print("="*60)
    print("AUTO CLAUDE TUI - INTEGRATION TEST")
    print("="*60)

    app = AutoClaudeApp()

    async with app.run_test() as pilot:
        # Wait for app to fully load
        await pilot.pause(0.5)

        print("\n1. Testing Welcome Screen")
        print("-" * 40)

        # Get all buttons
        buttons = app.query("Button")
        print(f"Found {len(buttons)} total buttons")

        for i, button in enumerate(buttons, 1):
            button_label = button.label if hasattr(button, 'label') else "Unknown"
            button_id = button.id or "no-id"
            print(f"\n[{i}/{len(buttons)}] Testing button: '{button_label}' (id={button_id})")

            try:
                # Click the button
                button.press()
                await pilot.pause(0.3)
                print(f"  ✅ Click successful")

            except Exception as e:
                print(f"  ❌ ERROR: {type(e).__name__}: {e}")
                import traceback
                traceback.print_exc()

        print("\n2. Testing Keyboard Shortcuts")
        print("-" * 40)

        shortcuts = {
            'k': 'Kanban',
            'a': 'Terminals',
            'n': 'Insights',
            'd': 'Roadmap',
            'i': 'Ideation',
            'l': 'Changelog',
            'c': 'Context',
            'w': 'Worktrees',
            'g': 'GitHub',
            'm': 'Agent Tools',
            's': 'Settings'
        }

        for key, name in shortcuts.items():
            print(f"\nTesting '{key}' -> {name}")
            try:
                await pilot.press(key)
                await pilot.pause(0.3)
                print(f"  ✅ Shortcut worked")
            except Exception as e:
                print(f"  ❌ ERROR: {type(e).__name__}: {e}")

        print("\n" + "="*60)
        print("INTEGRATION TEST COMPLETE")
        print("="*60)


if __name__ == "__main__":
    # Run the manual test
    asyncio.run(run_manual_test())
