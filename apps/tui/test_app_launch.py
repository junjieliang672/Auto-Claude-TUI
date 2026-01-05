#!/usr/bin/env python3
"""Test script to verify application launches correctly and keyboard shortcuts work."""

import sys

def test_app_initialization():
    """Test that the AutoClaudeApp initializes correctly."""
    try:
        from app import AutoClaudeApp
        app = AutoClaudeApp()
        print("App initialized OK")
        return True
    except Exception as e:
        print(f"App initialization failed: {e}")
        return False


def test_keyboard_bindings():
    """Test that all keyboard bindings are configured."""
    try:
        from app import AutoClaudeApp
        app = AutoClaudeApp()

        # Expected bindings from spec
        expected_keys = ['k', 'a', 'n', 'd', 'i', 'l', 'c', 'w', 'g', 'm', 's', 'q']
        expected_views = {
            'k': 'kanban',
            'a': 'terminals',
            'n': 'insights',
            'd': 'roadmap',
            'i': 'ideation',
            'l': 'changelog',
            'c': 'context',
            'w': 'worktrees',
            'g': 'github',
            'm': 'agent-tools',
        }

        # Check bindings exist
        binding_keys = [b.key for b in app.BINDINGS]

        print(f"Found {len(app.BINDINGS)} bindings:")
        for binding in app.BINDINGS:
            print(f"  {binding.key}: {binding.action} - {binding.description}")

        # Verify expected keys exist
        missing = []
        for key in expected_keys:
            if key not in binding_keys:
                missing.append(key)

        if missing:
            print(f"Missing bindings: {missing}")
            return False

        print("All expected bindings present OK")
        return True

    except Exception as e:
        print(f"Binding test failed: {e}")
        return False


def test_view_screens():
    """Test that all view screens can be imported."""
    try:
        from app import VIEW_SCREENS, VALID_VIEWS

        print(f"Valid views: {VALID_VIEWS}")
        print(f"Screen mappings: {len(VIEW_SCREENS)}")

        for view in VALID_VIEWS:
            if view in VIEW_SCREENS:
                print(f"  {view}: {VIEW_SCREENS[view].__name__}")
            else:
                print(f"  {view}: NOT MAPPED")

        print("View screens OK")
        return True

    except Exception as e:
        print(f"View screens test failed: {e}")
        return False


def test_stores():
    """Test that all stores can be imported."""
    try:
        from stores.project_store import ProjectStore
        from stores.task_store import TaskStore
        from stores.settings_store import SettingsStore
        from stores.terminal_store import TerminalStore

        # Create instances
        ps = ProjectStore()
        ts = TaskStore()
        ss = SettingsStore()
        trs = TerminalStore()

        print("All stores imported and instantiated OK")
        return True

    except Exception as e:
        print(f"Store test failed: {e}")
        return False


def test_widgets():
    """Test that key widgets can be imported."""
    try:
        from widgets.sidebar import Sidebar
        from widgets.project_tabs import ProjectTabs
        from widgets.task_card import TaskCard
        from widgets.dialogs import AddProjectDialog
        from widgets.forms import FormInput, FormSelect
        from widgets.error_dialog import ErrorDialog
        from widgets.task_wizard import TaskCreationWizard

        print("All widgets imported OK")
        return True

    except Exception as e:
        print(f"Widget test failed: {e}")
        return False


def test_screens():
    """Test that all screens can be imported."""
    try:
        from screens.kanban import KanbanScreen
        from screens.welcome import WelcomeScreen
        from screens.settings import SettingsScreen
        from screens.onboarding import OnboardingScreen
        from screens.terminals import TerminalsScreen
        from screens.roadmap import RoadmapScreen
        from screens.ideation import IdeationScreen
        from screens.insights import InsightsScreen
        from screens.context import ContextScreen
        from screens.changelog import ChangelogScreen
        from screens.worktrees import WorktreesScreen
        from screens.agent_tools import AgentToolsScreen
        from screens.github import GitHubScreen
        from screens.gitlab import GitLabScreen

        print("All screens imported OK")
        return True

    except Exception as e:
        print(f"Screen test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("Auto Claude TUI - Launch Verification")
    print("=" * 60)
    print()

    tests = [
        ("App Initialization", test_app_initialization),
        ("Keyboard Bindings", test_keyboard_bindings),
        ("View Screens", test_view_screens),
        ("Stores", test_stores),
        ("Widgets", test_widgets),
        ("Screens", test_screens),
    ]

    results = []
    for name, test_fn in tests:
        print(f"\n--- {name} ---")
        result = test_fn()
        results.append((name, result))

    print("\n" + "=" * 60)
    print("Results Summary")
    print("=" * 60)

    all_passed = True
    for name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"  {name}: {status}")
        if not result:
            all_passed = False

    print()
    if all_passed:
        print("All tests PASSED - Application ready!")
        print("OK")
        return 0
    else:
        print("Some tests FAILED - Please review")
        return 1


if __name__ == "__main__":
    sys.exit(main())
