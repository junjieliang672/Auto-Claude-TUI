#!/usr/bin/env python3
"""Simple app launch test."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app import AutoClaudeApp


async def test_launch():
    """Test app launches without errors."""
    print("Testing app launch...")

    app = AutoClaudeApp()

    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause(1)

        print(f"✅ App launched successfully!")
        print(f"   Active view: {app.active_view}")

        # Try switching views one by one
        views = ['kanban', 'terminals', 'insights', 'roadmap']

        for view in views:
            print(f"\nSwitching to {view}...")
            app.action_switch_view(view)
            await pilot.pause(0.5)
            print(f"   Current view: {app.active_view}")

            if app.active_view != view:
                print(f"   ❌ ERROR: Expected {view} but got {app.active_view}")
            else:
                print(f"   ✅ Success")


if __name__ == "__main__":
    asyncio.run(test_launch())
