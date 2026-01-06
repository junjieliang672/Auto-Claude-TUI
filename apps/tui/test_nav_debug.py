#!/usr/bin/env python3
"""Debug navigation issue."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app import AutoClaudeApp


async def test_nav():
    """Test navigation step by step."""
    app = AutoClaudeApp()

    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause(0.5)

        print("Initial state:")
        print(f"  active_view: {app.active_view}")
        print(f"  Screen stack: {[s.id for s in app._screen_stack]}")

        # Press 'n' to go to Insights
        print("\nPressing 'n' for Insights...")
        await pilot.press('n')
        await pilot.pause(0.5)
        print(f"  active_view: {app.active_view}")
        print(f"  Screen stack: {[s.id for s in app._screen_stack]}")

        focused = app.focused
        print(f"  Focused widget: {focused}")

        # Try pressing 'd' for Roadmap
        print("\nPressing 'd' for Roadmap...")
        await pilot.press('d')
        await pilot.pause(0.5)
        print(f"  active_view: {app.active_view}")
        print(f"  Screen stack: {[s.id for s in app._screen_stack]}")

        # Try calling action directly
        print("\nCalling action_switch_view('roadmap') directly...")
        app.action_switch_view('roadmap')
        await pilot.pause(0.5)
        print(f"  active_view: {app.active_view}")


if __name__ == "__main__":
    asyncio.run(test_nav())
