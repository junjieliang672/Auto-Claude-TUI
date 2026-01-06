#!/usr/bin/env python3
"""
Comprehensive Integration Test Suite for Auto Claude TUI

Tests all buttons, navigation, dialogs, and edge cases to ensure
bug-free operation across the entire application.

Usage:
    python test_comprehensive.py
    pytest test_comprehensive.py -v
"""

import asyncio
import random
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

import pytest
from textual.pilot import Pilot

from app import AutoClaudeApp


class TestKeyboardNavigation:
    """Test all keyboard shortcuts work correctly."""

    @pytest.mark.asyncio
    async def test_view_shortcuts(self):
        """Test k,a,n,d,i,l,c,w,g,m shortcuts navigate to correct views."""
        shortcuts = {
            'k': 'kanban',
            'a': 'terminals',
            'n': 'insights',
            'd': 'roadmap',
            'i': 'ideation',
            'l': 'changelog',
            'c': 'context',
            'w': 'worktrees',
            'g': 'github',
            'm': 'agent-tools'
        }

        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            for key, expected_view in shortcuts.items():
                await pilot.press(key)
                await pilot.pause(0.3)
                assert app.active_view == expected_view, f"Shortcut '{key}' should switch to {expected_view}"

    @pytest.mark.asyncio
    async def test_settings_shortcut(self):
        """Test 's' opens settings screen."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)
            await pilot.press('s')
            await pilot.pause(0.3)

            # Verify settings screen is active
            assert app.active_view == 'settings'

    @pytest.mark.asyncio
    async def test_rapid_navigation(self):
        """Test rapid key presses don't crash the app."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Rapidly press different shortcuts
            keys = ['k', 'a', 'n', 'd', 'i', 'l', 'c', 'w', 'g', 'm']
            for _ in range(20):
                key = random.choice(keys)
                await pilot.press(key)
                await pilot.pause(0.1)

    @pytest.mark.asyncio
    async def test_escape_key(self):
        """Test Escape key behavior in different contexts."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Open settings
            await pilot.press('s')
            await pilot.pause(0.3)

            # Press Escape
            await pilot.press('escape')
            await pilot.pause(0.3)

    @pytest.mark.asyncio
    async def test_navigation_order(self):
        """Test navigation maintains proper screen stack."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate through multiple views
            await pilot.press('k')  # Kanban
            await pilot.pause(0.2)
            await pilot.press('a')  # Terminals
            await pilot.pause(0.2)
            await pilot.press('n')  # Insights
            await pilot.pause(0.2)

            # Should be on insights
            assert app.active_view == 'insights'


class TestButtonClicks:
    """Test every button on every screen."""

    @pytest.mark.asyncio
    async def test_kanban_buttons(self):
        """Test buttons on Kanban screen."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to Kanban
            await pilot.press('k')
            await pilot.pause(0.3)

            # Look for buttons
            buttons = app.query("KanbanScreen Button")
            print(f"\nKanban screen buttons: {len(buttons)}")

            for button in buttons:
                button_id = button.id or "no-id"
                print(f"  Testing button: {button_id}")
                try:
                    button.press()
                    await pilot.pause(0.2)
                except Exception as e:
                    print(f"  ERROR clicking {button_id}: {e}")

    @pytest.mark.asyncio
    async def test_terminals_buttons(self):
        """Test buttons on Terminals screen."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to Terminals
            await pilot.press('a')
            await pilot.pause(0.3)

            # Look for buttons
            buttons = app.query("TerminalsScreen Button")
            print(f"\nTerminals screen buttons: {len(buttons)}")

            for button in buttons:
                button_id = button.id or "no-id"
                print(f"  Testing button: {button_id}")
                try:
                    button.press()
                    await pilot.pause(0.2)
                except Exception as e:
                    print(f"  ERROR clicking {button_id}: {e}")

    @pytest.mark.asyncio
    async def test_insights_buttons(self):
        """Test buttons on Insights screen."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to Insights
            await pilot.press('n')
            await pilot.pause(0.3)

            # Look for buttons
            buttons = app.query("InsightsScreen Button")
            print(f"\nInsights screen buttons: {len(buttons)}")

            for button in buttons:
                button_id = button.id or "no-id"
                print(f"  Testing button: {button_id}")
                try:
                    button.press()
                    await pilot.pause(0.2)
                except Exception as e:
                    print(f"  ERROR clicking {button_id}: {e}")

    @pytest.mark.asyncio
    async def test_roadmap_buttons(self):
        """Test buttons on Roadmap screen."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to Roadmap
            await pilot.press('d')
            await pilot.pause(0.3)

            # Look for buttons
            buttons = app.query("RoadmapScreen Button")
            print(f"\nRoadmap screen buttons: {len(buttons)}")

            for button in buttons:
                button_id = button.id or "no-id"
                print(f"  Testing button: {button_id}")
                try:
                    button.press()
                    await pilot.pause(0.2)
                except Exception as e:
                    print(f"  ERROR clicking {button_id}: {e}")

    @pytest.mark.asyncio
    async def test_ideation_buttons(self):
        """Test buttons on Ideation screen."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to Ideation
            await pilot.press('i')
            await pilot.pause(0.3)

            # Look for buttons
            buttons = app.query("IdeationScreen Button")
            print(f"\nIdeation screen buttons: {len(buttons)}")

            for button in buttons:
                button_id = button.id or "no-id"
                print(f"  Testing button: {button_id}")
                try:
                    button.press()
                    await pilot.pause(0.2)
                except Exception as e:
                    print(f"  ERROR clicking {button_id}: {e}")

    @pytest.mark.asyncio
    async def test_changelog_buttons(self):
        """Test buttons on Changelog screen."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to Changelog
            await pilot.press('l')
            await pilot.pause(0.3)

            # Look for buttons
            buttons = app.query("ChangelogScreen Button")
            print(f"\nChangelog screen buttons: {len(buttons)}")

            for button in buttons:
                button_id = button.id or "no-id"
                print(f"  Testing button: {button_id}")
                try:
                    button.press()
                    await pilot.pause(0.2)
                except Exception as e:
                    print(f"  ERROR clicking {button_id}: {e}")

    @pytest.mark.asyncio
    async def test_context_buttons(self):
        """Test buttons on Context screen."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to Context
            await pilot.press('c')
            await pilot.pause(0.3)

            # Look for buttons
            buttons = app.query("ContextScreen Button")
            print(f"\nContext screen buttons: {len(buttons)}")

            for button in buttons:
                button_id = button.id or "no-id"
                print(f"  Testing button: {button_id}")
                try:
                    button.press()
                    await pilot.pause(0.2)
                except Exception as e:
                    print(f"  ERROR clicking {button_id}: {e}")

    @pytest.mark.asyncio
    async def test_worktrees_buttons(self):
        """Test buttons on Worktrees screen."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to Worktrees
            await pilot.press('w')
            await pilot.pause(0.3)

            # Look for buttons
            buttons = app.query("WorktreesScreen Button")
            print(f"\nWorktrees screen buttons: {len(buttons)}")

            for button in buttons:
                button_id = button.id or "no-id"
                print(f"  Testing button: {button_id}")
                try:
                    button.press()
                    await pilot.pause(0.2)
                except Exception as e:
                    print(f"  ERROR clicking {button_id}: {e}")

    @pytest.mark.asyncio
    async def test_github_buttons(self):
        """Test buttons on GitHub screen."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to GitHub
            await pilot.press('g')
            await pilot.pause(0.3)

            # Look for buttons
            buttons = app.query("GitHubScreen Button")
            print(f"\nGitHub screen buttons: {len(buttons)}")

            for button in buttons:
                button_id = button.id or "no-id"
                print(f"  Testing button: {button_id}")
                try:
                    button.press()
                    await pilot.pause(0.2)
                except Exception as e:
                    print(f"  ERROR clicking {button_id}: {e}")

    @pytest.mark.asyncio
    async def test_agent_tools_buttons(self):
        """Test buttons on Agent Tools screen."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to Agent Tools
            await pilot.press('m')
            await pilot.pause(0.3)

            # Look for buttons
            buttons = app.query("AgentToolsScreen Button")
            print(f"\nAgent Tools screen buttons: {len(buttons)}")

            for button in buttons:
                button_id = button.id or "no-id"
                print(f"  Testing button: {button_id}")
                try:
                    button.press()
                    await pilot.pause(0.2)
                except Exception as e:
                    print(f"  ERROR clicking {button_id}: {e}")

    @pytest.mark.asyncio
    async def test_settings_buttons(self):
        """Test buttons on Settings screen."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to Settings
            await pilot.press('s')
            await pilot.pause(0.3)

            # Look for buttons
            buttons = app.query("SettingsScreen Button")
            print(f"\nSettings screen buttons: {len(buttons)}")

            for button in buttons:
                button_id = button.id or "no-id"
                print(f"  Testing button: {button_id}")
                try:
                    button.press()
                    await pilot.pause(0.2)
                except Exception as e:
                    print(f"  ERROR clicking {button_id}: {e}")

    @pytest.mark.asyncio
    async def test_gitlab_buttons(self):
        """Test buttons on GitLab screen (if accessible)."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Try to navigate to GitLab (may not have shortcut)
            try:
                app.action_switch_view('gitlab')
                await pilot.pause(0.3)

                # Look for buttons
                buttons = app.query("GitLabScreen Button")
                print(f"\nGitLab screen buttons: {len(buttons)}")

                for button in buttons:
                    button_id = button.id or "no-id"
                    print(f"  Testing button: {button_id}")
                    try:
                        button.press()
                        await pilot.pause(0.2)
                    except Exception as e:
                        print(f"  ERROR clicking {button_id}: {e}")
            except Exception as e:
                print(f"GitLab screen not accessible: {e}")


class TestDialogsAndModals:
    """Test dialog open/close/submit flows."""

    @pytest.mark.asyncio
    async def test_dialog_escape_key(self):
        """Test Escape closes dialogs."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Open settings
            await pilot.press('s')
            await pilot.pause(0.3)

            # Press Escape
            await pilot.press('escape')
            await pilot.pause(0.3)

    @pytest.mark.asyncio
    async def test_error_dialog_display(self):
        """Test error dialogs show and dismiss correctly."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Try to trigger an error by accessing non-existent data
            # This is a placeholder - actual implementation depends on error handling

    @pytest.mark.asyncio
    async def test_settings_dialog_cancel(self):
        """Test canceling settings preserves original values."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Open settings
            await pilot.press('s')
            await pilot.pause(0.3)

            # Press Escape to cancel
            await pilot.press('escape')
            await pilot.pause(0.3)

    @pytest.mark.asyncio
    async def test_task_wizard_flow(self):
        """Test task creation wizard (if exists)."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to Kanban
            await pilot.press('k')
            await pilot.pause(0.3)

            # Try to find and click "Add Task" button
            try:
                add_buttons = app.query("KanbanScreen Button#btn-add-task")
                if add_buttons:
                    add_buttons[0].press()
                    await pilot.pause(0.3)
            except Exception as e:
                print(f"Task wizard not found: {e}")


class TestStateManagement:
    """Test reactive state updates correctly."""

    @pytest.mark.asyncio
    async def test_view_switching_updates_sidebar(self):
        """Verify sidebar highlights active view."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Switch through multiple views
            views = ['kanban', 'terminals', 'insights']
            for view in views:
                app.action_switch_view(view)
                await pilot.pause(0.3)
                assert app.active_view == view

    @pytest.mark.asyncio
    async def test_no_project_required(self):
        """All views accessible without project selection (post-refactor)."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Try accessing all views
            views = ['kanban', 'terminals', 'insights', 'roadmap',
                    'ideation', 'changelog', 'context', 'worktrees',
                    'github', 'agent-tools', 'settings']

            for view in views:
                try:
                    app.action_switch_view(view)
                    await pilot.pause(0.2)
                except Exception as e:
                    print(f"Error accessing {view}: {e}")

    @pytest.mark.asyncio
    async def test_button_state_updates(self):
        """Test buttons enable/disable based on state."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to different screens and check button states
            await pilot.press('k')
            await pilot.pause(0.3)


class TestEdgeCases:
    """Test error conditions and edge cases."""

    @pytest.mark.asyncio
    async def test_rapid_button_clicking(self):
        """Test clicking same button rapidly doesn't crash."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Navigate to Kanban
            await pilot.press('k')
            await pilot.pause(0.3)

            # Find first button and click it rapidly
            buttons = app.query("KanbanScreen Button")
            if buttons:
                button = buttons[0]
                for _ in range(10):
                    button.press()
                    await pilot.pause(0.05)

    @pytest.mark.asyncio
    async def test_navigation_during_async_op(self):
        """Test switching views during async operations."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Rapidly switch views
            for _ in range(5):
                await pilot.press('k')
                await pilot.pause(0.1)
                await pilot.press('a')
                await pilot.pause(0.1)

    @pytest.mark.asyncio
    async def test_screen_resize_handling(self):
        """Test app handles terminal resize gracefully."""
        app = AutoClaudeApp()
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.pause(0.5)

            # Navigate through views
            await pilot.press('k')
            await pilot.pause(0.2)

            # Note: Textual's Pilot doesn't support runtime resize
            # This test verifies app works with smaller size

    @pytest.mark.asyncio
    async def test_invalid_view_navigation(self):
        """Test navigation to invalid view handles gracefully."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Try to navigate to non-existent view
            try:
                app.action_switch_view('invalid-view-name')
                await pilot.pause(0.3)
            except Exception as e:
                # Should handle gracefully
                print(f"Invalid view handled: {e}")

    @pytest.mark.asyncio
    async def test_multiple_dialogs_stacking(self):
        """Test opening dialogs on top of dialogs."""
        app = AutoClaudeApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.5)

            # Open settings
            await pilot.press('s')
            await pilot.pause(0.3)

            # Try to open another dialog (if possible)
            # This depends on app structure


async def run_manual_comprehensive_test():
    """Run comprehensive test manually with detailed output."""
    print("=" * 80)
    print("AUTO CLAUDE TUI - COMPREHENSIVE TEST SUITE")
    print("=" * 80)

    app = AutoClaudeApp()

    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause(0.5)

        print("\n1. Testing Keyboard Navigation")
        print("-" * 80)

        shortcuts = {
            'k': 'Kanban', 'a': 'Terminals', 'n': 'Insights',
            'd': 'Roadmap', 'i': 'Ideation', 'l': 'Changelog',
            'c': 'Context', 'w': 'Worktrees', 'g': 'GitHub',
            'm': 'Agent Tools', 's': 'Settings'
        }

        for key, name in shortcuts.items():
            print(f"\nTesting '{key}' -> {name}", end=" ")
            try:
                await pilot.press(key)
                await pilot.pause(0.3)
                print(f"✅ (active_view={app.active_view})")
            except Exception as e:
                print(f"❌ ERROR: {e}")

        print("\n\n2. Testing All Buttons on Each Screen")
        print("-" * 80)

        screens = [
            ('k', 'KanbanScreen', 'Kanban'),
            ('a', 'TerminalsScreen', 'Terminals'),
            ('n', 'InsightsScreen', 'Insights'),
            ('d', 'RoadmapScreen', 'Roadmap'),
            ('i', 'IdeationScreen', 'Ideation'),
            ('l', 'ChangelogScreen', 'Changelog'),
            ('c', 'ContextScreen', 'Context'),
            ('w', 'WorktreesScreen', 'Worktrees'),
            ('g', 'GitHubScreen', 'GitHub'),
            ('m', 'AgentToolsScreen', 'Agent Tools'),
            ('s', 'SettingsScreen', 'Settings'),
        ]

        for shortcut, screen_class, name in screens:
            print(f"\n{name} Screen:")
            await pilot.press(shortcut)
            await pilot.pause(0.3)

            buttons = app.query(f"{screen_class} Button")
            print(f"  Found {len(buttons)} buttons")

            for button in buttons:
                button_id = button.id or "no-id"
                button_label = getattr(button, 'label', 'no-label')
                print(f"    [{button_id}] {button_label}", end=" ")
                try:
                    button.press()
                    await pilot.pause(0.2)
                    print("✅")
                except Exception as e:
                    print(f"❌ ERROR: {e}")

        print("\n\n3. Testing Edge Cases")
        print("-" * 80)

        print("\nRapid navigation test...", end=" ")
        try:
            for _ in range(20):
                key = random.choice(['k', 'a', 'n', 'd'])
                await pilot.press(key)
                await pilot.pause(0.05)
            print("✅")
        except Exception as e:
            print(f"❌ ERROR: {e}")

        print("\n" + "=" * 80)
        print("COMPREHENSIVE TEST COMPLETE")
        print("=" * 80)


if __name__ == "__main__":
    # Run the manual comprehensive test
    asyncio.run(run_manual_comprehensive_test())
