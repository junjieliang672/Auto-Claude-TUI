"""
Tests for TUI Widget Classes
==============================

Tests the widget implementations for the TUI application:
- Sidebar - Navigation sidebar with nav items and view switching
- TaskCard - Task display card with status, metadata, and actions
- ProjectTabs - Project tab bar with tab management
- Dialogs - Modal dialogs (AddProjectDialog, OpenProjectDialog)
- Forms - Form input widgets (FormInput, FormSelect, FormSwitch, etc.)

These widgets use Textual's reactive attributes and messaging system.
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch, AsyncMock

import pytest

# Add tui app to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "apps" / "tui"))

# ========================================
# Sidebar Tests
# ========================================

from widgets.sidebar import (
    Sidebar,
    NavButton,
    NavItem,
    BASE_NAV_ITEMS,
    GITHUB_NAV_ITEMS,
    GITLAB_NAV_ITEMS,
    SidebarView,
)


class TestNavItem:
    """Tests for NavItem dataclass."""

    def test_nav_item_initialization(self):
        """NavItem initializes with correct attributes."""
        item = NavItem(
            id="kanban",
            label="Kanban",
            icon="▦",
            shortcut="K",
        )
        assert item.id == "kanban"
        assert item.label == "Kanban"
        assert item.icon == "▦"
        assert item.shortcut == "K"

    def test_nav_item_optional_shortcut(self):
        """NavItem shortcut is optional."""
        item = NavItem(
            id="custom",
            label="Custom View",
            icon="★",
        )
        assert item.shortcut is None


class TestNavButton:
    """Tests for NavButton widget."""

    def test_nav_button_initialization(self):
        """NavButton initializes with correct item."""
        item = NavItem(id="kanban", label="Kanban", icon="▦", shortcut="K")
        with patch.object(NavButton, "compose", return_value=[]):
            button = NavButton(item, active=False, disabled=False)
            assert button.item == item
            assert not button.has_class("-active")
            assert not button.has_class("-disabled")

    def test_nav_button_active_class(self):
        """NavButton adds active class when active."""
        item = NavItem(id="kanban", label="Kanban", icon="▦", shortcut="K")
        with patch.object(NavButton, "compose", return_value=[]):
            button = NavButton(item, active=True)
            assert button.has_class("-active")

    def test_nav_button_disabled_class(self):
        """NavButton adds disabled class when disabled."""
        item = NavItem(id="kanban", label="Kanban", icon="▦", shortcut="K")
        with patch.object(NavButton, "compose", return_value=[]):
            button = NavButton(item, disabled=True)
            assert button.has_class("-disabled")

    def test_nav_button_render(self):
        """NavButton renders correctly."""
        item = NavItem(id="kanban", label="Kanban", icon="▦", shortcut="K")
        with patch.object(NavButton, "compose", return_value=[]):
            button = NavButton(item)
            rendered = button.render()
            assert "▦" in rendered
            assert "Kanban" in rendered
            assert "[K]" in rendered


class TestSidebar:
    """Tests for Sidebar widget."""

    def test_sidebar_initialization(self):
        """Sidebar initializes with default state."""
        with patch.object(Sidebar, "compose", return_value=[]):
            sidebar = Sidebar()
            assert sidebar.active_view == "kanban"
            assert sidebar.github_enabled is False
            assert sidebar.gitlab_enabled is False
            assert sidebar.project_selected is False

    def test_sidebar_custom_initialization(self):
        """Sidebar accepts custom initial values."""
        with patch.object(Sidebar, "compose", return_value=[]):
            sidebar = Sidebar(
                active_view="terminals",
                github_enabled=True,
                gitlab_enabled=True,
                project_selected=True,
            )
            assert sidebar.active_view == "terminals"
            assert sidebar.github_enabled is True
            assert sidebar.gitlab_enabled is True
            assert sidebar.project_selected is True

    def test_get_visible_nav_items_base(self):
        """get_visible_nav_items returns base items when no integrations."""
        with patch.object(Sidebar, "compose", return_value=[]):
            sidebar = Sidebar()
            items = sidebar.get_visible_nav_items()
            # Should have same count as BASE_NAV_ITEMS
            assert len(items) == len(BASE_NAV_ITEMS)

    def test_get_visible_nav_items_with_github(self):
        """get_visible_nav_items includes GitHub items when enabled."""
        with patch.object(Sidebar, "compose", return_value=[]):
            sidebar = Sidebar(github_enabled=True)
            items = sidebar.get_visible_nav_items()
            assert len(items) == len(BASE_NAV_ITEMS) + len(GITHUB_NAV_ITEMS)
            # Check that GitHub items are included
            item_ids = [item.id for item in items]
            assert "github-issues" in item_ids
            assert "github-prs" in item_ids

    def test_get_visible_nav_items_with_gitlab(self):
        """get_visible_nav_items includes GitLab items when enabled."""
        with patch.object(Sidebar, "compose", return_value=[]):
            sidebar = Sidebar(gitlab_enabled=True)
            items = sidebar.get_visible_nav_items()
            assert len(items) == len(BASE_NAV_ITEMS) + len(GITLAB_NAV_ITEMS)
            item_ids = [item.id for item in items]
            assert "gitlab-issues" in item_ids
            assert "gitlab-merge-requests" in item_ids

    def test_get_visible_nav_items_with_both(self):
        """get_visible_nav_items includes all items when both enabled."""
        with patch.object(Sidebar, "compose", return_value=[]):
            sidebar = Sidebar(github_enabled=True, gitlab_enabled=True)
            items = sidebar.get_visible_nav_items()
            expected_count = (
                len(BASE_NAV_ITEMS) + len(GITHUB_NAV_ITEMS) + len(GITLAB_NAV_ITEMS)
            )
            assert len(items) == expected_count

    def test_select_view(self):
        """select_view updates active_view."""
        with patch.object(Sidebar, "compose", return_value=[]):
            sidebar = Sidebar()
            sidebar.post_message = MagicMock()
            sidebar.select_view("terminals")
            assert sidebar.active_view == "terminals"
            # Should post ViewSelected message
            sidebar.post_message.assert_called_once()

    def test_set_github_enabled(self):
        """set_github_enabled updates state."""
        with patch.object(Sidebar, "compose", return_value=[]):
            sidebar = Sidebar()
            sidebar.refresh = MagicMock()
            sidebar.set_github_enabled(True)
            assert sidebar.github_enabled is True
            sidebar.refresh.assert_called()

    def test_set_gitlab_enabled(self):
        """set_gitlab_enabled updates state."""
        with patch.object(Sidebar, "compose", return_value=[]):
            sidebar = Sidebar()
            sidebar.refresh = MagicMock()
            sidebar.set_gitlab_enabled(True)
            assert sidebar.gitlab_enabled is True
            sidebar.refresh.assert_called()


class TestSidebarMessages:
    """Tests for Sidebar message classes."""

    def test_view_selected_message(self):
        """ViewSelected message stores view correctly."""
        msg = Sidebar.ViewSelected("kanban")
        assert msg.view == "kanban"

    def test_settings_clicked_message(self):
        """SettingsClicked message can be created."""
        msg = Sidebar.SettingsClicked()
        assert msg is not None

    def test_new_task_clicked_message(self):
        """NewTaskClicked message can be created."""
        msg = Sidebar.NewTaskClicked()
        assert msg is not None


# ========================================
# TaskCard Tests
# ========================================

from widgets.task_card import (
    TaskCard,
    StatusBadge,
    MetadataBadge,
    SubtaskProgress,
    Task,
    Subtask,
    ExecutionProgress,
    TaskMetadata,
    format_relative_time,
    truncate_text,
    TASK_STATUS_LABELS,
    TASK_CATEGORY_LABELS,
    TASK_COMPLEXITY_LABELS,
)


class TestTaskCardHelpers:
    """Tests for TaskCard helper functions."""

    def test_truncate_text_short(self):
        """truncate_text returns short text unchanged."""
        text = "Short text"
        assert truncate_text(text, 50) == text

    def test_truncate_text_long(self):
        """truncate_text truncates long text with ellipsis."""
        text = "This is a very long text that should be truncated"
        result = truncate_text(text, 20)
        assert len(result) == 20
        assert result.endswith("...")

    def test_truncate_text_exact_length(self):
        """truncate_text handles exact length correctly."""
        text = "Exact"
        assert truncate_text(text, 5) == text

    def test_format_relative_time_just_now(self):
        """format_relative_time returns 'just now' for recent times."""
        now = datetime.now()
        result = format_relative_time(now)
        assert result == "just now"

    def test_format_relative_time_minutes(self):
        """format_relative_time returns minutes ago."""
        dt = datetime.now() - timedelta(minutes=5)
        result = format_relative_time(dt)
        assert "m ago" in result

    def test_format_relative_time_hours(self):
        """format_relative_time returns hours ago."""
        dt = datetime.now() - timedelta(hours=3)
        result = format_relative_time(dt)
        assert "h ago" in result

    def test_format_relative_time_days(self):
        """format_relative_time returns days ago."""
        dt = datetime.now() - timedelta(days=2)
        result = format_relative_time(dt)
        assert "d ago" in result

    def test_format_relative_time_weeks(self):
        """format_relative_time returns weeks ago."""
        dt = datetime.now() - timedelta(weeks=2)
        result = format_relative_time(dt)
        assert "w ago" in result


class TestTaskDataClasses:
    """Tests for Task-related dataclasses."""

    def test_subtask_initialization(self):
        """Subtask initializes correctly."""
        subtask = Subtask(
            id="st-1",
            title="Subtask 1",
            description="Description",
            status="pending",
        )
        assert subtask.id == "st-1"
        assert subtask.title == "Subtask 1"
        assert subtask.status == "pending"
        assert subtask.files == []

    def test_subtask_with_files(self):
        """Subtask can have files."""
        subtask = Subtask(
            id="st-1",
            title="Subtask 1",
            description="Description",
            status="pending",
            files=["file1.py", "file2.py"],
        )
        assert len(subtask.files) == 2

    def test_execution_progress_initialization(self):
        """ExecutionProgress initializes correctly."""
        progress = ExecutionProgress(
            phase="coding",
            phase_progress=50,
            overall_progress=25,
        )
        assert progress.phase == "coding"
        assert progress.phase_progress == 50
        assert progress.overall_progress == 25

    def test_task_metadata_initialization(self):
        """TaskMetadata initializes correctly."""
        metadata = TaskMetadata(
            category="feature",
            complexity="medium",
            priority="high",
            impact="high",
        )
        assert metadata.category == "feature"
        assert metadata.complexity == "medium"
        assert metadata.priority == "high"
        assert metadata.impact == "high"

    def test_task_initialization(self):
        """Task initializes correctly."""
        task = Task(
            id="task-001",
            spec_id="001-feature",
            project_id="project-1",
            title="Test Task",
            description="A test task",
            status="backlog",
        )
        assert task.id == "task-001"
        assert task.spec_id == "001-feature"
        assert task.status == "backlog"
        assert task.subtasks == []

    def test_task_with_subtasks(self):
        """Task can have subtasks."""
        task = Task(
            id="task-001",
            spec_id="001-feature",
            project_id="project-1",
            title="Test Task",
            description="A test task",
            status="in_progress",
            subtasks=[
                Subtask(id="st-1", title="Sub 1", description="Desc 1", status="completed"),
                Subtask(id="st-2", title="Sub 2", description="Desc 2", status="pending"),
            ],
        )
        assert len(task.subtasks) == 2


class TestStatusBadge:
    """Tests for StatusBadge widget."""

    def test_status_badge_initialization(self):
        """StatusBadge initializes with correct status class."""
        with patch.object(StatusBadge, "compose", return_value=[]):
            badge = StatusBadge("in_progress", "In Progress")
            assert badge.has_class("-in-progress")

    def test_status_badge_backlog(self):
        """StatusBadge applies backlog class."""
        with patch.object(StatusBadge, "compose", return_value=[]):
            badge = StatusBadge("backlog", "Planning")
            assert badge.has_class("-backlog")

    def test_status_badge_done(self):
        """StatusBadge applies done class."""
        with patch.object(StatusBadge, "compose", return_value=[]):
            badge = StatusBadge("done", "Done")
            assert badge.has_class("-done")


class TestMetadataBadge:
    """Tests for MetadataBadge widget."""

    def test_metadata_badge_category(self):
        """MetadataBadge handles category type."""
        with patch.object(MetadataBadge, "compose", return_value=[]):
            badge = MetadataBadge("category", "feature", "Feature")
            assert badge.has_class("-category")

    def test_metadata_badge_complexity(self):
        """MetadataBadge handles complexity type."""
        with patch.object(MetadataBadge, "compose", return_value=[]):
            badge = MetadataBadge("complexity", "medium", "Medium")
            assert badge.has_class("-complexity")
            assert badge.has_class("-complexity-medium")

    def test_metadata_badge_priority(self):
        """MetadataBadge handles priority type."""
        with patch.object(MetadataBadge, "compose", return_value=[]):
            badge = MetadataBadge("priority", "high", "High")
            assert badge.has_class("-priority")
            assert badge.has_class("-priority-high")


class TestTaskCard:
    """Tests for TaskCard widget."""

    @pytest.fixture
    def mock_task(self):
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
            metadata=TaskMetadata(
                category="feature",
                complexity="medium",
                priority="high",
            ),
        )

    def test_task_card_initialization(self, mock_task):
        """TaskCard initializes correctly."""
        with patch.object(TaskCard, "compose", return_value=[]):
            card = TaskCard(mock_task)
            assert card.task == mock_task
            assert card.is_selected is False
            assert card.is_stuck is False
            assert card.id == "task-card-task-001"

    def test_task_card_selected(self, mock_task):
        """TaskCard handles selected state."""
        with patch.object(TaskCard, "compose", return_value=[]):
            card = TaskCard(mock_task, is_selected=True)
            assert card.is_selected is True

    def test_task_card_stuck(self, mock_task):
        """TaskCard handles stuck state."""
        with patch.object(TaskCard, "compose", return_value=[]):
            card = TaskCard(mock_task, is_stuck=True)
            assert card.is_stuck is True

    def test_task_card_get_completed_subtasks(self, mock_task):
        """_get_completed_subtasks returns correct count."""
        with patch.object(TaskCard, "compose", return_value=[]):
            card = TaskCard(mock_task)
            assert card._get_completed_subtasks() == 1

    def test_task_card_get_status_label_backlog(self, mock_task):
        """_get_status_label returns correct label for backlog."""
        with patch.object(TaskCard, "compose", return_value=[]):
            card = TaskCard(mock_task)
            assert card._get_status_label() == "Planning"

    def test_task_card_get_status_label_stuck(self, mock_task):
        """_get_status_label returns 'Stuck' when stuck."""
        with patch.object(TaskCard, "compose", return_value=[]):
            card = TaskCard(mock_task, is_stuck=True)
            assert card._get_status_label() == "Stuck"

    def test_task_card_is_running_false(self, mock_task):
        """_is_running returns False for non-running tasks."""
        with patch.object(TaskCard, "compose", return_value=[]):
            card = TaskCard(mock_task)
            assert card._is_running() is False

    def test_task_card_is_running_true(self, mock_task):
        """_is_running returns True for in_progress tasks."""
        mock_task.status = "in_progress"
        with patch.object(TaskCard, "compose", return_value=[]):
            card = TaskCard(mock_task)
            assert card._is_running() is True

    def test_task_card_update_task(self, mock_task):
        """update_task updates the task data."""
        with patch.object(TaskCard, "compose", return_value=[]):
            card = TaskCard(mock_task)
            card.refresh = MagicMock()

            new_task = Task(
                id="task-001",
                spec_id="001-feature",
                project_id="project-1",
                title="Updated Title",
                description="Updated description",
                status="in_progress",
            )
            card.update_task(new_task)

            assert card.task.title == "Updated Title"
            assert card.task.status == "in_progress"
            card.refresh.assert_called()


class TestTaskCardMessages:
    """Tests for TaskCard message classes."""

    def test_selected_message(self):
        """Selected message stores task_id."""
        msg = TaskCard.Selected("task-001")
        assert msg.task_id == "task-001"

    def test_start_requested_message(self):
        """StartRequested message stores task_id."""
        msg = TaskCard.StartRequested("task-001")
        assert msg.task_id == "task-001"

    def test_stop_requested_message(self):
        """StopRequested message stores task_id."""
        msg = TaskCard.StopRequested("task-001")
        assert msg.task_id == "task-001"

    def test_recover_requested_message(self):
        """RecoverRequested message stores task_id."""
        msg = TaskCard.RecoverRequested("task-001")
        assert msg.task_id == "task-001"

    def test_archive_requested_message(self):
        """ArchiveRequested message stores task_id."""
        msg = TaskCard.ArchiveRequested("task-001")
        assert msg.task_id == "task-001"


# ========================================
# ProjectTabs Tests
# ========================================

from widgets.project_tabs import (
    ProjectTabs,
    ProjectTab,
    truncate_name,
)
from utils.backend import Project


class TestProjectTabsHelpers:
    """Tests for ProjectTabs helper functions."""

    def test_truncate_name_short(self):
        """truncate_name returns short name unchanged."""
        name = "Short"
        assert truncate_name(name, 20) == name

    def test_truncate_name_long(self):
        """truncate_name truncates long name with ellipsis."""
        name = "This is a very long project name"
        result = truncate_name(name, 20)
        assert len(result) == 20
        assert result.endswith("...")


class TestProjectTab:
    """Tests for ProjectTab widget."""

    @pytest.fixture
    def mock_project(self):
        """Create a mock project for testing."""
        return Project(
            id="project-1",
            name="Test Project",
            path="/path/to/project",
            auto_build_path="/path/to/project/.auto-claude",
            settings={},
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )

    def test_project_tab_initialization(self, mock_project):
        """ProjectTab initializes correctly."""
        with patch.object(ProjectTab, "compose", return_value=[]):
            tab = ProjectTab(mock_project, is_active=False, tab_index=0)
            assert tab.project == mock_project
            assert tab._is_active is False
            assert tab.tab_index == 0

    def test_project_tab_active(self, mock_project):
        """ProjectTab handles active state."""
        with patch.object(ProjectTab, "compose", return_value=[]):
            tab = ProjectTab(mock_project, is_active=True, tab_index=0)
            assert tab._is_active is True
            assert tab.has_class("-active")

    def test_project_tab_closeable(self, mock_project):
        """ProjectTab handles can_close state."""
        with patch.object(ProjectTab, "compose", return_value=[]):
            tab = ProjectTab(mock_project, can_close=True, tab_index=0)
            assert tab.can_close is True

    def test_project_tab_render(self, mock_project):
        """ProjectTab renders correctly."""
        with patch.object(ProjectTab, "compose", return_value=[]):
            tab = ProjectTab(mock_project, tab_index=0)
            rendered = tab.render()
            assert "[1]" in rendered  # Index hint
            assert "Test Project" in rendered

    def test_project_tab_is_active_property(self, mock_project):
        """ProjectTab is_active property works."""
        with patch.object(ProjectTab, "compose", return_value=[]):
            tab = ProjectTab(mock_project, is_active=False, tab_index=0)
            assert tab.is_active is False

            tab.is_active = True
            assert tab.is_active is True
            assert tab.has_class("-active")


class TestProjectTabs:
    """Tests for ProjectTabs widget."""

    @pytest.fixture
    def mock_projects(self):
        """Create mock projects for testing."""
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

    def test_project_tabs_initialization(self):
        """ProjectTabs initializes with empty state."""
        with patch.object(ProjectTabs, "compose", return_value=[]):
            tabs = ProjectTabs()
            assert tabs.projects == []
            assert tabs.active_project_id is None

    def test_project_tabs_with_projects(self, mock_projects):
        """ProjectTabs initializes with projects."""
        with patch.object(ProjectTabs, "compose", return_value=[]):
            tabs = ProjectTabs(projects=mock_projects, active_project_id="project-1")
            assert len(tabs.projects) == 2
            assert tabs.active_project_id == "project-1"

    def test_set_projects(self, mock_projects):
        """set_projects updates projects list."""
        with patch.object(ProjectTabs, "compose", return_value=[]):
            tabs = ProjectTabs()
            tabs.set_projects(mock_projects)
            assert len(tabs.projects) == 2

    def test_set_active_project(self, mock_projects):
        """set_active_project updates active project."""
        with patch.object(ProjectTabs, "compose", return_value=[]):
            tabs = ProjectTabs(projects=mock_projects)
            tabs.set_active_project("project-2")
            assert tabs.active_project_id == "project-2"

    def test_get_tab_count(self, mock_projects):
        """get_tab_count returns correct count."""
        with patch.object(ProjectTabs, "compose", return_value=[]):
            tabs = ProjectTabs(projects=mock_projects)
            assert tabs.get_tab_count() == 2

    def test_has_project_true(self, mock_projects):
        """has_project returns True for existing project."""
        with patch.object(ProjectTabs, "compose", return_value=[]):
            tabs = ProjectTabs(projects=mock_projects)
            assert tabs.has_project("project-1") is True

    def test_has_project_false(self, mock_projects):
        """has_project returns False for non-existing project."""
        with patch.object(ProjectTabs, "compose", return_value=[]):
            tabs = ProjectTabs(projects=mock_projects)
            assert tabs.has_project("project-999") is False

    def test_select_tab_by_index(self, mock_projects):
        """select_tab_by_index posts message for valid index."""
        with patch.object(ProjectTabs, "compose", return_value=[]):
            tabs = ProjectTabs(projects=mock_projects)
            tabs.post_message = MagicMock()

            tabs.select_tab_by_index(1)
            tabs.post_message.assert_called_once()
            # Verify the message contains the correct project ID
            call_args = tabs.post_message.call_args
            assert call_args[0][0].project_id == "project-2"

    def test_select_tab_by_index_invalid(self, mock_projects):
        """select_tab_by_index does nothing for invalid index."""
        with patch.object(ProjectTabs, "compose", return_value=[]):
            tabs = ProjectTabs(projects=mock_projects)
            tabs.post_message = MagicMock()

            tabs.select_tab_by_index(10)  # Invalid index
            tabs.post_message.assert_not_called()

    def test_close_active_tab(self, mock_projects):
        """close_active_tab posts message when multiple tabs."""
        with patch.object(ProjectTabs, "compose", return_value=[]):
            tabs = ProjectTabs(projects=mock_projects, active_project_id="project-1")
            tabs.post_message = MagicMock()

            tabs.close_active_tab()
            tabs.post_message.assert_called_once()

    def test_close_active_tab_single(self, mock_projects):
        """close_active_tab does nothing with single tab."""
        with patch.object(ProjectTabs, "compose", return_value=[]):
            tabs = ProjectTabs(
                projects=[mock_projects[0]],
                active_project_id="project-1"
            )
            tabs.post_message = MagicMock()

            tabs.close_active_tab()
            tabs.post_message.assert_not_called()


class TestProjectTabsMessages:
    """Tests for ProjectTabs message classes."""

    def test_tab_selected_message(self):
        """TabSelected message stores project_id."""
        msg = ProjectTabs.TabSelected("project-1")
        assert msg.project_id == "project-1"

    def test_tab_closed_message(self):
        """TabClosed message stores project_id."""
        msg = ProjectTabs.TabClosed("project-1")
        assert msg.project_id == "project-1"

    def test_add_project_clicked_message(self):
        """AddProjectClicked message can be created."""
        msg = ProjectTabs.AddProjectClicked()
        assert msg is not None


# ========================================
# Dialogs Tests
# ========================================

from widgets.dialogs import (
    AddProjectDialog,
    OpenProjectDialog,
    DirectoryInput,
)


class TestDirectoryInput:
    """Tests for DirectoryInput widget."""

    def test_directory_input_initialization(self):
        """DirectoryInput initializes correctly."""
        with patch.object(DirectoryInput, "compose", return_value=[]):
            input_widget = DirectoryInput(
                value="/path/to/dir",
                placeholder="Enter path...",
                id="dir-input"
            )
            assert input_widget._value == "/path/to/dir"
            assert input_widget._placeholder == "Enter path..."


class TestAddProjectDialog:
    """Tests for AddProjectDialog widget."""

    def test_add_project_dialog_initialization(self):
        """AddProjectDialog initializes correctly."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog(default_location="/home/user")
            assert dialog._default_location == "/home/user"
            assert dialog.step == "choose"
            assert dialog.project_name == ""
            assert dialog.init_git is True
            assert dialog.error is None
            assert dialog.is_creating is False

    def test_add_project_dialog_default_location(self):
        """AddProjectDialog uses home directory as default."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog()
            assert dialog._default_location == str(Path.home())

    def test_expand_path_home(self):
        """_expand_path expands ~ correctly."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog()
            expanded = dialog._expand_path("~/projects")
            assert expanded == os.path.expanduser("~/projects")

    def test_validate_new_project_empty_name(self):
        """_validate_new_project returns error for empty name."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog()
            dialog.project_name = ""
            dialog.project_location = "/some/path"
            error = dialog._validate_new_project()
            assert error is not None
            assert "name" in error.lower()

    def test_validate_new_project_empty_location(self):
        """_validate_new_project returns error for empty location."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog()
            dialog.project_name = "test-project"
            dialog.project_location = ""
            error = dialog._validate_new_project()
            assert error is not None
            assert "location" in error.lower()

    def test_validate_new_project_invalid_chars(self):
        """_validate_new_project returns error for invalid characters."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog()
            dialog.project_name = "test<project>"
            dialog.project_location = "/some/path"
            error = dialog._validate_new_project()
            assert error is not None
            assert "cannot contain" in error.lower()

    def test_validate_existing_project_not_exists(self):
        """_validate_existing_project returns error for non-existent path."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog()
            error = dialog._validate_existing_project("/nonexistent/path")
            assert error is not None
            assert "does not exist" in error.lower()

    def test_go_to_create_form(self):
        """_go_to_create_form changes step."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog()
            dialog.refresh = MagicMock()
            dialog.call_after_refresh = MagicMock()

            dialog._go_to_create_form()

            assert dialog.step == "create-form"
            assert dialog.error is None

    def test_go_back(self):
        """_go_back returns to choose step."""
        with patch.object(AddProjectDialog, "compose", return_value=[]):
            dialog = AddProjectDialog()
            dialog.step = "create-form"
            dialog.refresh = MagicMock()

            dialog._go_back()

            assert dialog.step == "choose"


class TestAddProjectDialogMessages:
    """Tests for AddProjectDialog message classes."""

    def test_project_opened_message(self):
        """ProjectOpened message stores path and needs_init."""
        msg = AddProjectDialog.ProjectOpened("/path/to/project", needs_init=True)
        assert msg.path == "/path/to/project"
        assert msg.needs_init is True

    def test_project_created_message(self):
        """ProjectCreated message stores path, name, and git_initialized."""
        msg = AddProjectDialog.ProjectCreated(
            path="/path/to/project",
            name="my-project",
            git_initialized=True
        )
        assert msg.path == "/path/to/project"
        assert msg.name == "my-project"
        assert msg.git_initialized is True


class TestOpenProjectDialog:
    """Tests for OpenProjectDialog widget."""

    def test_open_project_dialog_initialization(self):
        """OpenProjectDialog initializes correctly."""
        with patch.object(OpenProjectDialog, "compose", return_value=[]):
            dialog = OpenProjectDialog(initial_path="/home/user/project")
            assert dialog._initial_path == "/home/user/project"
            assert dialog.error is None

    def test_open_project_dialog_empty_path(self):
        """OpenProjectDialog handles empty initial path."""
        with patch.object(OpenProjectDialog, "compose", return_value=[]):
            dialog = OpenProjectDialog()
            assert dialog._initial_path == ""


# ========================================
# Forms Tests
# ========================================

from widgets.forms import (
    FormGroup,
    FormInput,
    FormSelect,
    FormSwitch,
    FormCheckbox,
    FormTextArea,
    SelectOption,
)


class TestSelectOption:
    """Tests for SelectOption dataclass."""

    def test_select_option_initialization(self):
        """SelectOption initializes correctly."""
        option = SelectOption(value="low", label="Low Priority")
        assert option.value == "low"
        assert option.label == "Low Priority"
        assert option.disabled is False

    def test_select_option_disabled(self):
        """SelectOption handles disabled state."""
        option = SelectOption(value="low", label="Low", disabled=True)
        assert option.disabled is True


class TestFormGroup:
    """Tests for FormGroup widget."""

    def test_form_group_initialization(self):
        """FormGroup initializes correctly."""
        with patch.object(FormGroup, "compose", return_value=[]):
            group = FormGroup(
                label="Test Label",
                hint="Test hint",
                required=True,
                error="Test error",
                disabled=True,
            )
            assert group._label == "Test Label"
            assert group._hint == "Test hint"
            assert group._required is True
            assert group._error == "Test error"
            assert group._disabled is True


class TestFormInput:
    """Tests for FormInput widget."""

    def test_form_input_initialization(self):
        """FormInput initializes correctly."""
        with patch.object(FormInput, "compose", return_value=[]):
            input_widget = FormInput(
                value="initial",
                placeholder="Enter text",
                label="Text Input",
                hint="Enter some text",
                required=True,
            )
            assert input_widget._initial_value == "initial"
            assert input_widget._placeholder == "Enter text"
            assert input_widget._label == "Text Input"
            assert input_widget._hint == "Enter some text"
            assert input_widget._required is True

    def test_form_input_password(self):
        """FormInput handles password mode."""
        with patch.object(FormInput, "compose", return_value=[]):
            input_widget = FormInput(password=True)
            assert input_widget._password is True

    def test_form_input_set_error(self):
        """set_error updates error state."""
        with patch.object(FormInput, "compose", return_value=[]):
            input_widget = FormInput()
            input_widget.refresh = MagicMock()

            input_widget.set_error("Required field")

            assert input_widget._error == "Required field"
            assert input_widget.has_class("-error")

    def test_form_input_clear_error(self):
        """set_error clears error when None."""
        with patch.object(FormInput, "compose", return_value=[]):
            input_widget = FormInput(error="Initial error")
            input_widget.refresh = MagicMock()

            input_widget.set_error(None)

            assert input_widget._error is None


class TestFormInputMessages:
    """Tests for FormInput message classes."""

    def test_changed_message(self):
        """Changed message stores widget and value."""
        with patch.object(FormInput, "compose", return_value=[]):
            widget = FormInput()
            msg = FormInput.Changed(widget, "new value")
            assert msg.widget == widget
            assert msg.value == "new value"

    def test_submitted_message(self):
        """Submitted message stores widget and value."""
        with patch.object(FormInput, "compose", return_value=[]):
            widget = FormInput()
            msg = FormInput.Submitted(widget, "submitted value")
            assert msg.widget == widget
            assert msg.value == "submitted value"


class TestFormSelect:
    """Tests for FormSelect widget."""

    def test_form_select_initialization(self):
        """FormSelect initializes correctly."""
        options = [
            SelectOption("low", "Low"),
            SelectOption("medium", "Medium"),
            SelectOption("high", "High"),
        ]
        with patch.object(FormSelect, "compose", return_value=[]):
            select = FormSelect(
                options=options,
                value="medium",
                label="Priority",
                prompt="Select priority",
            )
            assert len(select._options) == 3
            assert select._initial_value == "medium"
            assert select._label == "Priority"
            assert select._prompt == "Select priority"

    def test_form_select_tuple_options(self):
        """FormSelect handles tuple options."""
        options = [
            ("low", "Low"),
            ("medium", "Medium"),
        ]
        with patch.object(FormSelect, "compose", return_value=[]):
            select = FormSelect(options=options)
            assert len(select._options) == 2
            assert select._options[0].value == "low"
            assert select._options[0].label == "Low"

    def test_form_select_set_error(self):
        """set_error updates error state."""
        with patch.object(FormSelect, "compose", return_value=[]):
            select = FormSelect()
            select.refresh = MagicMock()

            select.set_error("Selection required")

            assert select._error == "Selection required"

    def test_form_select_update_options(self):
        """update_options updates available options."""
        with patch.object(FormSelect, "compose", return_value=[]):
            select = FormSelect(options=[("a", "A")])
            select.refresh = MagicMock()

            new_options = [("b", "B"), ("c", "C")]
            select.update_options(new_options)

            assert len(select._options) == 2
            assert select._options[0].value == "b"


class TestFormSelectMessages:
    """Tests for FormSelect message classes."""

    def test_changed_message(self):
        """Changed message stores widget and value."""
        with patch.object(FormSelect, "compose", return_value=[]):
            widget = FormSelect()
            msg = FormSelect.Changed(widget, "selected_value")
            assert msg.widget == widget
            assert msg.value == "selected_value"


class TestFormSwitch:
    """Tests for FormSwitch widget."""

    def test_form_switch_initialization(self):
        """FormSwitch initializes correctly."""
        with patch.object(FormSwitch, "compose", return_value=[]):
            switch = FormSwitch(
                value=True,
                label="Enable feature",
                description="Turn this feature on or off",
                disabled=False,
            )
            assert switch._initial_value is True
            assert switch._label == "Enable feature"
            assert switch._description == "Turn this feature on or off"
            assert switch._disabled is False

    def test_form_switch_disabled(self):
        """FormSwitch handles disabled state."""
        with patch.object(FormSwitch, "compose", return_value=[]):
            switch = FormSwitch(disabled=True)
            assert switch._disabled is True


class TestFormSwitchMessages:
    """Tests for FormSwitch message classes."""

    def test_changed_message(self):
        """Changed message stores widget and value."""
        with patch.object(FormSwitch, "compose", return_value=[]):
            widget = FormSwitch()
            msg = FormSwitch.Changed(widget, True)
            assert msg.widget == widget
            assert msg.value is True


class TestFormCheckbox:
    """Tests for FormCheckbox widget."""

    def test_form_checkbox_initialization(self):
        """FormCheckbox initializes correctly."""
        with patch.object(FormCheckbox, "compose", return_value=[]):
            checkbox = FormCheckbox(
                value=True,
                label="Accept terms",
                description="I agree to the terms",
                disabled=False,
            )
            assert checkbox._initial_value is True
            assert checkbox._label == "Accept terms"
            assert checkbox._description == "I agree to the terms"
            assert checkbox._disabled is False

    def test_form_checkbox_disabled(self):
        """FormCheckbox handles disabled state."""
        with patch.object(FormCheckbox, "compose", return_value=[]):
            checkbox = FormCheckbox(disabled=True)
            assert checkbox._disabled is True


class TestFormCheckboxMessages:
    """Tests for FormCheckbox message classes."""

    def test_changed_message(self):
        """Changed message stores widget and value."""
        with patch.object(FormCheckbox, "compose", return_value=[]):
            widget = FormCheckbox()
            msg = FormCheckbox.Changed(widget, True)
            assert msg.widget == widget
            assert msg.value is True


class TestFormTextArea:
    """Tests for FormTextArea widget."""

    def test_form_textarea_initialization(self):
        """FormTextArea initializes correctly."""
        with patch.object(FormTextArea, "compose", return_value=[]):
            textarea = FormTextArea(
                value="Initial text",
                placeholder="Enter description...",
                label="Description",
                hint="Supports markdown",
                height=10,
            )
            assert textarea._initial_value == "Initial text"
            assert textarea._placeholder == "Enter description..."
            assert textarea._label == "Description"
            assert textarea._hint == "Supports markdown"
            assert textarea._height == 10


class TestFormTextAreaMessages:
    """Tests for FormTextArea message classes."""

    def test_changed_message(self):
        """Changed message stores widget and value."""
        with patch.object(FormTextArea, "compose", return_value=[]):
            widget = FormTextArea()
            msg = FormTextArea.Changed(widget, "new text content")
            assert msg.widget == widget
            assert msg.value == "new text content"
