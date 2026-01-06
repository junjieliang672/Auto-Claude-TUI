"""
Sidebar Widget - Navigation sidebar for Auto Claude TUI.

This widget provides the main navigation interface matching the React
Sidebar.tsx component, including navigation items, shortcuts, and
actions for settings and new task creation.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional, Literal

from textual.app import ComposeResult
from textual.containers import Container, Vertical, VerticalScroll
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Button, Label, Static


# Type alias for sidebar views matching React frontend
SidebarView = Literal[
    "kanban",
    "terminals",
    "roadmap",
    "context",
    "ideation",
    "github-issues",
    "gitlab-issues",
    "github-prs",
    "gitlab-merge-requests",
    "changelog",
    "insights",
    "worktrees",
    "agent-tools",
]


@dataclass
class NavItem:
    """Navigation item configuration."""

    id: SidebarView
    label: str
    icon: str  # Unicode/emoji icon for TUI
    shortcut: Optional[str] = None


# Base nav items always shown (matching Sidebar.tsx baseNavItems)
BASE_NAV_ITEMS: List[NavItem] = [
    NavItem(id="kanban", label="Kanban", icon="▦", shortcut="K"),
    NavItem(id="terminals", label="Terminals", icon="⌨", shortcut="A"),
    NavItem(id="insights", label="Insights", icon="✨", shortcut="N"),
    NavItem(id="roadmap", label="Roadmap", icon="🗺", shortcut="D"),
    NavItem(id="ideation", label="Ideation", icon="💡", shortcut="I"),
    NavItem(id="changelog", label="Changelog", icon="📄", shortcut="L"),
    NavItem(id="context", label="Context", icon="📖", shortcut="C"),
    NavItem(id="agent-tools", label="Agent Tools", icon="🔧", shortcut="M"),
    NavItem(id="worktrees", label="Worktrees", icon="⎇", shortcut="W"),
]

# GitHub nav items shown when GitHub is enabled
GITHUB_NAV_ITEMS: List[NavItem] = [
    NavItem(id="github-issues", label="GitHub Issues", icon="⚫", shortcut="G"),
    NavItem(id="github-prs", label="GitHub PRs", icon="⤴", shortcut="P"),
]

# GitLab nav items shown when GitLab is enabled
GITLAB_NAV_ITEMS: List[NavItem] = [
    NavItem(id="gitlab-issues", label="GitLab Issues", icon="🦊", shortcut="B"),
    NavItem(id="gitlab-merge-requests", label="GitLab MRs", icon="⤵", shortcut="R"),
]


class NavButton(Static):
    """A navigation button in the sidebar.

    Displays an icon, label, and optional keyboard shortcut.
    """

    DEFAULT_CSS = """
    NavButton {
        width: 100%;
        height: 3;
        padding: 0 1;
        content-align: left middle;
    }

    NavButton:hover {
        background: $surface-lighten-1;
    }

    NavButton.-active {
        background: $accent;
        color: $text;
    }

    NavButton.-disabled {
        opacity: 0.5;
    }

    NavButton .shortcut {
        dock: right;
        width: 3;
        color: $text-muted;
    }
    """

    def __init__(
        self,
        item: NavItem,
        active: bool = False,
        disabled: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the nav button.

        Args:
            item: The navigation item configuration.
            active: Whether this button represents the active view.
            disabled: Whether the button is disabled.
            **kwargs: Additional arguments passed to Static.
        """
        self.item = item
        super().__init__(**kwargs)
        self.set_class(active, "-active")
        self.set_class(disabled, "-disabled")

    def compose(self) -> ComposeResult:
        """Compose the button content."""
        shortcut_text = f"[{self.item.shortcut}]" if self.item.shortcut else ""
        label_text = f"{self.item.icon}  {self.item.label}"

        # Right-pad label to push shortcut to the right
        yield Static(label_text, classes="label")
        if shortcut_text:
            yield Static(shortcut_text, classes="shortcut")

    def render(self) -> str:
        """Render the button as a single line."""
        shortcut_text = f"[{self.item.shortcut}]" if self.item.shortcut else "   "
        return f" {self.item.icon}  {self.item.label:<16} {shortcut_text}"

    async def on_click(self) -> None:
        """Handle click events."""
        if not self.has_class("-disabled"):
            self.post_message(Sidebar.ViewSelected(self.item.id))


class Sidebar(Widget):
    """Navigation sidebar widget.

    Provides main application navigation with:
    - Navigation items for each view
    - Keyboard shortcuts displayed
    - Active view highlighting
    - Settings and New Task buttons
    - GitHub/GitLab items conditionally shown

    Attributes:
        active_view: The currently active view ID.
        github_enabled: Whether GitHub integration is enabled.
        gitlab_enabled: Whether GitLab integration is enabled.
        project_selected: Whether a project is currently selected.
    """

    DEFAULT_CSS = """
    Sidebar {
        width: 28;
        height: 100%;
        background: $surface;
        border-right: solid $primary-background;
    }

    Sidebar #sidebar-header {
        height: 3;
        padding: 0 1;
        content-align: center middle;
        background: $surface;
        border-bottom: solid $primary-background;
    }

    Sidebar #sidebar-header Label {
        text-style: bold;
        color: $primary;
    }

    Sidebar #nav-section-label {
        padding: 1 1 0 1;
        color: $text-muted;
        text-style: bold;
    }

    Sidebar #nav-container {
        height: 1fr;
    }

    Sidebar #sidebar-footer {
        height: auto;
        padding: 1;
        border-top: solid $primary-background;
    }

    Sidebar #sidebar-footer Button {
        width: 100%;
        margin-bottom: 1;
    }

    Sidebar #sidebar-footer #btn-new-task {
        margin-bottom: 0;
    }
    """

    # Reactive attributes
    active_view: SidebarView = reactive("kanban")
    github_enabled: bool = reactive(False)
    gitlab_enabled: bool = reactive(False)
    project_selected: bool = reactive(False)

    class ViewSelected(Message):
        """Message sent when a view is selected."""

        def __init__(self, view: SidebarView) -> None:
            self.view = view
            super().__init__()

    class SettingsClicked(Message):
        """Message sent when settings button is clicked."""

        pass

    class NewTaskClicked(Message):
        """Message sent when new task button is clicked."""

        pass

    def __init__(
        self,
        active_view: SidebarView = "kanban",
        github_enabled: bool = False,
        gitlab_enabled: bool = False,
        project_selected: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the sidebar.

        Args:
            active_view: The currently active view.
            github_enabled: Whether GitHub integration is enabled.
            gitlab_enabled: Whether GitLab integration is enabled.
            project_selected: Whether a project is selected.
            **kwargs: Additional arguments passed to Widget.
        """
        super().__init__(**kwargs)
        self.active_view = active_view
        self.github_enabled = github_enabled
        self.gitlab_enabled = gitlab_enabled
        self.project_selected = project_selected

    def get_visible_nav_items(self) -> List[NavItem]:
        """Get the list of visible navigation items based on configuration.

        Returns:
            List of NavItem objects that should be displayed.
        """
        items = list(BASE_NAV_ITEMS)

        if self.github_enabled:
            items.extend(GITHUB_NAV_ITEMS)

        if self.gitlab_enabled:
            items.extend(GITLAB_NAV_ITEMS)

        return items

    def compose(self) -> ComposeResult:
        """Create child widgets for the sidebar."""
        # Header
        with Container(id="sidebar-header"):
            yield Label("Auto Claude")

        # Navigation section
        yield Static("PROJECT", id="nav-section-label")

        # NOTE: can_focus=False prevents this from capturing keyboard events
        # This allows app-level navigation shortcuts (k, a, n, etc.) to work
        with VerticalScroll(id="nav-container", can_focus=False):
            for item in self.get_visible_nav_items():
                is_active = item.id == self.active_view
                is_disabled = not self.project_selected
                yield NavButton(
                    item,
                    active=is_active,
                    disabled=is_disabled,
                    id=f"nav-{item.id}",
                )

        # Footer with actions
        with Container(id="sidebar-footer"):
            yield Button("⚙  Settings", id="btn-settings", variant="default")
            yield Button(
                "+  New Task",
                id="btn-new-task",
                variant="primary",
                disabled=not self.project_selected,
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events.

        Args:
            event: The button pressed event.
        """
        if event.button.id == "btn-settings":
            self.post_message(self.SettingsClicked())
        elif event.button.id == "btn-new-task":
            self.post_message(self.NewTaskClicked())

    def watch_active_view(self, old_view: SidebarView, new_view: SidebarView) -> None:
        """React to active view changes.

        Args:
            old_view: The previous active view.
            new_view: The new active view.
        """
        # Don't update if widget hasn't been mounted yet
        if not self.is_mounted:
            return

        # Update button states
        try:
            if old_view:
                old_button = self.query_one(f"#nav-{old_view}", NavButton)
                old_button.remove_class("-active")

            new_button = self.query_one(f"#nav-{new_view}", NavButton)
            new_button.add_class("-active")
        except Exception:
            # Buttons may not exist yet during initialization
            pass

    def watch_project_selected(self, old_value: bool, new_value: bool) -> None:
        """React to project selection changes.

        Args:
            old_value: Previous selection state.
            new_value: New selection state.
        """
        # Don't update if widget hasn't been mounted yet
        if not self.is_mounted:
            return

        try:
            # Update disabled state on all nav buttons
            for item in self.get_visible_nav_items():
                button = self.query_one(f"#nav-{item.id}", NavButton)
                button.set_class(not new_value, "-disabled")

            # Update new task button
            new_task_btn = self.query_one("#btn-new-task", Button)
            new_task_btn.disabled = not new_value
        except Exception:
            # Buttons may not exist yet during initialization
            pass

    def select_view(self, view: SidebarView) -> None:
        """Programmatically select a view.

        Args:
            view: The view ID to select.
        """
        self.active_view = view
        self.post_message(self.ViewSelected(view))

    def set_github_enabled(self, enabled: bool) -> None:
        """Enable or disable GitHub integration items.

        Args:
            enabled: Whether GitHub is enabled.
        """
        self.github_enabled = enabled
        # Would need to refresh the widget to add/remove items
        self.refresh()

    def set_gitlab_enabled(self, enabled: bool) -> None:
        """Enable or disable GitLab integration items.

        Args:
            enabled: Whether GitLab is enabled.
        """
        self.gitlab_enabled = enabled
        # Would need to refresh the widget to add/remove items
        self.refresh()
