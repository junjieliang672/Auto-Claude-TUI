"""
Tests for TUI Screen Classes
==============================

Integration tests for screen implementations in the TUI application:
- KanbanScreen - Task management Kanban board
- WelcomeScreen - Welcome/landing screen
- SettingsScreen - Application settings
- TerminalsScreen - Terminal management

These tests verify:
- Screen initialization and state management
- Navigation between screens
- State persistence across screen transitions
- Message handling and callbacks
"""

import os
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from unittest.mock import MagicMock, patch, AsyncMock

import pytest

# Add tui app to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "apps" / "tui"))

from screens.kanban import (
    KanbanScreen,
    KanbanColumn,
    EmptyColumnState,
    TASK_STATUS_COLUMNS,
    TASK_STATUS_LABELS,
    COLUMN_ICONS,
)
from screens.welcome import WelcomeScreen
from screens.settings import SettingsScreen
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
from screens.onboarding import OnboardingScreen

from widgets.task_card import Task, TaskMetadata, Subtask
from utils.backend import Project, AppSettings


# ========================================
# Test Fixtures
# ========================================


@pytest.fixture
def mock_task():
    """Create a mock task for testing."""
    return Task(
        id="task-001",
        spec_id="001-feature",
        project_id="project-1",
        title="Test Task",
        description="A test task description",
        status="backlog",
        subtasks=[
            Subtask(id="st-1", title="Sub 1", description="Desc 1", status="completed"),
            Subtask(id="st-2", title="Sub 2", description="Desc 2", status="pending"),
        ],
    )


@pytest.fixture
def mock_task_in_progress():
    """Create a mock in-progress task for testing."""
    return Task(
        id="task-002",
        spec_id="002-bugfix",
        project_id="project-1",
        title="In Progress Task",
        description="A task that is in progress",
        status="in_progress",
        subtasks=[],
    )


@pytest.fixture
def mock_tasks(mock_task, mock_task_in_progress):
    """Create a list of mock tasks for testing."""
    done_task = Task(
        id="task-003",
        spec_id="003-refactor",
        project_id="project-1",
        title="Done Task",
        description="A completed task",
        status="done",
        subtasks=[],
    )
    ai_review_task = Task(
        id="task-004",
        spec_id="004-enhancement",
        project_id="project-1",
        title="AI Review Task",
        description="A task in AI review",
        status="ai_review",
        subtasks=[],
    )
    return [mock_task, mock_task_in_progress, done_task, ai_review_task]


@pytest.fixture
def mock_project():
    """Create a mock project for testing."""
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
def mock_projects():
    """Create a list of mock projects for testing."""
    return [
        Project(
            id="project-1",
            name="Project 1",
            path="/path/to/project1",
            auto_build_path="/path/to/project1/.auto-claude",
            settings={},
            created_at=datetime.now(),
            updated_at=datetime.now(),
        ),
        Project(
            id="project-2",
            name="Project 2",
            path="/path/to/project2",
            auto_build_path="/path/to/project2/.auto-claude",
            settings={},
            created_at=datetime.now(),
            updated_at=datetime.now(),
        ),
    ]


@pytest.fixture
def mock_app_settings():
    """Create mock app settings for testing."""
    return AppSettings(
        theme="dark",
        color_theme="ocean",
        default_model="sonnet",
        language="en",
        onboarding_completed=True,
    )


# ========================================
# KanbanScreen Tests
# ========================================


class TestKanbanScreenInitialization:
    """Tests for KanbanScreen initialization."""

    def test_initialization_with_no_tasks(self):
        """KanbanScreen initializes correctly with no tasks."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen()
            assert screen.tasks == []
            assert screen.selected_column_index == 0
            assert screen.filter_text == ""
            assert screen.show_filter is False
            assert screen.show_archived is False

    def test_initialization_with_tasks(self, mock_tasks):
        """KanbanScreen initializes correctly with tasks."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)
            assert len(screen.tasks) == len(mock_tasks)
            assert screen.selected_column_index == 0

    def test_initialization_with_callbacks(self):
        """KanbanScreen initializes correctly with callbacks."""
        on_task_click = MagicMock()
        on_new_task = MagicMock()
        on_refresh = MagicMock()

        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(
                on_task_click=on_task_click,
                on_new_task=on_new_task,
                on_refresh=on_refresh,
            )
            assert screen._on_task_click == on_task_click
            assert screen._on_new_task == on_new_task
            assert screen._on_refresh == on_refresh


class TestKanbanScreenTaskManagement:
    """Tests for KanbanScreen task management."""

    def test_set_tasks(self, mock_tasks):
        """set_tasks updates task list."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen()
            screen._update_columns = MagicMock()

            screen.set_tasks(mock_tasks)

            assert len(screen.tasks) == len(mock_tasks)
            screen._update_columns.assert_called_once()

    def test_add_task(self, mock_task):
        """add_task appends task to list."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=[])
            screen._update_columns = MagicMock()

            screen.add_task(mock_task)

            assert len(screen.tasks) == 1
            assert screen.tasks[0].id == mock_task.id

    def test_remove_task(self, mock_tasks):
        """remove_task removes task from list."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks.copy())
            screen._update_columns = MagicMock()
            initial_count = len(screen.tasks)

            result = screen.remove_task("task-001")

            assert result is True
            assert len(screen.tasks) == initial_count - 1

    def test_remove_nonexistent_task(self, mock_tasks):
        """remove_task returns False for nonexistent task."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks.copy())
            screen._update_columns = MagicMock()

            result = screen.remove_task("nonexistent-task")

            assert result is False

    def test_get_tasks_by_status(self, mock_tasks):
        """_get_tasks_by_status groups tasks correctly."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)

            grouped = screen._get_tasks_by_status()

            assert "backlog" in grouped
            assert "in_progress" in grouped
            assert "done" in grouped
            assert "ai_review" in grouped
            assert len(grouped["backlog"]) == 1
            assert len(grouped["in_progress"]) == 1
            assert len(grouped["done"]) == 1

    def test_get_task_count_by_status(self, mock_tasks):
        """get_task_count_by_status returns correct counts."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)

            counts = screen.get_task_count_by_status()

            assert counts["backlog"] == 1
            assert counts["in_progress"] == 1
            assert counts["done"] == 1
            assert counts["ai_review"] == 1


class TestKanbanScreenFiltering:
    """Tests for KanbanScreen filtering."""

    def test_set_filter(self, mock_tasks):
        """set_filter updates filter text."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)
            screen._update_columns = MagicMock()

            screen.set_filter("Test")

            assert screen.filter_text == "Test"

    def test_filter_tasks_by_title(self, mock_tasks):
        """Filtering by title works correctly."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)
            screen.filter_text = "Done"

            filtered = screen._get_filtered_tasks()

            # Should only include task with "Done" in title
            assert len(filtered) == 1
            assert "Done" in filtered[0].title

    def test_filter_tasks_by_description(self, mock_tasks):
        """Filtering by description works correctly."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)
            screen.filter_text = "in progress"

            filtered = screen._get_filtered_tasks()

            # Should match tasks with "in progress" in description
            assert len(filtered) >= 1

    def test_toggle_archived(self, mock_tasks):
        """toggle_archived toggles archived visibility."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)
            screen._update_columns = MagicMock()

            assert screen.show_archived is False
            screen.toggle_archived()
            assert screen.show_archived is True
            screen.toggle_archived()
            assert screen.show_archived is False


class TestKanbanScreenNavigation:
    """Tests for KanbanScreen navigation."""

    def test_action_select_next_column(self):
        """action_select_next_column increments column index."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen()
            screen._update_column_selection = MagicMock()
            screen.selected_column_index = 0

            screen.action_select_next_column()

            assert screen.selected_column_index == 1
            screen._update_column_selection.assert_called_once()

    def test_action_select_next_column_at_end(self):
        """action_select_next_column doesn't exceed bounds."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen()
            screen._update_column_selection = MagicMock()
            screen.selected_column_index = len(TASK_STATUS_COLUMNS) - 1

            screen.action_select_next_column()

            # Should not change when at the end
            assert screen.selected_column_index == len(TASK_STATUS_COLUMNS) - 1

    def test_action_select_previous_column(self):
        """action_select_previous_column decrements column index."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen()
            screen._update_column_selection = MagicMock()
            screen.selected_column_index = 2

            screen.action_select_previous_column()

            assert screen.selected_column_index == 1

    def test_action_select_previous_column_at_start(self):
        """action_select_previous_column doesn't go below zero."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen()
            screen._update_column_selection = MagicMock()
            screen.selected_column_index = 0

            screen.action_select_previous_column()

            assert screen.selected_column_index == 0


class TestKanbanScreenActions:
    """Tests for KanbanScreen actions."""

    def test_action_new_task_with_callback(self):
        """action_new_task calls callback when provided."""
        on_new_task = MagicMock()
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(on_new_task=on_new_task)
            screen.post_message = MagicMock()

            screen.action_new_task()

            on_new_task.assert_called_once()

    def test_action_refresh_with_callback(self):
        """action_refresh calls callback when provided."""
        on_refresh = MagicMock()
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(on_refresh=on_refresh)
            screen.post_message = MagicMock()

            screen.action_refresh()

            on_refresh.assert_called_once()

    def test_action_toggle_filter(self):
        """action_toggle_filter toggles filter visibility."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen()

            assert screen.show_filter is False
            screen.action_toggle_filter()
            assert screen.show_filter is True


class TestKanbanScreenMessages:
    """Tests for KanbanScreen messages."""

    def test_task_status_changed_message(self):
        """TaskStatusChanged message stores correct data."""
        msg = KanbanScreen.TaskStatusChanged("task-001", "backlog", "in_progress")
        assert msg.task_id == "task-001"
        assert msg.old_status == "backlog"
        assert msg.new_status == "in_progress"

    def test_new_task_requested_message(self):
        """NewTaskRequested message can be created."""
        msg = KanbanScreen.NewTaskRequested()
        assert msg is not None

    def test_refresh_requested_message(self):
        """RefreshRequested message can be created."""
        msg = KanbanScreen.RefreshRequested()
        assert msg is not None


# ========================================
# KanbanColumn Tests
# ========================================


class TestKanbanColumn:
    """Tests for KanbanColumn widget."""

    def test_initialization(self, mock_task):
        """KanbanColumn initializes correctly."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(
                status="backlog",
                tasks=[mock_task],
                is_selected=False,
            )
            assert column.status == "backlog"
            assert len(column.tasks) == 1
            assert column.is_selected is False

    def test_initialization_with_selection(self, mock_task):
        """KanbanColumn handles initial selection."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(
                status="backlog",
                tasks=[mock_task],
                is_selected=True,
            )
            assert column.is_selected is True
            assert column.has_class("-selected")

    def test_status_class_applied(self, mock_task):
        """KanbanColumn applies correct status class."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(status="in_progress", tasks=[mock_task])
            assert column.has_class("-in-progress")

    def test_get_selected_task(self, mock_tasks):
        """get_selected_task returns selected task."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(status="backlog", tasks=mock_tasks[:2])
            column.selected_task_index = 0

            task = column.get_selected_task()

            assert task is not None
            assert task.id == mock_tasks[0].id

    def test_get_selected_task_none(self):
        """get_selected_task returns None when no selection."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(status="backlog", tasks=[])

            task = column.get_selected_task()

            assert task is None

    def test_select_next_task(self, mock_tasks):
        """select_next_task moves selection forward."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(status="backlog", tasks=mock_tasks[:3])
            column.selected_task_index = 0

            result = column.select_next_task()

            assert result is True
            assert column.selected_task_index == 1

    def test_select_next_task_at_end(self, mock_tasks):
        """select_next_task returns False at end."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(status="backlog", tasks=mock_tasks[:2])
            column.selected_task_index = 1

            result = column.select_next_task()

            assert result is False

    def test_select_previous_task(self, mock_tasks):
        """select_previous_task moves selection backward."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(status="backlog", tasks=mock_tasks[:3])
            column.selected_task_index = 2

            result = column.select_previous_task()

            assert result is True
            assert column.selected_task_index == 1

    def test_select_previous_task_at_start(self, mock_tasks):
        """select_previous_task returns False at start."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(status="backlog", tasks=mock_tasks[:2])
            column.selected_task_index = 0

            result = column.select_previous_task()

            assert result is False

    def test_select_first_task(self, mock_tasks):
        """select_first_task selects first task."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(status="backlog", tasks=mock_tasks[:3])
            column.selected_task_index = 2

            column.select_first_task()

            assert column.selected_task_index == 0

    def test_select_last_task(self, mock_tasks):
        """select_last_task selects last task."""
        with patch.object(KanbanColumn, "compose", return_value=[]):
            column = KanbanColumn(status="backlog", tasks=mock_tasks[:3])
            column.selected_task_index = 0

            column.select_last_task()

            assert column.selected_task_index == 2


class TestKanbanColumnMessages:
    """Tests for KanbanColumn messages."""

    def test_task_selected_message(self):
        """TaskSelected message stores correct data."""
        msg = KanbanColumn.TaskSelected("task-001", "backlog")
        assert msg.task_id == "task-001"
        assert msg.status == "backlog"

    def test_task_move_requested_message(self):
        """TaskMoveRequested message stores correct data."""
        msg = KanbanColumn.TaskMoveRequested("task-001", "in_progress")
        assert msg.task_id == "task-001"
        assert msg.new_status == "in_progress"

    def test_add_task_clicked_message(self):
        """AddTaskClicked message can be created."""
        msg = KanbanColumn.AddTaskClicked()
        assert msg is not None


# ========================================
# EmptyColumnState Tests
# ========================================


class TestEmptyColumnState:
    """Tests for EmptyColumnState widget."""

    def test_initialization(self):
        """EmptyColumnState initializes correctly."""
        with patch.object(EmptyColumnState, "compose", return_value=[]):
            state = EmptyColumnState(status="backlog")
            assert state.status == "backlog"

    def test_different_statuses(self):
        """EmptyColumnState handles different statuses."""
        for status in TASK_STATUS_COLUMNS:
            with patch.object(EmptyColumnState, "compose", return_value=[]):
                state = EmptyColumnState(status=status)
                assert state.status == status


# ========================================
# WelcomeScreen Tests
# ========================================


class TestWelcomeScreen:
    """Tests for WelcomeScreen."""

    def test_initialization_empty(self):
        """WelcomeScreen initializes with no projects."""
        with patch.object(WelcomeScreen, "compose", return_value=[]):
            screen = WelcomeScreen()
            assert screen._projects == []

    def test_initialization_with_projects(self, mock_projects):
        """WelcomeScreen initializes with projects."""
        with patch.object(WelcomeScreen, "compose", return_value=[]):
            screen = WelcomeScreen(projects=mock_projects)
            assert len(screen._projects) == 2

    def test_initialization_with_callbacks(self, mock_projects):
        """WelcomeScreen initializes with callbacks."""
        on_select = MagicMock()
        on_new = MagicMock()
        on_open = MagicMock()

        with patch.object(WelcomeScreen, "compose", return_value=[]):
            screen = WelcomeScreen(
                projects=mock_projects,
                on_select_project=on_select,
                on_new_project=on_new,
                on_open_project=on_open,
            )
            assert screen._on_select_project == on_select
            assert screen._on_new_project == on_new
            assert screen._on_open_project == on_open


class TestWelcomeScreenMessages:
    """Tests for WelcomeScreen messages."""

    def test_project_selected_message(self):
        """ProjectSelected message stores project_id."""
        msg = WelcomeScreen.ProjectSelected("project-1")
        assert msg.project_id == "project-1"

    def test_new_project_requested_message(self):
        """NewProjectRequested message can be created."""
        msg = WelcomeScreen.NewProjectRequested()
        assert msg is not None

    def test_open_project_requested_message(self):
        """OpenProjectRequested message can be created."""
        msg = WelcomeScreen.OpenProjectRequested()
        assert msg is not None


# ========================================
# SettingsScreen Tests
# ========================================


class TestSettingsScreen:
    """Tests for SettingsScreen."""

    def test_initialization(self):
        """SettingsScreen initializes correctly."""
        with patch.object(SettingsScreen, "compose", return_value=[]):
            screen = SettingsScreen()
            assert screen._settings is None
            assert screen._version == ""

    def test_initialization_with_settings(self, mock_app_settings):
        """SettingsScreen initializes with settings."""
        with patch.object(SettingsScreen, "compose", return_value=[]):
            screen = SettingsScreen(
                settings=mock_app_settings,
                version="1.0.0",
            )
            assert screen._settings == mock_app_settings
            assert screen._version == "1.0.0"

    def test_initialization_with_callbacks(self, mock_app_settings):
        """SettingsScreen initializes with callbacks."""
        on_close = MagicMock()
        on_save = MagicMock()

        with patch.object(SettingsScreen, "compose", return_value=[]):
            screen = SettingsScreen(
                settings=mock_app_settings,
                on_close=on_close,
                on_save=on_save,
            )
            assert screen._on_close == on_close
            assert screen._on_save == on_save


class TestSettingsScreenMessages:
    """Tests for SettingsScreen messages."""

    def test_settings_saved_message(self):
        """SettingsSaved message can be created."""
        msg = SettingsScreen.SettingsSaved()
        assert msg is not None

    def test_settings_closed_message(self):
        """SettingsClosed message stores saved flag."""
        msg = SettingsScreen.SettingsClosed(saved=True)
        assert msg.saved is True

        msg2 = SettingsScreen.SettingsClosed(saved=False)
        assert msg2.saved is False


# ========================================
# TerminalsScreen Tests
# ========================================


class TestTerminalsScreen:
    """Tests for TerminalsScreen."""

    def test_initialization(self):
        """TerminalsScreen initializes correctly."""
        with patch.object(TerminalsScreen, "compose", return_value=[]):
            screen = TerminalsScreen()
            assert screen._terminals == []
            assert screen._active_terminal_id is None

    def test_initialization_with_max_terminals(self):
        """TerminalsScreen respects max terminals setting."""
        with patch.object(TerminalsScreen, "compose", return_value=[]):
            screen = TerminalsScreen(max_terminals=6)
            assert screen._max_terminals == 6


# ========================================
# Other Screen Initialization Tests
# ========================================


class TestRoadmapScreen:
    """Tests for RoadmapScreen."""

    def test_initialization(self):
        """RoadmapScreen initializes correctly."""
        with patch.object(RoadmapScreen, "compose", return_value=[]):
            screen = RoadmapScreen()
            assert screen is not None


class TestIdeationScreen:
    """Tests for IdeationScreen."""

    def test_initialization(self):
        """IdeationScreen initializes correctly."""
        with patch.object(IdeationScreen, "compose", return_value=[]):
            screen = IdeationScreen()
            assert screen is not None


class TestInsightsScreen:
    """Tests for InsightsScreen."""

    def test_initialization(self):
        """InsightsScreen initializes correctly."""
        with patch.object(InsightsScreen, "compose", return_value=[]):
            screen = InsightsScreen()
            assert screen is not None


class TestContextScreen:
    """Tests for ContextScreen."""

    def test_initialization(self):
        """ContextScreen initializes correctly."""
        with patch.object(ContextScreen, "compose", return_value=[]):
            screen = ContextScreen()
            assert screen is not None


class TestChangelogScreen:
    """Tests for ChangelogScreen."""

    def test_initialization(self):
        """ChangelogScreen initializes correctly."""
        with patch.object(ChangelogScreen, "compose", return_value=[]):
            screen = ChangelogScreen()
            assert screen is not None


class TestWorktreesScreen:
    """Tests for WorktreesScreen."""

    def test_initialization(self):
        """WorktreesScreen initializes correctly."""
        with patch.object(WorktreesScreen, "compose", return_value=[]):
            screen = WorktreesScreen()
            assert screen is not None


class TestAgentToolsScreen:
    """Tests for AgentToolsScreen."""

    def test_initialization(self):
        """AgentToolsScreen initializes correctly."""
        with patch.object(AgentToolsScreen, "compose", return_value=[]):
            screen = AgentToolsScreen()
            assert screen is not None


class TestGitHubScreen:
    """Tests for GitHubScreen."""

    def test_initialization(self):
        """GitHubScreen initializes correctly."""
        with patch.object(GitHubScreen, "compose", return_value=[]):
            screen = GitHubScreen()
            assert screen is not None


class TestGitLabScreen:
    """Tests for GitLabScreen."""

    def test_initialization(self):
        """GitLabScreen initializes correctly."""
        with patch.object(GitLabScreen, "compose", return_value=[]):
            screen = GitLabScreen()
            assert screen is not None


class TestOnboardingScreen:
    """Tests for OnboardingScreen."""

    def test_initialization(self):
        """OnboardingScreen initializes correctly."""
        with patch.object(OnboardingScreen, "compose", return_value=[]):
            screen = OnboardingScreen()
            assert screen is not None
            assert screen.current_step == 0


# ========================================
# State Persistence Tests
# ========================================


class TestStatePersistence:
    """Tests for state persistence across screen operations."""

    def test_kanban_preserves_column_selection(self, mock_tasks):
        """KanbanScreen preserves column selection after task updates."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)
            screen._update_columns = MagicMock()
            screen.selected_column_index = 2

            # Add a task
            new_task = Task(
                id="task-new",
                spec_id="new-task",
                project_id="project-1",
                title="New Task",
                description="A new task",
                status="backlog",
            )
            screen.add_task(new_task)

            # Column selection should be preserved
            assert screen.selected_column_index == 2

    def test_kanban_preserves_filter_state(self, mock_tasks):
        """KanbanScreen preserves filter state after operations."""
        with patch.object(KanbanScreen, "compose", return_value=[]):
            screen = KanbanScreen(tasks=mock_tasks)
            screen._update_columns = MagicMock()
            screen.filter_text = "Test"
            screen.show_filter = True

            # Remove a task
            screen.remove_task("task-001")

            # Filter state should be preserved
            assert screen.filter_text == "Test"
            assert screen.show_filter is True


# ========================================
# Screen Navigation Tests
# ========================================


class TestScreenNavigationConstants:
    """Tests for screen navigation constants."""

    def test_task_status_columns_complete(self):
        """TASK_STATUS_COLUMNS contains all expected statuses."""
        expected = ["backlog", "in_progress", "ai_review", "human_review", "done"]
        assert TASK_STATUS_COLUMNS == expected

    def test_task_status_labels_complete(self):
        """TASK_STATUS_LABELS contains labels for all statuses."""
        for status in TASK_STATUS_COLUMNS:
            assert status in TASK_STATUS_LABELS

    def test_column_icons_complete(self):
        """COLUMN_ICONS contains icons for all statuses."""
        for status in TASK_STATUS_COLUMNS:
            assert status in COLUMN_ICONS


class TestScreenBindings:
    """Tests for screen keyboard bindings."""

    def test_kanban_screen_has_navigation_bindings(self):
        """KanbanScreen has navigation bindings."""
        bindings = KanbanScreen.BINDINGS
        binding_keys = [b.key for b in bindings]

        assert "left" in binding_keys
        assert "right" in binding_keys
        assert "up" in binding_keys
        assert "down" in binding_keys
        assert "enter" in binding_keys
        assert "n" in binding_keys
        assert "r" in binding_keys
