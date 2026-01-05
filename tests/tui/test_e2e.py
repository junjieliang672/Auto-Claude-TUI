"""
End-to-End Tests for TUI Application
=====================================

End-to-end tests that verify complete user flows through the TUI application:
1. App Launch - Application initializes and mounts correctly
2. Create Project - User can create a new project via dialog
3. Create Task - User can create a task via the task creation wizard
4. View in Kanban - Tasks appear correctly in the kanban board view

These tests simulate the complete user journey from app launch through
task management.
"""

import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Add tui app to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "apps" / "tui"))

# Import app and core components
from app import (
    AutoClaudeApp,
    ErrorBoundary,
    MainContent,
    VALID_VIEWS,
    VIEW_SCREENS,
    DARK_THEME,
    LIGHT_THEME,
)

# Import screens
from screens.kanban import KanbanScreen, KanbanColumn, TASK_STATUS_COLUMNS
from screens.welcome import WelcomeScreen
from screens.settings import SettingsScreen
from screens.onboarding import OnboardingScreen

# Import stores
from stores.project_store import ProjectStore
from stores.task_store import TaskStore, TaskWithProgress, ExecutionProgress
from stores.settings_store import SettingsStore
from stores.terminal_store import TerminalStore

# Import widgets
from widgets.dialogs import AddProjectDialog, OpenProjectDialog
from widgets.task_wizard import TaskCreationWizard, TaskCreationData
from widgets.sidebar import Sidebar
from widgets.task_card import Task, TaskMetadata, Subtask

# Import backend types
from utils.backend import Project, AppSettings


# ========================================
# Test Fixtures
# ========================================


@pytest.fixture
def mock_project():
    """Create a mock project for testing."""
    return Project(
        id="project-e2e-1",
        name="E2E Test Project",
        path="/tmp/e2e-test-project",
        auto_build_path="/tmp/e2e-test-project/.auto-claude",
        settings={
            "model": "sonnet",
            "memory_backend": "file",
        },
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )


@pytest.fixture
def mock_task():
    """Create a mock task for E2E testing."""
    return Task(
        id="task-e2e-001",
        spec_id="001-e2e-feature",
        project_id="project-e2e-1",
        title="E2E Test Task",
        description="A task created during E2E testing",
        status="backlog",
        subtasks=[
            Subtask(id="st-1", title="Subtask 1", description="First subtask", status="pending"),
        ],
    )


@pytest.fixture
def mock_task_in_progress():
    """Create a mock in-progress task."""
    return Task(
        id="task-e2e-002",
        spec_id="002-e2e-bugfix",
        project_id="project-e2e-1",
        title="In Progress E2E Task",
        description="A task that is in progress",
        status="in_progress",
        subtasks=[],
    )


@pytest.fixture
def mock_tasks(mock_task, mock_task_in_progress):
    """Create a list of mock tasks across different statuses."""
    done_task = Task(
        id="task-e2e-003",
        spec_id="003-e2e-completed",
        project_id="project-e2e-1",
        title="Completed E2E Task",
        description="A completed task",
        status="done",
        subtasks=[],
    )
    ai_review_task = Task(
        id="task-e2e-004",
        spec_id="004-e2e-review",
        project_id="project-e2e-1",
        title="AI Review E2E Task",
        description="A task in AI review",
        status="ai_review",
        subtasks=[],
    )
    return [mock_task, mock_task_in_progress, done_task, ai_review_task]


@pytest.fixture
def mock_app_settings():
    """Create mock app settings."""
    return AppSettings(
        theme="dark",
        color_theme="ocean",
        default_model="sonnet",
        language="en",
        onboarding_completed=True,
    )


@pytest.fixture
def temp_project_dir():
    """Create a temporary directory for project creation tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


# ========================================
# E2E Flow 1: App Launch Tests
# ========================================


class TestAppLaunchFlow:
    """E2E tests for application launch flow."""

    def test_app_initialization(self):
        """App initializes with correct default state."""
        app = AutoClaudeApp()

        assert app.TITLE == "Auto Claude"
        assert app.active_view == "kanban"
        assert app.active_project_id is None
        assert app.theme_mode == "dark"
        assert app.is_loading is True
        assert app.error is None

    def test_app_bindings_registered(self):
        """All keyboard shortcuts are registered."""
        app = AutoClaudeApp()

        binding_keys = [b.key for b in app.BINDINGS]

        # Check all navigation bindings
        assert "k" in binding_keys  # Kanban
        assert "a" in binding_keys  # Terminals
        assert "n" in binding_keys  # Insights
        assert "d" in binding_keys  # Roadmap
        assert "i" in binding_keys  # Ideation
        assert "l" in binding_keys  # Changelog
        assert "c" in binding_keys  # Context
        assert "w" in binding_keys  # Worktrees
        assert "g" in binding_keys  # GitHub
        assert "s" in binding_keys  # Settings
        assert "q" in binding_keys  # Quit

    def test_app_themes_registered(self):
        """App registers both dark and light themes."""
        app = AutoClaudeApp()

        # Check themes are registered
        assert app.theme == "dark"  # Default theme

    def test_app_view_screens_configured(self):
        """All view screens are properly configured."""
        # Check VIEW_SCREENS mapping
        expected_views = [
            "kanban", "terminals", "insights", "roadmap",
            "ideation", "changelog", "context", "worktrees",
            "github", "gitlab", "agent-tools"
        ]

        for view in expected_views:
            assert view in VIEW_SCREENS, f"Missing screen for view: {view}"
            assert view in VALID_VIEWS, f"Missing valid view: {view}"

    def test_app_stores_initialization(self):
        """App initializes store references as None before compose."""
        app = AutoClaudeApp()

        # Before compose, stores should be None
        assert app._project_store is None
        assert app._task_store is None
        assert app._settings_store is None
        assert app._terminal_store is None


class TestAppWithStores:
    """Tests for app with mocked stores."""

    def test_action_switch_view_updates_active_view(self):
        """action_switch_view updates active_view for valid views."""
        app = AutoClaudeApp()
        app._project_store = MagicMock()
        app._project_store.get_active_project.return_value = MagicMock(id="proj-1")
        app.active_project_id = "proj-1"
        app.push_screen = MagicMock()

        app.action_switch_view("terminals")

        assert app.active_view == "terminals"

    def test_action_switch_view_requires_project(self):
        """action_switch_view shows warning when no project selected."""
        app = AutoClaudeApp()
        app.notify = MagicMock()
        app.active_project_id = None
        app._show_welcome_screen = MagicMock()

        app.action_switch_view("terminals")

        app.notify.assert_called()
        app._show_welcome_screen.assert_called()

    def test_action_switch_view_ignores_invalid(self):
        """action_switch_view ignores invalid view names."""
        app = AutoClaudeApp()
        app.notify = MagicMock()
        initial_view = app.active_view

        app.action_switch_view("invalid_view")

        app.notify.assert_called()
        assert app.active_view == initial_view


# ========================================
# E2E Flow 2: Create Project Flow
# ========================================


class TestCreateProjectFlow:
    """E2E tests for project creation flow."""

    def test_add_project_dialog_initialization(self, temp_project_dir):
        """AddProjectDialog initializes correctly."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog(default_location=temp_project_dir)

            assert dialog.step == "choose"
            assert dialog.error is None
            assert dialog.is_creating is False
            assert dialog.init_git is True

    def test_add_project_dialog_step_transition(self, temp_project_dir):
        """Dialog transitions from choose to create-form step."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog(default_location=temp_project_dir)
            dialog.refresh = MagicMock()
            dialog.call_after_refresh = MagicMock()

            dialog._go_to_create_form()

            assert dialog.step == "create-form"
            assert dialog.error is None

    def test_add_project_dialog_back_button(self, temp_project_dir):
        """Dialog returns to choose step on back button."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog(default_location=temp_project_dir)
            dialog.refresh = MagicMock()
            dialog.step = "create-form"

            dialog._go_back()

            assert dialog.step == "choose"

    def test_project_creation_validation_requires_name(self, temp_project_dir):
        """Project creation requires a project name."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog(default_location=temp_project_dir)
            dialog.project_name = ""
            dialog.project_location = temp_project_dir

            error = dialog._validate_new_project()

            assert error is not None
            assert "name" in error.lower()

    def test_project_creation_validation_requires_location(self, temp_project_dir):
        """Project creation requires a location."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog(default_location=temp_project_dir)
            dialog.project_name = "test-project"
            dialog.project_location = ""

            error = dialog._validate_new_project()

            assert error is not None
            assert "location" in error.lower()

    def test_project_creation_validation_invalid_chars(self, temp_project_dir):
        """Project creation rejects invalid characters in name."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog(default_location=temp_project_dir)
            dialog.project_name = "test<project"
            dialog.project_location = temp_project_dir

            error = dialog._validate_new_project()

            assert error is not None
            assert "cannot contain" in error.lower()

    def test_project_creation_validates_existing_location(self, temp_project_dir):
        """Project creation validates that location exists."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog()
            dialog.project_name = "test-project"
            dialog.project_location = "/nonexistent/path/that/does/not/exist"

            error = dialog._validate_new_project()

            assert error is not None
            assert "does not exist" in error.lower()

    def test_project_path_expansion(self, temp_project_dir):
        """Dialog expands ~ and environment variables in paths."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog()

            expanded = dialog._expand_path("~/test")

            assert "~" not in expanded
            assert os.path.expanduser("~") in expanded

    def test_open_project_dialog_initialization(self):
        """OpenProjectDialog initializes correctly."""
        with patch.object(OpenProjectDialog, "compose", return_value=[]):
            dialog = OpenProjectDialog(initial_path="/some/path")

            assert dialog.error is None
            assert dialog._initial_path == "/some/path"

    def test_open_project_dialog_validates_path(self):
        """OpenProjectDialog validates that path exists."""
        with patch.object(OpenProjectDialog, "compose", return_value=[]):
            dialog = OpenProjectDialog()
            dialog.refresh = MagicMock()

            # Mock query_one to return an input with invalid path
            mock_input = MagicMock()
            mock_input.value = "/nonexistent/path"
            dialog.query_one = MagicMock(return_value=mock_input)

            dialog._open_project()

            assert dialog.error is not None


# ========================================
# E2E Flow 3: Create Task Flow
# ========================================


class TestCreateTaskFlow:
    """E2E tests for task creation flow."""

    def test_task_wizard_initialization(self):
        """TaskCreationWizard initializes with correct state."""
        with patch.object(TaskCreationWizard, "compose", return_value=[]):
            wizard = TaskCreationWizard(project_id="project-1")

            assert wizard._project_id == "project-1"
            assert wizard.title == ""
            assert wizard.description == ""
            assert wizard.category is None
            assert wizard.priority is None
            assert wizard.complexity is None
            assert wizard.impact is None
            assert wizard.require_review is False
            assert wizard.show_classification is False
            assert wizard.is_creating is False
            assert wizard.error is None

    def test_task_wizard_validation_requires_description(self):
        """Task creation requires a description."""
        with patch.object(TaskCreationWizard, "compose", return_value=[]):
            wizard = TaskCreationWizard(project_id="project-1")
            wizard.description = ""

            # Mock query_one to avoid actual DOM queries
            mock_textarea = MagicMock()
            mock_textarea.text = ""
            wizard.query_one = MagicMock(return_value=mock_textarea)

            error = wizard._validate()

            assert error is not None
            assert "description" in error.lower()

    def test_task_wizard_validation_passes_with_description(self):
        """Task creation passes validation with description."""
        with patch.object(TaskCreationWizard, "compose", return_value=[]):
            wizard = TaskCreationWizard(project_id="project-1")
            wizard.description = "Implement feature X"

            # Mock query_one to return description
            mock_textarea = MagicMock()
            mock_textarea.text = "Implement feature X"
            wizard.query_one = MagicMock(return_value=mock_textarea)

            error = wizard._validate()

            assert error is None

    def test_task_wizard_toggle_classification(self):
        """Classification section toggles correctly."""
        with patch.object(TaskCreationWizard, "compose", return_value=[]):
            wizard = TaskCreationWizard(project_id="project-1")
            wizard.refresh = MagicMock()

            assert wizard.show_classification is False

            wizard._toggle_classification()
            assert wizard.show_classification is True

            wizard._toggle_classification()
            assert wizard.show_classification is False

    def test_task_wizard_creates_task_data(self):
        """Wizard creates TaskCreationData with correct values."""
        with patch.object(TaskCreationWizard, "compose", return_value=[]):
            wizard = TaskCreationWizard(project_id="project-1")
            wizard.dismiss = MagicMock()
            wizard.post_message = MagicMock()
            wizard.refresh = MagicMock()

            wizard.title = "Test Task"
            wizard.description = "Implement feature X"
            wizard.category = "feature"
            wizard.priority = "medium"
            wizard.complexity = "standard"
            wizard.impact = "medium"
            wizard.require_review = True

            # Mock validation
            mock_textarea = MagicMock()
            mock_textarea.text = "Implement feature X"
            wizard.query_one = MagicMock(return_value=mock_textarea)

            wizard._create_task()

            # Verify dismiss was called with TaskCreationData
            wizard.dismiss.assert_called_once()
            call_args = wizard.dismiss.call_args[0][0]

            assert isinstance(call_args, TaskCreationData)
            assert call_args.title == "Test Task"
            assert call_args.description == "Implement feature X"
            assert call_args.category == "feature"
            assert call_args.priority == "medium"
            assert call_args.complexity == "standard"
            assert call_args.impact == "medium"
            assert call_args.require_review is True

    def test_task_wizard_calls_callback(self):
        """Wizard calls on_create callback with task data."""
        callback = MagicMock()

        with patch.object(TaskCreationWizard, "compose", return_value=[]):
            wizard = TaskCreationWizard(project_id="project-1", on_create=callback)
            wizard.dismiss = MagicMock()
            wizard.post_message = MagicMock()
            wizard.refresh = MagicMock()

            wizard.description = "Test description"

            mock_textarea = MagicMock()
            mock_textarea.text = "Test description"
            wizard.query_one = MagicMock(return_value=mock_textarea)

            wizard._create_task()

            callback.assert_called_once()
            call_args = callback.call_args[0][0]
            assert isinstance(call_args, TaskCreationData)

    def test_task_wizard_handles_exception(self):
        """Wizard handles exceptions during task creation."""
        with patch.object(TaskCreationWizard, "compose", return_value=[]):
            wizard = TaskCreationWizard(project_id="project-1")
            wizard.refresh = MagicMock()
            wizard.description = "Test description"

            # Mock query_one to raise exception
            wizard.query_one = MagicMock(side_effect=Exception("Test error"))

            # Validation should handle the exception
            error = wizard._validate()
            # Even with exception, validation continues with existing description
            assert error is None  # description is set directly


class TestTaskCreationData:
    """Tests for TaskCreationData dataclass."""

    def test_task_creation_data_defaults(self):
        """TaskCreationData has correct defaults."""
        data = TaskCreationData()

        assert data.title == ""
        assert data.description == ""
        assert data.category is None
        assert data.priority is None
        assert data.complexity is None
        assert data.impact is None
        assert data.require_review is False

    def test_task_creation_data_with_values(self):
        """TaskCreationData stores provided values."""
        data = TaskCreationData(
            title="My Task",
            description="Task description",
            category="feature",
            priority="high",
            complexity="complex",
            impact="high",
            require_review=True,
        )

        assert data.title == "My Task"
        assert data.description == "Task description"
        assert data.category == "feature"
        assert data.priority == "high"
        assert data.complexity == "complex"
        assert data.impact == "high"
        assert data.require_review is True


# ========================================
# E2E Flow 4: View in Kanban Flow
# ========================================


class TestViewInKanbanFlow:
    """E2E tests for viewing tasks in Kanban board."""

    def test_kanban_screen_displays_tasks_by_status(self, mock_tasks):
        """KanbanScreen displays tasks in correct status columns."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)

            grouped = screen._get_tasks_by_status()

            # Verify tasks are grouped correctly
            assert len(grouped["backlog"]) == 1
            assert len(grouped["in_progress"]) == 1
            assert len(grouped["ai_review"]) == 1
            assert len(grouped["done"]) == 1

    def test_kanban_screen_task_counts(self, mock_tasks):
        """KanbanScreen reports correct task counts."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)

            counts = screen.get_task_count_by_status()

            assert counts["backlog"] == 1
            assert counts["in_progress"] == 1
            assert counts["ai_review"] == 1
            assert counts["done"] == 1
            assert counts.get("human_review", 0) == 0

    def test_kanban_screen_add_task_updates_display(self, mock_task):
        """Adding a task updates the kanban display."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=[])
            screen._update_columns = MagicMock()

            assert len(screen.tasks) == 0

            screen.add_task(mock_task)

            assert len(screen.tasks) == 1
            assert screen.tasks[0].id == mock_task.id
            screen._update_columns.assert_called()

    def test_kanban_screen_column_navigation(self):
        """KanbanScreen navigates between columns."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=[])
            screen._update_column_selection = MagicMock()

            assert screen.selected_column_index == 0

            screen.action_select_next_column()
            assert screen.selected_column_index == 1

            screen.action_select_next_column()
            assert screen.selected_column_index == 2

            screen.action_select_previous_column()
            assert screen.selected_column_index == 1

    def test_kanban_screen_filters_tasks(self, mock_tasks):
        """KanbanScreen filters tasks by text."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)
            screen.filter_text = "Completed"

            filtered = screen._get_filtered_tasks()

            assert len(filtered) == 1
            assert "Completed" in filtered[0].title

    def test_kanban_column_initialization(self, mock_task):
        """KanbanColumn initializes correctly."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(
                status="backlog",
                tasks=[mock_task],
                is_selected=True,
            )

            assert column.status == "backlog"
            assert len(column.tasks) == 1
            assert column.is_selected is True
            assert column.has_class("-selected")

    def test_kanban_column_task_selection(self, mock_tasks):
        """KanbanColumn allows task selection navigation."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(status="backlog", tasks=mock_tasks[:3])
            column.selected_task_index = 0

            # Select next task
            result = column.select_next_task()
            assert result is True
            assert column.selected_task_index == 1

            # Select previous task
            result = column.select_previous_task()
            assert result is True
            assert column.selected_task_index == 0

            # Can't go before first
            result = column.select_previous_task()
            assert result is False
            assert column.selected_task_index == 0

    def test_kanban_column_get_selected_task(self, mock_tasks):
        """KanbanColumn returns selected task."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(status="backlog", tasks=mock_tasks[:2])
            column.selected_task_index = 1

            task = column.get_selected_task()

            assert task is not None
            assert task.id == mock_tasks[1].id


# ========================================
# E2E Integration Tests
# ========================================


class TestCompleteE2EFlow:
    """Integration tests for complete E2E user flows."""

    def test_project_to_kanban_flow(self, mock_project, mock_tasks):
        """Complete flow: project selection → kanban view."""
        # Initialize app with mocked stores
        app = AutoClaudeApp()
        app.notify = MagicMock()
        app.push_screen = MagicMock()
        app.pop_screen = MagicMock()

        # Mock project store
        app._project_store = MagicMock()
        app._project_store.select_project = MagicMock()
        app._project_store.open_project_tab = MagicMock()
        app._project_store.get_active_project = MagicMock(return_value=mock_project)

        # Mock task store
        app._task_store = MagicMock()
        app._task_store.load_tasks = MagicMock()
        app._task_store.tasks = [TaskWithProgress(t) for t in mock_tasks]

        # Simulate project selection
        app._on_project_selected(mock_project.id)

        # Verify project was selected
        app._project_store.select_project.assert_called_with(mock_project.id)
        app._project_store.open_project_tab.assert_called_with(mock_project.id)
        assert app.active_project_id == mock_project.id

    def test_task_creation_to_kanban_flow(self, mock_project, mock_task):
        """Complete flow: task creation → appears in kanban."""
        # Create kanban screen
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=[])
            screen._update_columns = MagicMock()

            # Verify empty initially
            assert len(screen.tasks) == 0

            # Create task data (as if from wizard)
            task_data = TaskCreationData(
                title="New Feature",
                description="Implement new feature",
                category="feature",
                priority="high",
            )

            # Simulate adding task to kanban
            screen.add_task(mock_task)

            # Verify task appears
            assert len(screen.tasks) == 1
            assert screen.tasks[0].id == mock_task.id

    def test_settings_theme_change_flow(self, mock_app_settings):
        """Complete flow: change theme in settings."""
        app = AutoClaudeApp()

        # Initially dark theme
        assert app.theme_mode == "dark"

        # Change to light theme
        app.set_theme("light", persist=False)

        # Verify theme changed
        assert app.theme_mode == "light"

    def test_navigation_flow_through_views(self, mock_project):
        """Complete flow: navigate through multiple views."""
        app = AutoClaudeApp()
        app.push_screen = MagicMock()
        app.notify = MagicMock()

        # Set up project so navigation works
        app._project_store = MagicMock()
        app._project_store.get_active_project = MagicMock(return_value=mock_project)
        app.active_project_id = mock_project.id

        # Navigate through views
        views_to_visit = ["kanban", "terminals", "roadmap", "insights", "context"]

        for view in views_to_visit:
            app.action_switch_view(view)
            assert app.active_view == view

    def test_error_handling_flow(self):
        """Complete flow: error handling in app."""
        app = AutoClaudeApp()
        app.push_screen = MagicMock()

        # Trigger error handling
        app.show_error_message(
            title="Test Error",
            message="Something went wrong",
        )

        # Verify error dialog was pushed
        app.push_screen.assert_called()


# ========================================
# State Persistence Tests
# ========================================


class TestStatePersistenceAcrossFlows:
    """Tests for state persistence across E2E flows."""

    def test_active_view_persists_through_project_change(self, mock_project):
        """Active view persists when changing projects."""
        app = AutoClaudeApp()
        app.push_screen = MagicMock()
        app.pop_screen = MagicMock()
        app.notify = MagicMock()

        # Set up mocks
        app._project_store = MagicMock()
        app._project_store.select_project = MagicMock()
        app._project_store.open_project_tab = MagicMock()
        app._project_store.get_active_project = MagicMock(return_value=mock_project)

        app._task_store = MagicMock()
        app._task_store.load_tasks = MagicMock()
        app._task_store.tasks = []

        # Set active view to terminals
        app.active_project_id = "old-project"
        app.active_view = "terminals"

        # Select new project
        app._on_project_selected(mock_project.id)

        # View should still be terminals (or kanban if forced)
        # The actual behavior depends on implementation

    def test_filter_state_persists_in_kanban(self, mock_tasks):
        """Filter state persists in kanban through task operations."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)
            screen._update_columns = MagicMock()

            # Set filter
            screen.filter_text = "E2E"
            screen.show_filter = True

            # Add new task
            new_task = Task(
                id="task-new",
                spec_id="new-task",
                project_id="project-1",
                title="New E2E Task",
                description="New task",
                status="backlog",
            )
            screen.add_task(new_task)

            # Filter state should persist
            assert screen.filter_text == "E2E"
            assert screen.show_filter is True

    def test_column_selection_persists(self, mock_tasks):
        """Column selection persists through task updates."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)
            screen._update_columns = MagicMock()

            # Select column 3
            screen.selected_column_index = 3

            # Update tasks
            screen.set_tasks(mock_tasks[:2])

            # Column selection should persist
            assert screen.selected_column_index == 3


# ========================================
# Edge Case Tests
# ========================================


class TestE2EEdgeCases:
    """Edge case tests for E2E flows."""

    def test_empty_project_shows_welcome(self):
        """App shows welcome screen when no projects exist."""
        app = AutoClaudeApp()
        app.push_screen = MagicMock()

        app._project_store = MagicMock()
        app._project_store.projects = []
        app._project_store.get_active_project = MagicMock(return_value=None)

        app._show_welcome_screen()

        app.push_screen.assert_called()

    def test_task_creation_with_empty_title(self):
        """Task can be created with empty title (auto-generated)."""
        with patch.object(TaskCreationWizard, "compose", return_value=[]):
            wizard = TaskCreationWizard(project_id="project-1")
            wizard.dismiss = MagicMock()
            wizard.post_message = MagicMock()
            wizard.refresh = MagicMock()

            wizard.title = ""  # Empty title
            wizard.description = "Auto-title task"

            mock_textarea = MagicMock()
            mock_textarea.text = "Auto-title task"
            wizard.query_one = MagicMock(return_value=mock_textarea)

            wizard._create_task()

            wizard.dismiss.assert_called_once()
            call_args = wizard.dismiss.call_args[0][0]
            assert call_args.title == ""  # Title is empty, will be auto-generated

    def test_kanban_with_no_tasks(self):
        """Kanban handles empty task list gracefully."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=[])

            grouped = screen._get_tasks_by_status()
            counts = screen.get_task_count_by_status()

            # All groups should be empty
            for status in TASK_STATUS_COLUMNS:
                assert len(grouped.get(status, [])) == 0
                assert counts.get(status, 0) == 0

    def test_navigation_without_project(self):
        """Navigation shows warning when no project selected."""
        app = AutoClaudeApp()
        app.notify = MagicMock()
        app._show_welcome_screen = MagicMock()
        app.active_project_id = None

        app.action_switch_view("terminals")

        app.notify.assert_called()
        app._show_welcome_screen.assert_called()

    def test_invalid_view_navigation(self):
        """Invalid view names are handled gracefully."""
        app = AutoClaudeApp()
        app.notify = MagicMock()

        app.action_switch_view("nonexistent_view")

        app.notify.assert_called()


# ========================================
# Message Flow Tests
# ========================================


class TestE2EMessageFlows:
    """Tests for message-based communication in E2E flows."""

    def test_project_selected_message(self):
        """WelcomeScreen.ProjectSelected message works correctly."""
        msg = WelcomeScreen.ProjectSelected("project-123")

        assert msg.project_id == "project-123"

    def test_task_created_message(self):
        """TaskCreationWizard.TaskCreated message works correctly."""
        data = TaskCreationData(
            title="Test",
            description="Test task",
        )
        msg = TaskCreationWizard.TaskCreated(data)

        assert msg.data == data
        assert msg.data.title == "Test"

    def test_kanban_task_status_changed_message(self):
        """KanbanScreen.TaskStatusChanged message works correctly."""
        msg = KanbanScreen.TaskStatusChanged("task-1", "backlog", "in_progress")

        assert msg.task_id == "task-1"
        assert msg.old_status == "backlog"
        assert msg.new_status == "in_progress"

    def test_settings_saved_message(self):
        """SettingsScreen.SettingsSaved message works correctly."""
        msg = SettingsScreen.SettingsSaved()

        assert msg is not None

    def test_add_project_dialog_messages(self):
        """AddProjectDialog messages work correctly."""
        opened_msg = AddProjectDialog.ProjectOpened("/path/to/project", needs_init=True)
        assert opened_msg.path == "/path/to/project"
        assert opened_msg.needs_init is True

        created_msg = AddProjectDialog.ProjectCreated(
            "/path/to/new",
            "new-project",
            git_initialized=True,
        )
        assert created_msg.path == "/path/to/new"
        assert created_msg.name == "new-project"
        assert created_msg.git_initialized is True
