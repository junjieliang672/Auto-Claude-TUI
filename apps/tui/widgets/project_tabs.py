"""
Project Tabs Widget - Tab bar for displaying open projects.

This widget provides a tab bar for managing multiple open projects,
matching the React ProjectTabBar.tsx component with:
- Display of open projects as tabs
- Tab selection and switching
- Tab closing functionality
- Keyboard navigation (Ctrl/Cmd+1-9, Ctrl/Cmd+Tab, Ctrl/Cmd+W)
- Add project button
"""

from __future__ import annotations

from typing import List, Optional

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Button, Static

from utils.backend import Project


def truncate_name(name: str, max_length: int = 20) -> str:
    """Truncate a project name with ellipsis if too long.

    Args:
        name: The name to truncate.
        max_length: Maximum length before truncation.

    Returns:
        Truncated name with ellipsis if needed.
    """
    if len(name) <= max_length:
        return name
    return name[: max_length - 3] + "..."


class ProjectTab(Static):
    """A single project tab in the tab bar.

    Displays the project name with a close button (when closeable).
    """

    DEFAULT_CSS = """
    ProjectTab {
        width: auto;
        height: 3;
        padding: 0 1;
        margin-right: 1;
        background: $surface;
        border: solid $border;
        content-align: left middle;
    }

    ProjectTab:hover {
        background: $surface-lighten-1;
    }

    ProjectTab.-active {
        background: $accent;
        border: solid $primary;
    }

    ProjectTab .tab-content {
        width: auto;
        height: 3;
    }

    ProjectTab .tab-name {
        min-width: 8;
        max-width: 20;
        height: 1;
    }

    ProjectTab .tab-index {
        color: $text-muted;
        margin-right: 1;
    }

    ProjectTab .close-btn {
        width: 3;
        height: 1;
        min-width: 3;
        margin-left: 1;
        background: transparent;
        border: none;
        color: $text-muted;
    }

    ProjectTab .close-btn:hover {
        color: $error;
        background: $error-muted;
    }

    ProjectTab.-active .close-btn:hover {
        background: $error-muted;
    }
    """

    def __init__(
        self,
        project: Project,
        is_active: bool = False,
        can_close: bool = True,
        tab_index: int = 0,
        **kwargs,
    ) -> None:
        """Initialize the project tab.

        Args:
            project: The project data.
            is_active: Whether this tab is currently active.
            can_close: Whether this tab can be closed.
            tab_index: The index of this tab (0-based, for keyboard shortcuts).
            **kwargs: Additional arguments passed to Static.
        """
        super().__init__(**kwargs)
        self.project = project
        self._is_active = is_active
        self.can_close = can_close
        self.tab_index = tab_index
        self.set_class(is_active, "-active")

    def compose(self) -> ComposeResult:
        """Compose the tab content."""
        with Horizontal(classes="tab-content"):
            # Show tab index as shortcut hint (1-9)
            if self.tab_index < 9:
                yield Static(f"[{self.tab_index + 1}]", classes="tab-index")
            yield Static(truncate_name(self.project.name), classes="tab-name")
            if self.can_close:
                yield Button("×", classes="close-btn", id=f"close-{self.project.id}")

    def render(self) -> str:
        """Render the tab as a single line."""
        index_hint = f"[{self.tab_index + 1}] " if self.tab_index < 9 else ""
        close_hint = " ×" if self.can_close else ""
        return f" {index_hint}{truncate_name(self.project.name)}{close_hint} "

    async def on_click(self, event) -> None:
        """Handle click events - select this tab."""
        # Don't trigger select if close button was clicked
        if event.button == 0:  # Left click
            self.post_message(ProjectTabs.TabSelected(self.project.id))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle close button press.

        Args:
            event: The button pressed event.
        """
        event.stop()  # Prevent click from bubbling
        if event.button.id and event.button.id.startswith("close-"):
            self.post_message(ProjectTabs.TabClosed(self.project.id))

    @property
    def is_active(self) -> bool:
        """Get the active state."""
        return self._is_active

    @is_active.setter
    def is_active(self, value: bool) -> None:
        """Set the active state and update classes."""
        self._is_active = value
        self.set_class(value, "-active")


class ProjectTabs(Widget):
    """Tab bar widget for managing open projects.

    Provides project tab management with:
    - Visual tabs for each open project
    - Active tab highlighting
    - Tab close functionality
    - Add project button
    - Keyboard navigation support

    Attributes:
        projects: List of open projects to display as tabs.
        active_project_id: ID of the currently active project.
    """

    DEFAULT_CSS = """
    ProjectTabs {
        width: 100%;
        height: 3;
        background: $surface;
        border-bottom: solid $border;
    }

    ProjectTabs #tabs-container {
        width: 1fr;
        height: 3;
        overflow-x: auto;
    }

    ProjectTabs #tabs-actions {
        width: auto;
        height: 3;
        padding: 0 1;
    }

    ProjectTabs #btn-add-project {
        width: auto;
        min-width: 3;
        height: 3;
        background: $primary;
        color: $primary-foreground;
    }

    ProjectTabs #btn-add-project:hover {
        background: $primary-lighten-1;
    }
    """

    # Reactive attributes
    projects: List[Project] = reactive(list, init=False)
    active_project_id: Optional[str] = reactive(None, init=False)

    class TabSelected(Message):
        """Message sent when a tab is selected."""

        def __init__(self, project_id: str) -> None:
            self.project_id = project_id
            super().__init__()

    class TabClosed(Message):
        """Message sent when a tab close is requested."""

        def __init__(self, project_id: str) -> None:
            self.project_id = project_id
            super().__init__()

    class AddProjectClicked(Message):
        """Message sent when add project button is clicked."""

        pass

    def __init__(
        self,
        projects: Optional[List[Project]] = None,
        active_project_id: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize the project tabs widget.

        Args:
            projects: Initial list of open projects.
            active_project_id: ID of the initially active project.
            **kwargs: Additional arguments passed to Widget.
        """
        super().__init__(**kwargs)
        self.projects = list(projects) if projects else []
        self.active_project_id = active_project_id

    def compose(self) -> ComposeResult:
        """Create child widgets for the tab bar."""
        with Horizontal(id="tabs-container"):
            for index, project in enumerate(self.projects):
                is_active = project.id == self.active_project_id
                can_close = len(self.projects) > 1
                yield ProjectTab(
                    project,
                    is_active=is_active,
                    can_close=can_close,
                    tab_index=index,
                    id=f"tab-{project.id}",
                )

        with Horizontal(id="tabs-actions"):
            yield Button("+", id="btn-add-project", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events.

        Args:
            event: The button pressed event.
        """
        if event.button.id == "btn-add-project":
            self.post_message(self.AddProjectClicked())

    def watch_active_project_id(
        self, old_value: Optional[str], new_value: Optional[str]
    ) -> None:
        """React to active project changes.

        Args:
            old_value: The previous active project ID.
            new_value: The new active project ID.
        """
        if not self.is_mounted:
            return

        try:
            # Deactivate old tab
            if old_value:
                try:
                    old_tab = self.query_one(f"#tab-{old_value}", ProjectTab)
                    old_tab.is_active = False
                except Exception:
                    pass

            # Activate new tab
            if new_value:
                try:
                    new_tab = self.query_one(f"#tab-{new_value}", ProjectTab)
                    new_tab.is_active = True
                except Exception:
                    pass
        except Exception:
            pass

    def watch_projects(
        self, old_value: List[Project], new_value: List[Project]
    ) -> None:
        """React to projects list changes.

        Args:
            old_value: The previous projects list.
            new_value: The new projects list.
        """
        if not self.is_mounted:
            return

        # Need to rebuild tabs when projects change
        # Use call_later to avoid issues during reactive updates
        self.call_later(self._rebuild_tabs)

    def _rebuild_tabs(self) -> None:
        """Rebuild the tabs container with current projects."""
        try:
            container = self.query_one("#tabs-container", Horizontal)
            container.remove_children()

            for index, project in enumerate(self.projects):
                is_active = project.id == self.active_project_id
                can_close = len(self.projects) > 1
                container.mount(
                    ProjectTab(
                        project,
                        is_active=is_active,
                        can_close=can_close,
                        tab_index=index,
                        id=f"tab-{project.id}",
                    )
                )
        except Exception:
            pass

    # ========================================
    # Public Methods
    # ========================================

    def set_projects(self, projects: List[Project]) -> None:
        """Set the projects list.

        Args:
            projects: List of projects to display as tabs.
        """
        self.projects = list(projects)

    def set_active_project(self, project_id: Optional[str]) -> None:
        """Set the active project.

        Args:
            project_id: ID of the project to make active.
        """
        self.active_project_id = project_id

    def select_tab_by_index(self, index: int) -> None:
        """Select a tab by its index.

        Args:
            index: Zero-based index of the tab to select.
        """
        if 0 <= index < len(self.projects):
            project_id = self.projects[index].id
            self.post_message(self.TabSelected(project_id))

    def select_next_tab(self) -> None:
        """Select the next tab (wrapping around)."""
        if not self.projects or not self.active_project_id:
            return

        current_index = next(
            (i for i, p in enumerate(self.projects) if p.id == self.active_project_id),
            -1,
        )
        if current_index >= 0:
            next_index = (current_index + 1) % len(self.projects)
            self.select_tab_by_index(next_index)

    def select_previous_tab(self) -> None:
        """Select the previous tab (wrapping around)."""
        if not self.projects or not self.active_project_id:
            return

        current_index = next(
            (i for i, p in enumerate(self.projects) if p.id == self.active_project_id),
            -1,
        )
        if current_index >= 0:
            prev_index = (current_index - 1 + len(self.projects)) % len(self.projects)
            self.select_tab_by_index(prev_index)

    def close_active_tab(self) -> None:
        """Close the currently active tab (if more than one tab exists)."""
        if self.active_project_id and len(self.projects) > 1:
            self.post_message(self.TabClosed(self.active_project_id))

    def get_tab_count(self) -> int:
        """Get the number of tabs.

        Returns:
            Number of project tabs.
        """
        return len(self.projects)

    def has_project(self, project_id: str) -> bool:
        """Check if a project is in the tabs.

        Args:
            project_id: Project ID to check.

        Returns:
            True if the project has an open tab.
        """
        return any(p.id == project_id for p in self.projects)
