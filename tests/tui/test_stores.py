"""
Tests for TUI Store Classes
============================

Tests the store implementations for the TUI application:
- ProjectStore - Project list and selection state management
- TaskStore - Task list, status, and execution progress management
- SettingsStore - Application settings and API profile management
- TerminalStore - Terminal session state management

These stores use Textual's reactive attributes for automatic UI updates.
"""

import os
import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add tui app to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "apps" / "tui"))

from stores.project_store import ProjectStore
from stores.task_store import (
    ExecutionProgress,
    TaskStore,
    TaskWithProgress,
    _find_task_index,
)
from stores.settings_store import (
    APIProfile,
    ModelInfo,
    ModelMapping,
    ProfileFormData,
    SettingsStore,
    TestConnectionResult,
)
from stores.terminal_store import (
    Terminal,
    TerminalSession,
    TerminalStore,
    TerminalWorktreeConfig,
    TERMINAL_STATUS_IDLE,
    TERMINAL_STATUS_RUNNING,
    TERMINAL_STATUS_CLAUDE_ACTIVE,
    TERMINAL_STATUS_EXITED,
    _find_terminal_index,
)
from utils.backend import (
    AppSettings,
    Project,
    ProjectSettings,
    Subtask,
    Task,
)


# ========================================
# Test Fixtures
# ========================================


@pytest.fixture
def mock_project():
    """Create a mock Project for testing."""
    return Project(
        id="project-1",
        name="Test Project",
        path="/path/to/project",
        auto_build_path="/path/to/project/.auto-claude",
        settings={
            "model": "sonnet",
            "memory_backend": "file",
        },
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )


@pytest.fixture
def mock_project_2():
    """Create a second mock Project for testing."""
    return Project(
        id="project-2",
        name="Test Project 2",
        path="/path/to/project2",
        auto_build_path="/path/to/project2/.auto-claude",
        settings={
            "model": "opus",
            "memory_backend": "graphiti",
        },
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )


@pytest.fixture
def mock_task():
    """Create a mock Task for testing."""
    return Task(
        id="task-001",
        spec_id="001-feature",
        project_id="project-1",
        title="Test Task",
        description="A test task",
        status="backlog",
        subtasks=[
            Subtask(id="st-1", title="Subtask 1", description="First subtask", status="pending"),
            Subtask(id="st-2", title="Subtask 2", description="Second subtask", status="completed"),
        ],
        logs=["Log entry 1", "Log entry 2"],
    )


@pytest.fixture
def mock_task_2():
    """Create a second mock Task for testing."""
    return Task(
        id="task-002",
        spec_id="002-bugfix",
        project_id="project-1",
        title="Test Task 2",
        description="A second test task",
        status="in_progress",
        subtasks=[],
        logs=[],
    )


@pytest.fixture
def mock_app_settings():
    """Create mock AppSettings for testing."""
    return AppSettings(
        theme="dark",
        color_theme="ocean",
        default_model="sonnet",
        language="en",
        onboarding_completed=True,
    )


@pytest.fixture
def mock_api_profile():
    """Create a mock APIProfile for testing."""
    return APIProfile(
        id="profile-1",
        name="Test Profile",
        base_url="https://api.test.com",
        api_key="test-api-key-12345",
        models=ModelMapping(default="claude-3", haiku="haiku-model"),
        created_at=1700000000000,
        updated_at=1700000000000,
    )


# ========================================
# ProjectStore Tests
# ========================================


class TestProjectStore:
    """Tests for ProjectStore."""

    def test_initialization(self):
        """Store initializes with empty state."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            assert store.projects == []
            assert store.selected_project_id is None
            assert store.active_project_id is None
            assert store.open_project_ids == []
            assert store.tab_order == []
            assert store.is_loading is False
            assert store.error is None

    def test_set_projects(self, mock_project, mock_project_2):
        """set_projects updates the projects list."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            projects = [mock_project, mock_project_2]

            store.set_projects(projects)

            assert len(store.projects) == 2
            assert store.projects[0].id == "project-1"
            assert store.projects[1].id == "project-2"

    def test_set_loading(self):
        """set_loading updates the loading state."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()

            store.set_loading(True)
            assert store.is_loading is True

            store.set_loading(False)
            assert store.is_loading is False

    def test_set_error(self):
        """set_error updates the error message."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()

            store.set_error("Something went wrong")
            assert store.error == "Something went wrong"

            store.set_error(None)
            assert store.error is None

    def test_add_project(self, mock_project, mock_project_2):
        """add_project appends a project to the list."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project])

            store.add_project(mock_project_2)

            assert len(store.projects) == 2
            assert store.projects[1].id == "project-2"

    def test_remove_project(self, mock_project, mock_project_2):
        """remove_project removes a project from the list."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project, mock_project_2])

            store.remove_project("project-1")

            assert len(store.projects) == 1
            assert store.projects[0].id == "project-2"

    def test_remove_selected_project_clears_selection(self, mock_project):
        """Removing selected project clears the selection."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project])
            store.select_project("project-1")

            store.remove_project("project-1")

            assert store.selected_project_id is None

    def test_remove_project_closes_tab(self, mock_project, mock_project_2):
        """Removing a project closes its tab."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project, mock_project_2])
            store.open_project_tab("project-1")

            store.remove_project("project-1")

            assert "project-1" not in store.open_project_ids

    def test_update_project(self, mock_project):
        """update_project updates project attributes."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project])

            store.update_project("project-1", name="Updated Name")

            assert store.projects[0].name == "Updated Name"

    def test_select_project(self, mock_project):
        """select_project sets the selected project ID."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project])

            store.select_project("project-1")

            assert store.selected_project_id == "project-1"

    def test_open_project_tab(self, mock_project):
        """open_project_tab adds project to open tabs and sets as active."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project])

            store.open_project_tab("project-1")

            assert "project-1" in store.open_project_ids
            assert "project-1" in store.tab_order
            assert store.active_project_id == "project-1"

    def test_open_project_tab_idempotent(self, mock_project):
        """Opening same project tab twice doesn't duplicate."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project])

            store.open_project_tab("project-1")
            store.open_project_tab("project-1")

            assert store.open_project_ids.count("project-1") == 1

    def test_close_project_tab(self, mock_project, mock_project_2):
        """close_project_tab removes project from tabs."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project, mock_project_2])
            store.open_project_tab("project-1")
            store.open_project_tab("project-2")

            store.close_project_tab("project-1")

            assert "project-1" not in store.open_project_ids
            assert "project-1" not in store.tab_order
            assert store.active_project_id == "project-2"

    def test_close_active_tab_selects_another(self, mock_project, mock_project_2):
        """Closing active tab selects another open project."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project, mock_project_2])
            store.open_project_tab("project-1")
            store.open_project_tab("project-2")
            store.set_active_project("project-2")

            store.close_project_tab("project-2")

            assert store.active_project_id == "project-1"

    def test_close_last_tab_clears_active(self, mock_project):
        """Closing last tab clears active project."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project])
            store.open_project_tab("project-1")

            store.close_project_tab("project-1")

            assert store.active_project_id is None

    def test_set_active_project(self, mock_project):
        """set_active_project updates active and selected IDs."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project])

            store.set_active_project("project-1")

            assert store.active_project_id == "project-1"
            assert store.selected_project_id == "project-1"

    def test_reorder_tabs(self, mock_project, mock_project_2):
        """reorder_tabs moves tabs correctly."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project, mock_project_2])
            store.open_project_tab("project-1")
            store.open_project_tab("project-2")
            assert store.tab_order == ["project-1", "project-2"]

            store.reorder_tabs(1, 0)

            assert store.tab_order == ["project-2", "project-1"]

    def test_get_selected_project(self, mock_project):
        """get_selected_project returns selected project."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project])
            store.select_project("project-1")

            result = store.get_selected_project()

            assert result is not None
            assert result.id == "project-1"

    def test_get_selected_project_none(self, mock_project):
        """get_selected_project returns None when nothing selected."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project])

            result = store.get_selected_project()

            assert result is None

    def test_get_active_project(self, mock_project):
        """get_active_project returns active project."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project])
            store.set_active_project("project-1")

            result = store.get_active_project()

            assert result is not None
            assert result.id == "project-1"

    def test_get_open_projects(self, mock_project, mock_project_2):
        """get_open_projects returns all open projects."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project, mock_project_2])
            store.open_project_tab("project-1")

            result = store.get_open_projects()

            assert len(result) == 1
            assert result[0].id == "project-1"

    def test_get_project_tabs_in_order(self, mock_project, mock_project_2):
        """get_project_tabs returns projects in tab order."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project, mock_project_2])
            store.open_project_tab("project-2")
            store.open_project_tab("project-1")
            # Tab order should be [project-2, project-1]

            result = store.get_project_tabs()

            assert len(result) == 2
            assert result[0].id == "project-2"
            assert result[1].id == "project-1"

    def test_get_project_by_id(self, mock_project):
        """get_project_by_id finds project by ID."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project])

            result = store.get_project_by_id("project-1")

            assert result is not None
            assert result.id == "project-1"

    def test_get_project_by_id_not_found(self, mock_project):
        """get_project_by_id returns None for unknown ID."""
        with patch.object(ProjectStore, "compose", return_value=[]):
            store = ProjectStore()
            store.set_projects([mock_project])

            result = store.get_project_by_id("nonexistent")

            assert result is None


# ========================================
# TaskStore Tests
# ========================================


class TestTaskStore:
    """Tests for TaskStore."""

    def test_initialization(self):
        """Store initializes with empty state."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            assert store.tasks == []
            assert store.selected_task_id is None
            assert store.is_loading is False
            assert store.error is None
            assert store.current_project_id is None

    def test_set_tasks(self, mock_task):
        """set_tasks updates the tasks list."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            task_with_progress = TaskWithProgress(mock_task)

            store.set_tasks([task_with_progress])

            assert len(store.tasks) == 1
            assert store.tasks[0].id == "task-001"

    def test_clear_tasks(self, mock_task):
        """clear_tasks resets tasks and selection."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            store.set_tasks([TaskWithProgress(mock_task)])
            store.select_task("task-001")

            store.clear_tasks()

            assert store.tasks == []
            assert store.selected_task_id is None

    def test_add_task(self, mock_task):
        """add_task appends a task to the list."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()

            store.add_task(mock_task)

            assert len(store.tasks) == 1
            assert store.tasks[0].id == "task-001"

    def test_update_task(self, mock_task):
        """update_task updates task attributes."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            store.add_task(mock_task)

            store.update_task("task-001", title="Updated Title")

            assert store.tasks[0].title == "Updated Title"

    def test_update_task_status(self, mock_task):
        """update_task_status updates status and handles transitions."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            store.add_task(mock_task)

            store.update_task_status("task-001", "in_progress")

            assert store.tasks[0].status == "in_progress"
            # Should set default planning phase
            assert store.tasks[0].execution_progress is not None
            assert store.tasks[0].execution_progress.phase == "planning"

    def test_update_task_status_backlog_resets_progress(self, mock_task):
        """Setting status to backlog resets execution progress."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            store.add_task(mock_task)
            store.update_task_status("task-001", "in_progress")
            store.update_execution_progress("task-001", phase="coding", overall_progress=50)

            store.update_task_status("task-001", "backlog")

            assert store.tasks[0].execution_progress.phase == "idle"
            assert store.tasks[0].execution_progress.overall_progress == 0

    def test_update_execution_progress(self, mock_task):
        """update_execution_progress updates progress fields."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            store.add_task(mock_task)

            store.update_execution_progress(
                "task-001",
                phase="coding",
                phase_progress=50,
                overall_progress=25,
                current_subtask="st-1",
                message="Implementing feature",
                sequence_number=1,
            )

            progress = store.tasks[0].execution_progress
            assert progress.phase == "coding"
            assert progress.phase_progress == 50
            assert progress.overall_progress == 25
            assert progress.current_subtask == "st-1"
            assert progress.message == "Implementing feature"
            assert progress.sequence_number == 1

    def test_update_execution_progress_skips_out_of_order(self, mock_task):
        """Out-of-order progress updates are skipped."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            store.add_task(mock_task)

            # First update with higher sequence
            store.update_execution_progress("task-001", phase="coding", sequence_number=5)
            # Out-of-order update with lower sequence
            store.update_execution_progress("task-001", phase="planning", sequence_number=3)

            # Should still be coding (skipped the out-of-order update)
            assert store.tasks[0].execution_progress.phase == "coding"

    def test_append_log(self, mock_task):
        """append_log adds log entry to task."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            store.add_task(mock_task)

            store.append_log("task-001", "New log entry")

            assert "New log entry" in store.tasks[0].logs

    def test_batch_append_logs(self, mock_task):
        """batch_append_logs adds multiple log entries at once."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            store.add_task(mock_task)
            initial_count = len(store.tasks[0].logs)

            store.batch_append_logs("task-001", ["Log A", "Log B", "Log C"])

            assert len(store.tasks[0].logs) == initial_count + 3

    def test_select_task(self, mock_task):
        """select_task updates selected task ID."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            store.add_task(mock_task)

            store.select_task("task-001")

            assert store.selected_task_id == "task-001"

    def test_get_selected_task(self, mock_task):
        """get_selected_task returns selected task."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            store.add_task(mock_task)
            store.select_task("task-001")

            result = store.get_selected_task()

            assert result is not None
            assert result.id == "task-001"

    def test_get_tasks_by_status(self, mock_task, mock_task_2):
        """get_tasks_by_status filters tasks by status."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            store.add_task(mock_task)  # backlog
            store.add_task(mock_task_2)  # in_progress

            result = store.get_tasks_by_status("in_progress")

            assert len(result) == 1
            assert result[0].status == "in_progress"

    def test_get_task_by_id(self, mock_task):
        """get_task_by_id finds task by ID or spec_id."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            store.add_task(mock_task)

            # Find by ID
            result = store.get_task_by_id("task-001")
            assert result is not None
            assert result.id == "task-001"

            # Find by spec_id
            result = store.get_task_by_id("001-feature")
            assert result is not None
            assert result.spec_id == "001-feature"

    def test_get_task_progress(self, mock_task):
        """get_task_progress returns completion statistics."""
        with patch.object(TaskStore, "compose", return_value=[]):
            store = TaskStore()
            store.add_task(mock_task)  # Has 2 subtasks, 1 completed

            result = store.get_task_progress("task-001")

            assert result["completed"] == 1
            assert result["total"] == 2
            assert result["percentage"] == 50


class TestFindTaskIndex:
    """Tests for _find_task_index helper function."""

    def test_find_by_id(self, mock_task):
        """Finds task by id."""
        tasks = [TaskWithProgress(mock_task)]

        result = _find_task_index(tasks, "task-001")

        assert result == 0

    def test_find_by_spec_id(self, mock_task):
        """Finds task by spec_id."""
        tasks = [TaskWithProgress(mock_task)]

        result = _find_task_index(tasks, "001-feature")

        assert result == 0

    def test_not_found(self, mock_task):
        """Returns -1 when not found."""
        tasks = [TaskWithProgress(mock_task)]

        result = _find_task_index(tasks, "nonexistent")

        assert result == -1


class TestExecutionProgress:
    """Tests for ExecutionProgress class."""

    def test_initialization_defaults(self):
        """ExecutionProgress initializes with defaults."""
        progress = ExecutionProgress()

        assert progress.phase == "idle"
        assert progress.phase_progress == 0
        assert progress.overall_progress == 0
        assert progress.current_subtask is None
        assert progress.message is None
        assert progress.started_at is None
        assert progress.sequence_number == 0

    def test_to_dict(self):
        """to_dict serializes correctly."""
        now = datetime.now()
        progress = ExecutionProgress(
            phase="coding",
            phase_progress=50,
            overall_progress=25,
            current_subtask="st-1",
            message="Working",
            started_at=now,
            sequence_number=5,
        )

        result = progress.to_dict()

        assert result["phase"] == "coding"
        assert result["phase_progress"] == 50
        assert result["overall_progress"] == 25
        assert result["current_subtask"] == "st-1"
        assert result["message"] == "Working"
        assert result["started_at"] == now.isoformat()
        assert result["sequence_number"] == 5


# ========================================
# SettingsStore Tests
# ========================================


class TestSettingsStore:
    """Tests for SettingsStore."""

    def test_initialization(self):
        """Store initializes with default settings."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()

            assert store.settings is not None
            assert store.is_loading is True  # Starts as true
            assert store.error is None
            assert store.profiles == []
            assert store.active_profile_id is None

    def test_set_settings(self, mock_app_settings):
        """set_settings updates settings."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()

            store.set_settings(mock_app_settings)

            assert store.settings.theme == "dark"
            assert store.settings.color_theme == "ocean"

    def test_update_settings(self, mock_app_settings):
        """update_settings updates specific attributes."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            store.set_settings(mock_app_settings)

            store.update_settings(theme="light", language="fr")

            assert store.settings.theme == "light"
            assert store.settings.language == "fr"
            # Other settings unchanged
            assert store.settings.color_theme == "ocean"

    def test_set_loading(self):
        """set_loading updates loading state."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()

            store.set_loading(False)
            assert store.is_loading is False

            store.set_loading(True)
            assert store.is_loading is True

    def test_set_error(self):
        """set_error updates error message."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()

            store.set_error("Connection failed")
            assert store.error == "Connection failed"

            store.set_error(None)
            assert store.error is None

    def test_set_profiles(self, mock_api_profile):
        """set_profiles updates profiles and active ID."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()

            store.set_profiles([mock_api_profile], "profile-1")

            assert len(store.profiles) == 1
            assert store.active_profile_id == "profile-1"

    def test_add_profile(self, mock_api_profile):
        """add_profile appends a profile."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()

            store.add_profile(mock_api_profile)

            assert len(store.profiles) == 1
            assert store.profiles[0].id == "profile-1"

    def test_update_profile(self, mock_api_profile):
        """update_profile updates profile attributes."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            store.add_profile(mock_api_profile)

            store.update_profile("profile-1", name="Updated Profile")

            assert store.profiles[0].name == "Updated Profile"

    def test_remove_profile(self, mock_api_profile):
        """remove_profile removes profile from list."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            store.set_profiles([mock_api_profile], "profile-1")

            store.remove_profile("profile-1")

            assert len(store.profiles) == 0
            assert store.active_profile_id is None  # Cleared when active removed

    def test_set_active_profile_id(self, mock_api_profile):
        """set_active_profile_id updates active profile."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            store.add_profile(mock_api_profile)

            store.set_active_profile_id("profile-1")

            assert store.active_profile_id == "profile-1"

    def test_set_testing_connection(self):
        """set_testing_connection updates testing state."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()

            store.set_testing_connection(True)
            assert store.is_testing_connection is True

            store.set_testing_connection(False)
            assert store.is_testing_connection is False

    def test_set_test_connection_result(self):
        """set_test_connection_result updates result."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            result = TestConnectionResult(success=True, message="Connected")

            store.set_test_connection_result(result)

            assert store.test_connection_result.success is True

    def test_cache_discovered_models(self):
        """cache_discovered_models caches model info."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            models = [
                ModelInfo(id="claude-3-sonnet", display_name="Claude 3 Sonnet"),
                ModelInfo(id="claude-3-haiku", display_name="Claude 3 Haiku"),
            ]

            store.cache_discovered_models("https://api.test.com::12345", models)

            cached = store.get_cached_models("https://api.test.com::12345")
            assert cached is not None
            assert len(cached) == 2

    def test_get_settings(self, mock_app_settings):
        """get_settings returns current settings."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            store.set_settings(mock_app_settings)

            result = store.get_settings()

            assert result.theme == "dark"

    def test_get_active_profile(self, mock_api_profile):
        """get_active_profile returns active profile."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            store.set_profiles([mock_api_profile], "profile-1")

            result = store.get_active_profile()

            assert result is not None
            assert result.id == "profile-1"

    def test_get_active_profile_none(self, mock_api_profile):
        """get_active_profile returns None when no active."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            store.add_profile(mock_api_profile)

            result = store.get_active_profile()

            assert result is None

    def test_get_profile_by_id(self, mock_api_profile):
        """get_profile_by_id finds profile by ID."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            store.add_profile(mock_api_profile)

            result = store.get_profile_by_id("profile-1")

            assert result is not None
            assert result.id == "profile-1"

    def test_theme_property(self, mock_app_settings):
        """theme property returns current theme."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            store.set_settings(mock_app_settings)

            assert store.theme == "dark"

    def test_color_theme_property(self, mock_app_settings):
        """color_theme property returns current color theme."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            store.set_settings(mock_app_settings)

            assert store.color_theme == "ocean"

    def test_language_property(self, mock_app_settings):
        """language property returns current language."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            store.set_settings(mock_app_settings)

            assert store.language == "en"

    def test_default_model_property(self, mock_app_settings):
        """default_model property returns current default model."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            store.set_settings(mock_app_settings)

            assert store.default_model == "sonnet"

    def test_onboarding_completed_property(self, mock_app_settings):
        """onboarding_completed property returns correct value."""
        with patch.object(SettingsStore, "compose", return_value=[]):
            store = SettingsStore()
            store.set_settings(mock_app_settings)

            assert store.onboarding_completed is True


class TestAPIProfile:
    """Tests for APIProfile class."""

    def test_to_dict(self, mock_api_profile):
        """to_dict serializes correctly."""
        result = mock_api_profile.to_dict()

        assert result["id"] == "profile-1"
        assert result["name"] == "Test Profile"
        assert result["baseUrl"] == "https://api.test.com"
        assert result["apiKey"] == "test-api-key-12345"
        assert result["models"]["default"] == "claude-3"
        assert result["models"]["haiku"] == "haiku-model"

    def test_from_dict(self):
        """from_dict deserializes correctly."""
        data = {
            "id": "profile-2",
            "name": "Another Profile",
            "baseUrl": "https://api.other.com",
            "apiKey": "other-key",
            "models": {
                "default": "model-1",
                "sonnet": "model-2",
            },
            "createdAt": 1700000000000,
            "updatedAt": 1700000001000,
        }

        result = APIProfile.from_dict(data)

        assert result.id == "profile-2"
        assert result.name == "Another Profile"
        assert result.base_url == "https://api.other.com"
        assert result.models.default == "model-1"
        assert result.models.sonnet == "model-2"


# ========================================
# TerminalStore Tests
# ========================================


class TestTerminalStore:
    """Tests for TerminalStore."""

    def test_initialization(self):
        """Store initializes with empty state."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()

            assert store.terminals == []
            assert store.active_terminal_id is None
            assert store.max_terminals == 12
            assert store.has_restored_sessions is False

    def test_add_terminal(self):
        """add_terminal creates a new terminal."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()

            terminal = store.add_terminal("/home/user/project")

            assert terminal is not None
            assert len(store.terminals) == 1
            assert terminal.cwd == "/home/user/project"
            assert store.active_terminal_id == terminal.id

    def test_add_terminal_with_project_path(self):
        """add_terminal sets project_path."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()

            terminal = store.add_terminal(
                cwd="/home/user/project",
                project_path="/home/user/project"
            )

            assert terminal.project_path == "/home/user/project"

    def test_add_terminal_max_limit(self):
        """add_terminal returns None when at max limit."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            store.max_terminals = 2

            store.add_terminal()
            store.add_terminal()
            result = store.add_terminal()

            assert result is None
            assert len(store.terminals) == 2

    def test_add_restored_terminal(self):
        """add_restored_terminal restores a saved session."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            session = TerminalSession(
                id="term-saved",
                title="Saved Terminal",
                cwd="/saved/path",
                created_at=datetime.now().isoformat(),
                claude_session_id="claude-123",
                output_buffer="Line 1\nLine 2",
            )

            terminal = store.add_restored_terminal(session)

            assert terminal.id == "term-saved"
            assert terminal.title == "Saved Terminal"
            assert terminal.is_restored is True
            assert terminal.is_claude_mode is False  # Reset on restore
            assert terminal.claude_session_id == "claude-123"  # Preserved for resume
            assert len(terminal.output_buffer) == 2

    def test_add_restored_terminal_skips_existing(self):
        """add_restored_terminal doesn't duplicate existing terminals."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            session = TerminalSession(
                id="term-saved",
                title="Saved Terminal",
                cwd="/saved/path",
                created_at=datetime.now().isoformat(),
            )

            store.add_restored_terminal(session)
            terminal = store.add_restored_terminal(session)

            assert len(store.terminals) == 1
            assert terminal.id == "term-saved"

    def test_remove_terminal(self):
        """remove_terminal removes a terminal."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            terminal = store.add_terminal()

            store.remove_terminal(terminal.id)

            assert len(store.terminals) == 0
            assert store.active_terminal_id is None

    def test_remove_terminal_updates_active(self):
        """Removing active terminal selects another."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            term1 = store.add_terminal()
            term2 = store.add_terminal()
            store.set_active_terminal(term2.id)

            store.remove_terminal(term2.id)

            assert store.active_terminal_id == term1.id

    def test_update_terminal(self):
        """update_terminal updates terminal attributes."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            terminal = store.add_terminal()

            store.update_terminal(terminal.id, title="Updated Title")

            assert store.terminals[0].title == "Updated Title"

    def test_set_terminal_status(self):
        """set_terminal_status updates terminal status."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            terminal = store.add_terminal()

            store.set_terminal_status(terminal.id, TERMINAL_STATUS_RUNNING)

            assert store.terminals[0].status == TERMINAL_STATUS_RUNNING

    def test_reorder_terminals(self):
        """reorder_terminals moves terminals correctly."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            term1 = store.add_terminal()
            term2 = store.add_terminal()

            store.reorder_terminals(term2.id, term1.id)

            assert store.terminals[0].id == term2.id
            assert store.terminals[1].id == term1.id

    def test_set_claude_mode(self):
        """set_claude_mode updates Claude mode and status."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            terminal = store.add_terminal()

            store.set_claude_mode(terminal.id, True)

            assert store.terminals[0].is_claude_mode is True
            assert store.terminals[0].status == TERMINAL_STATUS_CLAUDE_ACTIVE

    def test_set_claude_mode_off(self):
        """Disabling Claude mode sets status to running."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            terminal = store.add_terminal()
            store.set_claude_mode(terminal.id, True)
            store.set_claude_busy(terminal.id, True)

            store.set_claude_mode(terminal.id, False)

            assert store.terminals[0].is_claude_mode is False
            assert store.terminals[0].is_claude_busy is False
            assert store.terminals[0].status == TERMINAL_STATUS_RUNNING

    def test_set_claude_session_id(self):
        """set_claude_session_id sets session ID."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            terminal = store.add_terminal()

            store.set_claude_session_id(terminal.id, "session-123")

            assert store.terminals[0].claude_session_id == "session-123"

    def test_set_claude_busy(self):
        """set_claude_busy updates busy state."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            terminal = store.add_terminal()

            store.set_claude_busy(terminal.id, True)
            assert store.terminals[0].is_claude_busy is True

            store.set_claude_busy(terminal.id, False)
            assert store.terminals[0].is_claude_busy is False

    def test_set_associated_task(self):
        """set_associated_task sets task ID."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            terminal = store.add_terminal()

            store.set_associated_task(terminal.id, "task-001")

            assert store.terminals[0].associated_task_id == "task-001"

    def test_set_worktree_config(self):
        """set_worktree_config sets worktree configuration."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            terminal = store.add_terminal()
            config = TerminalWorktreeConfig(
                path="/worktree/path",
                branch="feature-branch",
                spec_id="001-feature"
            )

            store.set_worktree_config(terminal.id, config)

            assert store.terminals[0].worktree_config is not None
            assert store.terminals[0].worktree_config.branch == "feature-branch"

    def test_append_output(self):
        """append_output adds to output buffer."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            terminal = store.add_terminal()

            store.append_output(terminal.id, "Line 1")
            store.append_output(terminal.id, "Line 2")

            assert len(store.terminals[0].output_buffer) == 2
            assert store.terminals[0].output_buffer[0] == "Line 1"

    def test_clear_output(self):
        """clear_output clears output buffer."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            terminal = store.add_terminal()
            store.append_output(terminal.id, "Line 1")

            store.clear_output(terminal.id)

            assert store.terminals[0].output_buffer == []

    def test_get_terminal(self):
        """get_terminal finds terminal by ID."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            terminal = store.add_terminal()

            result = store.get_terminal(terminal.id)

            assert result is not None
            assert result.id == terminal.id

    def test_get_active_terminal(self):
        """get_active_terminal returns active terminal."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            terminal = store.add_terminal()

            result = store.get_active_terminal()

            assert result is not None
            assert result.id == terminal.id

    def test_can_add_terminal(self):
        """can_add_terminal checks terminal limit."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            store.max_terminals = 2

            assert store.can_add_terminal() is True
            store.add_terminal()
            assert store.can_add_terminal() is True
            store.add_terminal()
            assert store.can_add_terminal() is False

    def test_get_terminals_for_project(self):
        """get_terminals_for_project filters by project."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            store.add_terminal(project_path="/project1")
            store.add_terminal(project_path="/project2")
            store.add_terminal(project_path="/project1")

            result = store.get_terminals_for_project("/project1")

            assert len(result) == 2

    def test_get_worktree_count(self):
        """get_worktree_count returns count of worktree terminals."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            term1 = store.add_terminal()
            term2 = store.add_terminal()

            config = TerminalWorktreeConfig(path="/wt", branch="branch")
            store.set_worktree_config(term1.id, config)

            assert store.get_worktree_count() == 1

    def test_get_terminals_by_status(self):
        """get_terminals_by_status filters by status."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            term1 = store.add_terminal()
            term2 = store.add_terminal()
            store.set_terminal_status(term1.id, TERMINAL_STATUS_RUNNING)

            result = store.get_terminals_by_status(TERMINAL_STATUS_RUNNING)

            assert len(result) == 1
            assert result[0].id == term1.id

    def test_get_claude_active_terminals(self):
        """get_claude_active_terminals returns Claude mode terminals."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            term1 = store.add_terminal()
            term2 = store.add_terminal()
            store.set_claude_mode(term1.id, True)

            result = store.get_claude_active_terminals()

            assert len(result) == 1
            assert result[0].id == term1.id

    def test_focus_next_terminal(self):
        """focus_next_terminal cycles through terminals."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            term1 = store.add_terminal()
            term2 = store.add_terminal()
            store.set_active_terminal(term1.id)

            result = store.focus_next_terminal()

            assert result.id == term2.id
            assert store.active_terminal_id == term2.id

    def test_focus_next_terminal_wraps(self):
        """focus_next_terminal wraps to first terminal."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            term1 = store.add_terminal()
            term2 = store.add_terminal()
            store.set_active_terminal(term2.id)

            result = store.focus_next_terminal()

            assert result.id == term1.id

    def test_focus_previous_terminal(self):
        """focus_previous_terminal cycles backwards."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            term1 = store.add_terminal()
            term2 = store.add_terminal()
            store.set_active_terminal(term2.id)

            result = store.focus_previous_terminal()

            assert result.id == term1.id

    def test_focus_previous_terminal_wraps(self):
        """focus_previous_terminal wraps to last terminal."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            term1 = store.add_terminal()
            term2 = store.add_terminal()
            store.set_active_terminal(term1.id)

            result = store.focus_previous_terminal()

            assert result.id == term2.id

    def test_clear_all_terminals(self):
        """clear_all_terminals resets all state."""
        with patch.object(TerminalStore, "compose", return_value=[]):
            store = TerminalStore()
            store.add_terminal()
            store.add_terminal()
            store.set_has_restored_sessions(True)

            store.clear_all_terminals()

            assert store.terminals == []
            assert store.active_terminal_id is None
            assert store.has_restored_sessions is False


class TestTerminalWorktreeConfig:
    """Tests for TerminalWorktreeConfig class."""

    def test_to_dict(self):
        """to_dict serializes correctly."""
        config = TerminalWorktreeConfig(
            path="/worktree/path",
            branch="feature-branch",
            spec_id="001-feature"
        )

        result = config.to_dict()

        assert result["path"] == "/worktree/path"
        assert result["branch"] == "feature-branch"
        assert result["specId"] == "001-feature"

    def test_from_dict(self):
        """from_dict deserializes correctly."""
        data = {
            "path": "/some/path",
            "branch": "main",
            "specId": "002-bugfix"
        }

        result = TerminalWorktreeConfig.from_dict(data)

        assert result.path == "/some/path"
        assert result.branch == "main"
        assert result.spec_id == "002-bugfix"


class TestTerminal:
    """Tests for Terminal class."""

    def test_to_dict(self):
        """to_dict serializes terminal correctly."""
        terminal = Terminal(
            id="term-1",
            title="Test Terminal",
            status=TERMINAL_STATUS_RUNNING,
            cwd="/home/user",
            created_at=datetime(2024, 1, 1, 12, 0, 0),
            is_claude_mode=True,
            claude_session_id="session-123",
            project_path="/project",
        )

        result = terminal.to_dict()

        assert result["id"] == "term-1"
        assert result["title"] == "Test Terminal"
        assert result["status"] == TERMINAL_STATUS_RUNNING
        assert result["isClaudeMode"] is True
        assert result["claudeSessionId"] == "session-123"
        assert result["projectPath"] == "/project"

    def test_from_dict(self):
        """from_dict deserializes terminal correctly."""
        data = {
            "id": "term-2",
            "title": "Restored Terminal",
            "status": TERMINAL_STATUS_IDLE,
            "cwd": "/restored/path",
            "createdAt": "2024-01-01T12:00:00",
            "isClaudeMode": False,
            "isRestored": True,
        }

        result = Terminal.from_dict(data)

        assert result.id == "term-2"
        assert result.title == "Restored Terminal"
        assert result.is_restored is True
        assert result.created_at == datetime(2024, 1, 1, 12, 0, 0)


class TestFindTerminalIndex:
    """Tests for _find_terminal_index helper function."""

    def test_find_existing(self):
        """Finds existing terminal."""
        terminals = [
            Terminal(id="t1", title="Term 1", status="idle", cwd="/", created_at=datetime.now()),
            Terminal(id="t2", title="Term 2", status="idle", cwd="/", created_at=datetime.now()),
        ]

        result = _find_terminal_index(terminals, "t2")

        assert result == 1

    def test_not_found(self):
        """Returns -1 for non-existent terminal."""
        terminals = [
            Terminal(id="t1", title="Term 1", status="idle", cwd="/", created_at=datetime.now()),
        ]

        result = _find_terminal_index(terminals, "nonexistent")

        assert result == -1
