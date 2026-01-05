"""
Welcome Screen - Displayed when no project is selected.

This screen provides the initial landing page with:
- Hero section with welcome message
- Action buttons for New Project and Open Project
- Recent projects list sorted by last updated
- Empty state when no projects exist

Equivalent to: apps/frontend/src/renderer/components/WelcomeScreen.tsx
"""

from __future__ import annotations

from datetime import datetime
from typing import Callable, List, Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, VerticalScroll
from textual.message import Message
from textual.reactive import reactive
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import Button, Static

from utils.backend import Project


def format_relative_time(date: datetime) -> str:
    """Format a datetime as relative time (e.g., "5 minutes ago").

    Args:
        date: The datetime to format.

    Returns:
        Human-readable relative time string.
    """
    now = datetime.now()
    diff = now - date
    diff_mins = int(diff.total_seconds() / 60)
    diff_hours = diff_mins // 60
    diff_days = diff_hours // 24

    if diff_mins < 1:
        return "just now"
    elif diff_mins < 60:
        return f"{diff_mins}m ago"
    elif diff_hours < 24:
        return f"{diff_hours}h ago"
    elif diff_days < 7:
        return f"{diff_days}d ago"
    else:
        return date.strftime("%b %d, %Y")


def truncate_path(path: str, max_length: int = 50) -> str:
    """Truncate a file path for display.

    Args:
        path: The path to truncate.
        max_length: Maximum length before truncation.

    Returns:
        Truncated path with ellipsis if needed.
    """
    if len(path) <= max_length:
        return path
    # Keep the end of the path (most relevant part)
    return "..." + path[-(max_length - 3):]


class RecentProjectItem(Widget):
    """A single project item in the recent projects list."""

    DEFAULT_CSS = """
    RecentProjectItem {
        width: 100%;
        height: auto;
        min-height: 4;
        padding: 1;
        margin-bottom: 1;
        background: $surface;
        border: solid $border;
    }

    RecentProjectItem:hover {
        background: $accent;
        border: solid $primary;
    }

    RecentProjectItem:focus {
        background: $accent;
        border: solid $primary;
    }

    RecentProjectItem .project-header {
        width: 100%;
        height: 1;
        layout: horizontal;
    }

    RecentProjectItem .project-icon {
        width: 3;
        content-align: center middle;
        color: $primary;
    }

    RecentProjectItem .project-name {
        width: 1fr;
        text-style: bold;
    }

    RecentProjectItem .project-badge {
        width: auto;
        padding: 0 1;
        background: $success-muted;
        color: $success;
    }

    RecentProjectItem .project-meta {
        width: 100%;
        height: 1;
        margin-left: 3;
        layout: horizontal;
    }

    RecentProjectItem .project-path {
        width: 1fr;
        color: $text-muted;
    }

    RecentProjectItem .project-time {
        width: auto;
        color: $text-muted;
    }
    """

    class Selected(Message):
        """Message sent when a project is selected."""

        def __init__(self, project_id: str) -> None:
            self.project_id = project_id
            super().__init__()

    def __init__(self, project: Project, **kwargs) -> None:
        """Initialize the project item.

        Args:
            project: The project data.
            **kwargs: Additional arguments passed to Widget.
        """
        super().__init__(**kwargs)
        self.project = project
        self.can_focus = True

    def compose(self) -> ComposeResult:
        """Compose the project item content."""
        with Container(classes="project-header"):
            yield Static("📁", classes="project-icon")
            yield Static(self.project.name, classes="project-name")
            if self.project.auto_build_path:
                yield Static("Initialized", classes="project-badge")

        with Container(classes="project-meta"):
            yield Static(
                truncate_path(self.project.path),
                classes="project-path",
            )
            yield Static(
                format_relative_time(self.project.updated_at),
                classes="project-time",
            )

    async def on_click(self, event) -> None:
        """Handle click events."""
        self.post_message(self.Selected(self.project.id))

    async def on_key(self, event) -> None:
        """Handle key events."""
        if event.key == "enter":
            self.post_message(self.Selected(self.project.id))
            event.stop()


class EmptyProjectsState(Static):
    """Empty state displayed when no projects exist."""

    DEFAULT_CSS = """
    EmptyProjectsState {
        width: 100%;
        height: auto;
        min-height: 10;
        padding: 2 4;
        border: dashed $border;
        background: $surface-darken-1;
        content-align: center middle;
    }

    EmptyProjectsState .empty-icon {
        width: 100%;
        text-align: center;
        color: $text-muted;
        margin-bottom: 1;
    }

    EmptyProjectsState .empty-title {
        width: 100%;
        text-align: center;
        text-style: bold;
    }

    EmptyProjectsState .empty-description {
        width: 100%;
        text-align: center;
        color: $text-muted;
        margin-top: 1;
    }
    """

    def compose(self) -> ComposeResult:
        """Compose the empty state content."""
        yield Static("📁", classes="empty-icon")
        yield Static("No Projects Yet", classes="empty-title")
        yield Static(
            "Create a new project or open an existing folder to get started",
            classes="empty-description",
        )


class WelcomeScreen(Screen):
    """Welcome screen displayed when no project is selected.

    Provides options to:
    - Create a new project
    - Open an existing project
    - Select from recent projects

    Attributes:
        projects: List of available projects.
    """

    BINDINGS = [
        Binding("n", "new_project", "New Project", show=True),
        Binding("o", "open_project", "Open Project", show=True),
        Binding("up", "focus_previous", "Previous", show=False),
        Binding("down", "focus_next", "Next", show=False),
        Binding("enter", "select_focused", "Select", show=False),
        Binding("r", "refresh", "Refresh", show=True),
    ]

    DEFAULT_CSS = """
    WelcomeScreen {
        layout: vertical;
        align: center middle;
        background: $background;
    }

    WelcomeScreen #welcome-container {
        width: 80;
        max-width: 100%;
        height: auto;
        padding: 2;
    }

    /* Hero Section */
    WelcomeScreen #hero-section {
        width: 100%;
        height: auto;
        content-align: center middle;
        margin-bottom: 2;
    }

    WelcomeScreen #hero-title {
        width: 100%;
        text-align: center;
        text-style: bold;
    }

    WelcomeScreen #hero-subtitle {
        width: 100%;
        text-align: center;
        color: $text-muted;
        margin-top: 1;
    }

    /* Action Buttons */
    WelcomeScreen #action-buttons {
        width: 100%;
        height: 3;
        content-align: center middle;
        margin-bottom: 2;
    }

    WelcomeScreen #action-buttons Button {
        min-width: 20;
        margin: 0 1;
    }

    /* Recent Projects Section */
    WelcomeScreen #recent-section {
        width: 100%;
        height: auto;
        max-height: 24;
        border: solid $border;
        background: $surface-darken-1;
    }

    WelcomeScreen #recent-header {
        width: 100%;
        height: 3;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $border;
        content-align: left middle;
    }

    WelcomeScreen #recent-header .header-icon {
        color: $text-muted;
        margin-right: 1;
    }

    WelcomeScreen #recent-header .header-title {
        color: $text-muted;
        text-style: bold;
    }

    WelcomeScreen #recent-list {
        width: 100%;
        height: auto;
        max-height: 20;
        padding: 1;
    }

    /* Status Hint */
    WelcomeScreen #status-hint {
        width: 100%;
        height: 1;
        margin-top: 2;
        text-align: center;
        color: $text-muted;
    }
    """

    # Reactive state
    projects: List[Project] = reactive(list, init=False)

    class NewProjectRequested(Message):
        """Message sent when new project is requested."""

        pass

    class OpenProjectRequested(Message):
        """Message sent when open project is requested."""

        pass

    class ProjectSelected(Message):
        """Message sent when a project is selected."""

        def __init__(self, project_id: str) -> None:
            self.project_id = project_id
            super().__init__()

    class RefreshRequested(Message):
        """Message sent when refresh is requested."""

        pass

    def __init__(
        self,
        projects: Optional[List[Project]] = None,
        on_new_project: Optional[Callable[[], None]] = None,
        on_open_project: Optional[Callable[[], None]] = None,
        on_select_project: Optional[Callable[[str], None]] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the welcome screen.

        Args:
            projects: Initial list of projects.
            on_new_project: Callback when new project is requested.
            on_open_project: Callback when open project is requested.
            on_select_project: Callback when a project is selected.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self._projects = list(projects) if projects else []
        self._on_new_project = on_new_project
        self._on_open_project = on_open_project
        self._on_select_project = on_select_project

    @property
    def recent_projects(self) -> List[Project]:
        """Get projects sorted by most recently updated.

        Returns:
            List of projects sorted by updated_at (newest first).
        """
        sorted_projects = sorted(
            self._projects,
            key=lambda p: p.updated_at,
            reverse=True,
        )
        return sorted_projects[:10]  # Limit to 10 most recent

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        with Container(id="welcome-container"):
            # Hero Section
            with Container(id="hero-section"):
                yield Static("🚀 Welcome to Auto Claude", id="hero-title")
                yield Static(
                    "Build software with AI-powered autonomous coding agents",
                    id="hero-subtitle",
                )

            # Action Buttons
            with Horizontal(id="action-buttons"):
                yield Button(
                    "📁 New Project",
                    id="btn-new-project",
                    variant="primary",
                )
                yield Button(
                    "📂 Open Project",
                    id="btn-open-project",
                    variant="default",
                )

            # Recent Projects Section or Empty State
            if self._projects:
                with Container(id="recent-section"):
                    with Container(id="recent-header"):
                        yield Static("🕐", classes="header-icon")
                        yield Static("Recent Projects", classes="header-title")

                    with VerticalScroll(id="recent-list"):
                        for project in self.recent_projects:
                            yield RecentProjectItem(
                                project,
                                id=f"project-{project.id}",
                            )
            else:
                yield EmptyProjectsState()

            # Status Hint
            yield Static(
                "Press [n] New Project | [o] Open Project | [↑↓] Navigate | [Enter] Select",
                id="status-hint",
            )

    # ========================================
    # Actions
    # ========================================

    def action_new_project(self) -> None:
        """Request new project creation."""
        if self._on_new_project:
            self._on_new_project()
        self.post_message(self.NewProjectRequested())

    def action_open_project(self) -> None:
        """Request open project dialog."""
        if self._on_open_project:
            self._on_open_project()
        self.post_message(self.OpenProjectRequested())

    def action_focus_previous(self) -> None:
        """Focus previous item in the list."""
        self.focus_previous()

    def action_focus_next(self) -> None:
        """Focus next item in the list."""
        self.focus_next()

    def action_select_focused(self) -> None:
        """Select the currently focused project."""
        focused = self.focused
        if isinstance(focused, RecentProjectItem):
            self._select_project(focused.project.id)

    def action_refresh(self) -> None:
        """Request refresh of projects list."""
        self.post_message(self.RefreshRequested())

    # ========================================
    # Event Handlers
    # ========================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events."""
        if event.button.id == "btn-new-project":
            self.action_new_project()
        elif event.button.id == "btn-open-project":
            self.action_open_project()

    def on_recent_project_item_selected(
        self, event: RecentProjectItem.Selected
    ) -> None:
        """Handle project selection from recent list."""
        self._select_project(event.project_id)

    def _select_project(self, project_id: str) -> None:
        """Handle project selection.

        Args:
            project_id: ID of the selected project.
        """
        if self._on_select_project:
            self._on_select_project(project_id)
        self.post_message(self.ProjectSelected(project_id))

    # ========================================
    # Public API
    # ========================================

    def set_projects(self, projects: List[Project]) -> None:
        """Update the projects list.

        Args:
            projects: New list of projects.
        """
        self._projects = list(projects)
        # Rebuild the UI to show new projects
        self.call_later(self._rebuild_projects_list)

    def _rebuild_projects_list(self) -> None:
        """Rebuild the recent projects list."""
        try:
            # Remove existing recent section or empty state
            for widget in self.query("EmptyProjectsState"):
                widget.remove()

            try:
                recent_section = self.query_one("#recent-section", Container)
                recent_section.remove()
            except Exception:
                pass

            # Get the container to add new content
            container = self.query_one("#welcome-container", Container)

            # Find status hint to insert before it
            status_hint = self.query_one("#status-hint", Static)

            if self._projects:
                # Create new recent section
                recent_section = Container(id="recent-section")
                container.mount(recent_section, before=status_hint)

                # Add header
                header = Container(id="recent-header")
                recent_section.mount(header)
                header.mount(Static("🕐", classes="header-icon"))
                header.mount(Static("Recent Projects", classes="header-title"))

                # Add projects list
                projects_list = VerticalScroll(id="recent-list")
                recent_section.mount(projects_list)

                for project in self.recent_projects:
                    projects_list.mount(
                        RecentProjectItem(
                            project,
                            id=f"project-{project.id}",
                        )
                    )
            else:
                # Show empty state
                container.mount(EmptyProjectsState(), before=status_hint)

        except Exception:
            pass

    def get_project_count(self) -> int:
        """Get the number of projects.

        Returns:
            Number of available projects.
        """
        return len(self._projects)

    def has_projects(self) -> bool:
        """Check if there are any projects.

        Returns:
            True if there are projects available.
        """
        return len(self._projects) > 0
