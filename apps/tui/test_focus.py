#!/usr/bin/env python3
"""Debug focus issue."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app import AutoClaudeApp


async def test_focus():
    """Test focus after navigation."""
    app = AutoClaudeApp()

    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause(0.5)

        print("After initial mount:")
        print(f"  Focused: {app.focused}")

        # Press 'n' for Insights
        print("\nNavigating to Insights (pressing 'n')...")
        await pilot.press('n')
        await pilot.pause(0.5)

        print(f"  Active view: {app.active_view}")
        print(f"  Focused: {app.focused}")
        if app.focused:
            print(f"    - ID: {app.focused.id}")
            print(f"    - Class: {app.focused.__class__.__name__}")

        # Try to focus on the app
        print("\nTrying to focus app...")
        app.focus()
        await pilot.pause(0.2)
        print(f"  Focused: {app.focused}")

        # Now try 'd'
        print("\nPressing 'd' for Roadmap...")
        await pilot.press('d')
        await pilot.pause(0.5)
        print(f"  Active view: {app.active_view}")


if __name__ == "__main__":
    asyncio.run(test_focus())
