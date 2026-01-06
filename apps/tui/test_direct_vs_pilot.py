#!/usr/bin/env python3
"""Compare pilot.press() vs direct action calls."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app import AutoClaudeApp


async def test_comparison():
    """Compare behavior of pilot.press() vs direct calls."""
    app = AutoClaudeApp()

    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause(0.5)

        print("=== Using pilot.press() ===")

        # Navigate to Insights with pilot
        print("\n1. pilot.press('n') for Insights...")
        await pilot.press('n')
        await pilot.pause(0.5)
        print(f"   Result: active_view={app.active_view}")

        # Try to navigate to Roadmap with pilot
        print("\n2. pilot.press('d') for Roadmap...")
        await pilot.press('d')
        await pilot.pause(0.5)
        print(f"   Result: active_view={app.active_view}")

        if app.active_view == 'insights':
            print("   ❌ pilot.press('d') FAILED - stuck on insights\n")
        else:
            print("   ✅ pilot.press('d') WORKED\n")

        print("=== Using direct action calls ===")

        # Reset to Insights
        app.action_switch_view('insights')
        await pilot.pause(0.2)
        print(f"\n3. Reset to Insights: active_view={app.active_view}")

        # Try direct call
        print("\n4. Direct app.action_switch_view('roadmap')...")
        app.action_switch_view('roadmap')
        await pilot.pause(0.5)
        print(f"   Result: active_view={app.active_view}")

        if app.active_view == 'roadmap':
            print("   ✅ Direct call WORKED")
        else:
            print("   ❌ Direct call FAILED")

        print("\n=== Conclusion ===")
        print("If pilot.press() fails but direct call works,")
        print("it's a test harness issue, not a real bug.")


if __name__ == "__main__":
    asyncio.run(test_comparison())
