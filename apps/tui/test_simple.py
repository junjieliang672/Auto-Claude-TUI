#!/usr/bin/env python3
"""Simple integration test to find button errors."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app import AutoClaudeApp


async def test_basic_navigation():
    """Test basic navigation without clicking buttons."""
    print("="*60)
    print("SIMPLE TUI TEST - Finding Errors")
    print("="*60)

    app = AutoClaudeApp()

    try:
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.pause(0.5)

            print("\n✅ App launched successfully")

            # Test keyboard shortcuts one by one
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
            }

            for key, name in shortcuts.items():
                try:
                    print(f"\nTrying shortcut '{key}' -> {name}...", end=" ")
                    await pilot.press(key)
                    await pilot.pause(0.2)
                    print("✅")
                except Exception as e:
                    print(f"❌ ERROR: {e}")
                    # Continue to next shortcut

            print("\n" + "="*60)
            print("Test completed - check errors above")
            print("="*60)

    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_basic_navigation())
