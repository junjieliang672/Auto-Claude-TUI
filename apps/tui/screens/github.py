"""
GitHub Screen - View GitHub Issues and Pull Requests.

This screen provides GitHub integration views matching the React components:
- GitHub Issues list with filtering and selection
- Pull Requests list with review status
- Issue/PR detail view with metadata
- Empty states for not connected / no items

Equivalent to: apps/frontend/src/renderer/components/GitHubIssues.tsx
              apps/frontend/src/renderer/components/github-prs/GitHubPRs.tsx
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Dict, List, Literal, Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, VerticalScroll
from textual.message import Message
from textual.reactive import reactive
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import (
    Button,
    Input,
    Label,
    Static,
    TabbedContent,
    TabPane,
)


# Type aliases matching React frontend types
GitHubIssueState = Literal["open", "closed"]
GitHubPRState = Literal["open", "closed", "merged"]


# Constants matching React frontend
GITHUB_ISSUE_STATE_LABELS: Dict[str, str] = {
    "open": "Open",
    "closed": "Closed",
}

GITHUB_PR_STATE_LABELS: Dict[str, str] = {
    "open": "Open",
    "closed": "Closed",
    "merged": "Merged",
}

GITHUB_COMPLEXITY_LABELS: Dict[str, str] = {
    "simple": "Simple",
    "standard": "Standard",
    "complex": "Complex",
}


@dataclass
class GitHubLabel:
    """GitHub label data structure."""

    id: int
    name: str
    color: str
    description: Optional[str] = None


@dataclass
class GitHubUser:
    """GitHub user data structure."""

    login: str
    avatar_url: Optional[str] = None


@dataclass
class GitHubMilestone:
    """GitHub milestone data structure."""

    id: int
    title: str
    state: Literal["open", "closed"] = "open"


@dataclass
class GitHubIssue:
    """GitHub issue data structure."""

    id: int
    number: int
    title: str
    state: GitHubIssueState
    author: GitHubUser
    body: Optional[str] = None
    labels: List[GitHubLabel] = field(default_factory=list)
    assignees: List[GitHubUser] = field(default_factory=list)
    milestone: Optional[GitHubMilestone] = None
    created_at: str = ""
    updated_at: str = ""
    closed_at: Optional[str] = None
    comments_count: int = 0
    url: str = ""
    html_url: str = ""
    repo_full_name: str = ""


@dataclass
class GitHubPR:
    """GitHub pull request data structure."""

    id: int
    number: int
    title: str
    state: GitHubPRState
    author: GitHubUser
    head_ref_name: str
    base_ref_name: str
    body: Optional[str] = None
    labels: List[GitHubLabel] = field(default_factory=list)
    assignees: List[GitHubUser] = field(default_factory=list)
    additions: int = 0
    deletions: int = 0
    created_at: str = ""
    updated_at: str = ""
    merged_at: Optional[str] = None
    url: str = ""
    html_url: str = ""


@dataclass
class GitHubSyncStatus:
    """GitHub sync status data structure."""

    connected: bool
    repo_full_name: Optional[str] = None
    repo_description: Optional[str] = None
    issue_count: Optional[int] = None
    last_synced_at: Optional[str] = None
    error: Optional[str] = None


def truncate_text(text: str, max_length: int = 50) -> str:
    """Truncate text with ellipsis if too long.

    Args:
        text: Text to truncate.
        max_length: Maximum length before truncation.

    Returns:
        Truncated text with ellipsis if needed.
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


def format_relative_time(date_str: str) -> str:
    """Format a date string as relative time.

    Args:
        date_str: ISO date string.

    Returns:
        Relative time string (e.g., "2h ago", "3d ago").
    """
    try:
        date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        now = datetime.now(date.tzinfo)
        diff = now - date
        seconds = diff.total_seconds()

        if seconds < 60:
            return "just now"
        elif seconds < 3600:
            mins = int(seconds / 60)
            return f"{mins}m ago"
        elif seconds < 86400:
            hours = int(seconds / 3600)
            return f"{hours}h ago"
        elif seconds < 604800:
            days = int(seconds / 86400)
            return f"{days}d ago"
        elif seconds < 2592000:
            weeks = int(seconds / 604800)
            return f"{weeks}w ago"
        else:
            return date.strftime("%b %d")
    except Exception:
        return date_str


class StateBadge(Static):
    """Badge for displaying issue/PR state."""

    DEFAULT_CSS = """
    StateBadge {
        padding: 0 1;
        height: 1;
        min-width: 6;
        text-align: center;
    }

    StateBadge.-open {
        background: $success;
        color: $success-foreground;
    }

    StateBadge.-closed {
        background: $error;
        color: $error-foreground;
    }

    StateBadge.-merged {
        background: $purple;
        color: $purple-foreground;
    }
    """

    def __init__(self, state: str, **kwargs) -> None:
        """Initialize the state badge.

        Args:
            state: The state value (open, closed, merged).
            **kwargs: Additional arguments.
        """
        label = GITHUB_ISSUE_STATE_LABELS.get(state) or GITHUB_PR_STATE_LABELS.get(state, state.title())
        super().__init__(label, **kwargs)
        self.add_class(f"-{state}")


class LabelBadge(Static):
    """Badge for displaying a GitHub label."""

    DEFAULT_CSS = """
    LabelBadge {
        padding: 0 1;
        height: 1;
        margin-right: 1;
    }
    """

    def __init__(self, label: GitHubLabel, **kwargs) -> None:
        """Initialize the label badge.

        Args:
            label: The GitHub label.
            **kwargs: Additional arguments.
        """
        super().__init__(label.name, **kwargs)
        # Note: Textual CSS doesn't support dynamic colors easily
        # In a real implementation, you might use inline styles


class IssueListItem(Widget):
    """List item widget for displaying a GitHub issue."""

    DEFAULT_CSS = """
    IssueListItem {
        width: 100%;
        height: auto;
        min-height: 4;
        background: $surface;
        padding: 1;
        margin-bottom: 1;
        border: solid $border;
    }

    IssueListItem:hover {
        background: $surface-lighten-1;
    }

    IssueListItem:focus {
        border: solid $primary;
    }

    IssueListItem.-selected {
        border: solid $primary;
        background: $accent;
    }

    IssueListItem .issue-header {
        layout: horizontal;
        height: auto;
        margin-bottom: 1;
    }

    IssueListItem .issue-number {
        color: $text-muted;
        margin-right: 1;
    }

    IssueListItem .issue-title {
        width: 1fr;
        text-style: bold;
    }

    IssueListItem .issue-meta {
        layout: horizontal;
        height: 1;
        color: $text-muted;
    }

    IssueListItem .issue-meta > * {
        margin-right: 2;
    }

    IssueListItem .issue-labels {
        layout: horizontal;
        height: auto;
        margin-top: 1;
    }
    """

    is_selected: bool = reactive(False)

    class Selected(Message):
        """Message sent when issue is selected."""

        def __init__(self, issue_number: int) -> None:
            self.issue_number = issue_number
            super().__init__()

    class InvestigateRequested(Message):
        """Message sent when investigate is requested."""

        def __init__(self, issue_number: int) -> None:
            self.issue_number = issue_number
            super().__init__()

    def __init__(
        self,
        issue: GitHubIssue,
        is_selected: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the issue list item.

        Args:
            issue: The issue data.
            is_selected: Whether this item is selected.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.issue = issue
        self.is_selected = is_selected
        self.can_focus = True

    def compose(self) -> ComposeResult:
        """Compose the issue item content."""
        # Header with number and state
        with Horizontal(classes="issue-header"):
            yield Static(f"#{self.issue.number}", classes="issue-number")
            yield StateBadge(self.issue.state)

        # Title
        yield Static(truncate_text(self.issue.title, 60), classes="issue-title")

        # Meta info
        with Horizontal(classes="issue-meta"):
            yield Static(f"@{self.issue.author.login}")
            yield Static(format_relative_time(self.issue.created_at))
            if self.issue.comments_count > 0:
                yield Static(f"💬 {self.issue.comments_count}")

        # Labels
        if self.issue.labels:
            with Horizontal(classes="issue-labels"):
                for label in self.issue.labels[:3]:
                    yield LabelBadge(label)
                if len(self.issue.labels) > 3:
                    yield Static(f"+{len(self.issue.labels) - 3}", classes="more-labels")

    def on_mount(self) -> None:
        """Update classes on mount."""
        self._update_classes()

    def _update_classes(self) -> None:
        """Update CSS classes based on state."""
        self.set_class(self.is_selected, "-selected")

    def watch_is_selected(self, value: bool) -> None:
        """React to selection changes."""
        self.set_class(value, "-selected")

    def on_click(self) -> None:
        """Handle click - select the issue."""
        self.post_message(self.Selected(self.issue.number))


class PRListItem(Widget):
    """List item widget for displaying a GitHub PR."""

    DEFAULT_CSS = """
    PRListItem {
        width: 100%;
        height: auto;
        min-height: 5;
        background: $surface;
        padding: 1;
        margin-bottom: 1;
        border: solid $border;
    }

    PRListItem:hover {
        background: $surface-lighten-1;
    }

    PRListItem:focus {
        border: solid $primary;
    }

    PRListItem.-selected {
        border: solid $primary;
        background: $accent;
    }

    PRListItem .pr-header {
        layout: horizontal;
        height: auto;
        margin-bottom: 1;
    }

    PRListItem .pr-number {
        color: $text-muted;
        margin-right: 1;
    }

    PRListItem .pr-title {
        width: 1fr;
        text-style: bold;
    }

    PRListItem .pr-branch {
        padding: 0 1;
        background: $muted;
        color: $text-muted;
        margin-left: 1;
    }

    PRListItem .pr-meta {
        layout: horizontal;
        height: 1;
        color: $text-muted;
    }

    PRListItem .pr-meta > * {
        margin-right: 2;
    }

    PRListItem .pr-diff {
        margin-top: 1;
    }

    PRListItem .pr-diff .additions {
        color: $success;
    }

    PRListItem .pr-diff .deletions {
        color: $error;
    }
    """

    is_selected: bool = reactive(False)

    class Selected(Message):
        """Message sent when PR is selected."""

        def __init__(self, pr_number: int) -> None:
            self.pr_number = pr_number
            super().__init__()

    class ReviewRequested(Message):
        """Message sent when review is requested."""

        def __init__(self, pr_number: int) -> None:
            self.pr_number = pr_number
            super().__init__()

    def __init__(
        self,
        pr: GitHubPR,
        is_selected: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the PR list item.

        Args:
            pr: The PR data.
            is_selected: Whether this item is selected.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.pr = pr
        self.is_selected = is_selected
        self.can_focus = True

    def compose(self) -> ComposeResult:
        """Compose the PR item content."""
        # Header with number and state
        with Horizontal(classes="pr-header"):
            yield Static(f"#{self.pr.number}", classes="pr-number")
            yield StateBadge(self.pr.state)
            yield Static(self.pr.head_ref_name, classes="pr-branch")

        # Title
        yield Static(truncate_text(self.pr.title, 55), classes="pr-title")

        # Meta info
        with Horizontal(classes="pr-meta"):
            yield Static(f"@{self.pr.author.login}")
            yield Static(format_relative_time(self.pr.updated_at))

        # Diff stats
        with Horizontal(classes="pr-diff"):
            yield Static(f"+{self.pr.additions}", classes="additions")
            yield Static(f"-{self.pr.deletions}", classes="deletions")

    def on_mount(self) -> None:
        """Update classes on mount."""
        self._update_classes()

    def _update_classes(self) -> None:
        """Update CSS classes based on state."""
        self.set_class(self.is_selected, "-selected")

    def watch_is_selected(self, value: bool) -> None:
        """React to selection changes."""
        self.set_class(value, "-selected")

    def on_click(self) -> None:
        """Handle click - select the PR."""
        self.post_message(self.Selected(self.pr.number))


class IssueDetailPanel(Widget):
    """Panel for displaying issue details."""

    DEFAULT_CSS = """
    IssueDetailPanel {
        width: 100%;
        height: 100%;
        background: $surface;
        padding: 1;
    }

    IssueDetailPanel .detail-header {
        layout: horizontal;
        height: 3;
        margin-bottom: 1;
        border-bottom: solid $border;
    }

    IssueDetailPanel .detail-header .detail-number {
        color: $text-muted;
        margin-right: 1;
    }

    IssueDetailPanel .detail-title {
        text-style: bold;
        margin-bottom: 1;
    }

    IssueDetailPanel .detail-meta {
        layout: horizontal;
        height: auto;
        color: $text-muted;
        margin-bottom: 1;
    }

    IssueDetailPanel .detail-meta > * {
        margin-right: 2;
    }

    IssueDetailPanel .detail-labels {
        layout: horizontal;
        height: auto;
        margin-bottom: 1;
    }

    IssueDetailPanel .detail-body {
        background: $background;
        padding: 1;
        margin: 1 0;
        border: solid $border;
    }

    IssueDetailPanel .detail-section {
        margin-top: 1;
        padding-top: 1;
        border-top: solid $border;
    }

    IssueDetailPanel .section-title {
        text-style: bold;
        margin-bottom: 1;
    }

    IssueDetailPanel .detail-actions {
        layout: horizontal;
        height: 3;
        margin-top: 2;
    }

    IssueDetailPanel .detail-actions Button {
        margin-right: 1;
    }
    """

    class InvestigateRequested(Message):
        """Message sent when investigate is requested."""

        def __init__(self, issue_number: int) -> None:
            self.issue_number = issue_number
            super().__init__()

    class ViewTaskRequested(Message):
        """Message sent when view task is requested."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    def __init__(
        self,
        issue: GitHubIssue,
        linked_task_id: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize the detail panel.

        Args:
            issue: The issue to display.
            linked_task_id: ID of linked task if any.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.issue = issue
        self.linked_task_id = linked_task_id

    def compose(self) -> ComposeResult:
        """Compose the panel content."""
        # Header with state and number
        with Horizontal(classes="detail-header"):
            yield StateBadge(self.issue.state)
            yield Static(f"#{self.issue.number}", classes="detail-number")

        # Title
        yield Static(self.issue.title, classes="detail-title")

        # Meta
        with Horizontal(classes="detail-meta"):
            yield Static(f"👤 {self.issue.author.login}")
            yield Static(f"📅 {format_relative_time(self.issue.created_at)}")
            if self.issue.comments_count > 0:
                yield Static(f"💬 {self.issue.comments_count}")

        # Labels
        if self.issue.labels:
            with Horizontal(classes="detail-labels"):
                for label in self.issue.labels:
                    yield LabelBadge(label)

        # Body
        with Container(classes="detail-body"):
            if self.issue.body:
                yield Static(truncate_text(self.issue.body, 500))
            else:
                yield Static("No description provided.", classes="text-muted")

        # Assignees
        if self.issue.assignees:
            with Container(classes="detail-section"):
                yield Static("Assignees", classes="section-title")
                for assignee in self.issue.assignees:
                    yield Static(f"• {assignee.login}")

        # Milestone
        if self.issue.milestone:
            with Container(classes="detail-section"):
                yield Static("Milestone", classes="section-title")
                yield Static(self.issue.milestone.title)

        # Actions
        with Horizontal(classes="detail-actions"):
            if self.linked_task_id:
                yield Button("View Task", id="btn-view-task", variant="primary")
            else:
                yield Button("Create Task", id="btn-create-task", variant="primary")
            yield Button("Open in GitHub", id="btn-open-github", variant="default")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-create-task":
            self.post_message(self.InvestigateRequested(self.issue.number))
        elif event.button.id == "btn-view-task" and self.linked_task_id:
            self.post_message(self.ViewTaskRequested(self.linked_task_id))


class EmptyGitHubState(Widget):
    """Empty state widget for GitHub integration."""

    DEFAULT_CSS = """
    EmptyGitHubState {
        width: 100%;
        height: 100%;
        content-align: center middle;
    }

    EmptyGitHubState .empty-container {
        width: auto;
        max-width: 60;
        height: auto;
        background: $surface;
        border: solid $border;
        padding: 3;
        text-align: center;
    }

    EmptyGitHubState .empty-icon {
        text-align: center;
        color: $text-muted;
        margin-bottom: 1;
    }

    EmptyGitHubState .empty-title {
        text-style: bold;
        text-align: center;
        margin-bottom: 1;
    }

    EmptyGitHubState .empty-description {
        color: $text-muted;
        text-align: center;
        margin-bottom: 2;
    }

    EmptyGitHubState Button {
        margin: 0 auto;
    }
    """

    class OpenSettingsRequested(Message):
        """Message sent when open settings is requested."""

        pass

    def __init__(
        self,
        message: str = "No items found",
        description: str = "",
        show_settings_button: bool = False,
        **kwargs,
    ) -> None:
        """Initialize empty state.

        Args:
            message: Main message to display.
            description: Additional description.
            show_settings_button: Whether to show settings button.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._message = message
        self._description = description
        self._show_settings_button = show_settings_button

    def compose(self) -> ComposeResult:
        """Compose the empty state."""
        with Container(classes="empty-container"):
            yield Static("🐙", classes="empty-icon")
            yield Static(self._message, classes="empty-title")
            if self._description:
                yield Static(self._description, classes="empty-description")
            if self._show_settings_button:
                yield Button(
                    "Open Settings",
                    id="btn-settings",
                    variant="primary",
                )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press."""
        if event.button.id == "btn-settings":
            self.post_message(self.OpenSettingsRequested())


class NotConnectedState(Widget):
    """Not connected state widget."""

    DEFAULT_CSS = """
    NotConnectedState {
        width: 100%;
        height: 100%;
        content-align: center middle;
    }

    NotConnectedState .not-connected-container {
        width: auto;
        max-width: 60;
        height: auto;
        background: $surface;
        border: solid $border;
        padding: 3;
        text-align: center;
    }

    NotConnectedState .not-connected-icon {
        text-align: center;
        color: $text-muted;
        margin-bottom: 1;
    }

    NotConnectedState .not-connected-title {
        text-style: bold;
        text-align: center;
        margin-bottom: 1;
    }

    NotConnectedState .not-connected-error {
        color: $error;
        text-align: center;
        margin-bottom: 2;
    }

    NotConnectedState .not-connected-hint {
        color: $text-muted;
        text-align: center;
        margin-bottom: 2;
    }

    NotConnectedState Button {
        margin: 0 auto;
    }
    """

    class OpenSettingsRequested(Message):
        """Message sent when open settings is requested."""

        pass

    def __init__(self, error: Optional[str] = None, **kwargs) -> None:
        """Initialize not connected state.

        Args:
            error: Error message if any.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._error = error

    def compose(self) -> ComposeResult:
        """Compose the not connected state."""
        with Container(classes="not-connected-container"):
            yield Static("🔌", classes="not-connected-icon")
            yield Static("GitHub Not Connected", classes="not-connected-title")
            if self._error:
                yield Static(self._error, classes="not-connected-error")
            yield Static(
                "Configure your GitHub connection in settings to view issues and PRs.",
                classes="not-connected-hint",
            )
            yield Button(
                "Open Settings",
                id="btn-settings",
                variant="primary",
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press."""
        if event.button.id == "btn-settings":
            self.post_message(self.OpenSettingsRequested())


class GitHubScreen(Screen):
    """GitHub screen for viewing Issues and Pull Requests.

    Provides views of GitHub integration with:
    - Issues: List of repository issues
    - Pull Requests: List of repository PRs
    - Details: Selected item details

    Attributes:
        sync_status: Current sync status.
        issues: List of GitHub issues.
        prs: List of GitHub PRs.
        selected_issue_number: Currently selected issue.
        selected_pr_number: Currently selected PR.
    """

    BINDINGS = [
        Binding("escape", "exit", "Exit", show=True),
        Binding("r", "refresh", "Refresh", show=True),
        Binding("s", "open_settings", "Settings", show=True),
        Binding("up", "previous_item", "Previous", show=False),
        Binding("down", "next_item", "Next", show=False),
        Binding("enter", "select_item", "Select", show=False),
        Binding("1", "switch_tab('issues')", "Issues", show=False),
        Binding("2", "switch_tab('prs')", "PRs", show=False),
        Binding("f", "toggle_filter", "Filter", show=True),
    ]

    DEFAULT_CSS = """
    GitHubScreen {
        layout: vertical;
        background: $background;
    }

    GitHubScreen #github-header {
        height: 3;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    GitHubScreen #github-header #header-title {
        width: 1fr;
        content-align: left middle;
        text-style: bold;
    }

    GitHubScreen #github-header .header-info {
        width: auto;
        content-align: right middle;
        color: $text-muted;
        margin-right: 2;
    }

    GitHubScreen #github-header .header-actions {
        width: auto;
        layout: horizontal;
    }

    GitHubScreen #github-header Button {
        margin-left: 1;
        min-width: 8;
    }

    GitHubScreen #github-content {
        height: 1fr;
    }

    GitHubScreen TabbedContent {
        height: 100%;
    }

    GitHubScreen TabPane {
        padding: 0;
    }

    GitHubScreen .tab-content {
        height: 100%;
        layout: horizontal;
    }

    GitHubScreen .list-panel {
        width: 50%;
        height: 100%;
        border-right: solid $border;
    }

    GitHubScreen .list-header {
        height: 3;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    GitHubScreen .list-header .list-title {
        width: 1fr;
        content-align: left middle;
    }

    GitHubScreen .list-header .list-count {
        width: auto;
        color: $text-muted;
        content-align: right middle;
    }

    GitHubScreen .list-filter {
        height: 3;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $border;
        display: none;
    }

    GitHubScreen .list-filter.-visible {
        display: block;
    }

    GitHubScreen .list-content {
        height: 1fr;
        padding: 1;
    }

    GitHubScreen .detail-panel {
        width: 50%;
        height: 100%;
    }

    GitHubScreen .status-hint {
        height: 1;
        padding: 0 1;
        background: $surface;
        color: $text-muted;
        text-align: center;
    }
    """

    # Reactive state
    active_tab: str = reactive("issues")
    selected_issue_number: Optional[int] = reactive(None)
    selected_pr_number: Optional[int] = reactive(None)
    show_filter: bool = reactive(False)
    filter_state: str = reactive("open")
    search_query: str = reactive("")

    class RefreshRequested(Message):
        """Message sent when refresh is requested."""

        pass

    class OpenSettingsRequested(Message):
        """Message sent when open settings is requested."""

        pass

    class InvestigateRequested(Message):
        """Message sent when investigate issue is requested."""

        def __init__(self, issue_number: int) -> None:
            self.issue_number = issue_number
            super().__init__()

    class ReviewPRRequested(Message):
        """Message sent when PR review is requested."""

        def __init__(self, pr_number: int) -> None:
            self.pr_number = pr_number
            super().__init__()

    class ViewTaskRequested(Message):
        """Message sent when view task is requested."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    def __init__(
        self,
        sync_status: Optional[GitHubSyncStatus] = None,
        issues: Optional[List[GitHubIssue]] = None,
        prs: Optional[List[GitHubPR]] = None,
        issue_to_task_map: Optional[Dict[int, str]] = None,
        on_refresh: Optional[Callable[[], None]] = None,
        on_open_settings: Optional[Callable[[], None]] = None,
        on_investigate: Optional[Callable[[int], None]] = None,
        on_view_task: Optional[Callable[[str], None]] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the GitHub screen.

        Args:
            sync_status: Current sync status.
            issues: List of GitHub issues.
            prs: List of GitHub PRs.
            issue_to_task_map: Map of issue numbers to task IDs.
            on_refresh: Callback when refresh is requested.
            on_open_settings: Callback when settings is requested.
            on_investigate: Callback when investigate is requested.
            on_view_task: Callback when view task is requested.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self._sync_status = sync_status
        self._issues = issues or []
        self._prs = prs or []
        self._issue_to_task_map = issue_to_task_map or {}
        self._on_refresh = on_refresh
        self._on_open_settings = on_open_settings
        self._on_investigate = on_investigate
        self._on_view_task = on_view_task

    @property
    def sync_status(self) -> Optional[GitHubSyncStatus]:
        """Get the sync status."""
        return self._sync_status

    @sync_status.setter
    def sync_status(self, value: Optional[GitHubSyncStatus]) -> None:
        """Set the sync status and refresh."""
        self._sync_status = value
        self.refresh()

    @property
    def issues(self) -> List[GitHubIssue]:
        """Get the issues list."""
        return self._issues

    @issues.setter
    def issues(self, value: List[GitHubIssue]) -> None:
        """Set the issues list and refresh."""
        self._issues = value
        self.refresh()

    @property
    def prs(self) -> List[GitHubPR]:
        """Get the PRs list."""
        return self._prs

    @prs.setter
    def prs(self, value: List[GitHubPR]) -> None:
        """Set the PRs list and refresh."""
        self._prs = value
        self.refresh()

    def _get_filtered_issues(self) -> List[GitHubIssue]:
        """Get filtered issues based on current filters.

        Returns:
            Filtered list of issues.
        """
        filtered = self._issues

        # Filter by state
        if self.filter_state != "all":
            filtered = [i for i in filtered if i.state == self.filter_state]

        # Filter by search query
        if self.search_query:
            query = self.search_query.lower()
            filtered = [
                i for i in filtered
                if query in i.title.lower() or (i.body and query in i.body.lower())
            ]

        return filtered

    def _get_filtered_prs(self) -> List[GitHubPR]:
        """Get filtered PRs based on current filters.

        Returns:
            Filtered list of PRs.
        """
        filtered = self._prs

        # Filter by state
        if self.filter_state != "all":
            filtered = [p for p in filtered if p.state == self.filter_state]

        # Filter by search query
        if self.search_query:
            query = self.search_query.lower()
            filtered = [
                p for p in filtered
                if query in p.title.lower() or (p.body and query in p.body.lower())
            ]

        return filtered

    def _get_selected_issue(self) -> Optional[GitHubIssue]:
        """Get the currently selected issue.

        Returns:
            Selected issue or None.
        """
        if not self.selected_issue_number:
            return None

        for issue in self._issues:
            if issue.number == self.selected_issue_number:
                return issue
        return None

    def _get_selected_pr(self) -> Optional[GitHubPR]:
        """Get the currently selected PR.

        Returns:
            Selected PR or None.
        """
        if not self.selected_pr_number:
            return None

        for pr in self._prs:
            if pr.number == self.selected_pr_number:
                return pr
        return None

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        # Not connected state
        if not self._sync_status or not self._sync_status.connected:
            error = self._sync_status.error if self._sync_status else None
            yield NotConnectedState(error=error, id="not-connected")
            return

        # Header
        with Container(id="github-header"):
            yield Static("🐙 GitHub", id="header-title")
            if self._sync_status.repo_full_name:
                yield Static(
                    self._sync_status.repo_full_name,
                    classes="header-info",
                )
            with Container(classes="header-actions"):
                yield Button("Refresh", id="btn-refresh", variant="default")
                yield Button("Settings", id="btn-settings", variant="default")

        # Main content with tabs
        with Container(id="github-content"):
            with TabbedContent(id="github-tabs"):
                # Issues tab
                with TabPane("Issues", id="tab-issues"):
                    yield self._compose_issues_tab()

                # PRs tab
                with TabPane("Pull Requests", id="tab-prs"):
                    yield self._compose_prs_tab()

        # Status hint
        yield Static(
            "↑ ↓ Navigate | Enter Select | r Refresh | f Filter | 1 Issues | 2 PRs",
            classes="status-hint",
        )

    def _compose_issues_tab(self) -> Widget:
        """Compose the issues tab content."""
        filtered_issues = self._get_filtered_issues()
        open_count = len([i for i in self._issues if i.state == "open"])

        container = Container(classes="tab-content")

        # List panel
        list_panel = Container(classes="list-panel", id="issues-list-panel")

        # List header
        list_header = Container(classes="list-header")
        list_header.compose_add_child(Static(f"📋 Issues", classes="list-title"))
        list_header.compose_add_child(Static(f"{open_count} open", classes="list-count"))
        list_panel.compose_add_child(list_header)

        # Filter bar (hidden by default)
        filter_bar = Container(classes="list-filter", id="issues-filter")
        filter_bar.compose_add_child(Input(placeholder="Search issues...", id="issues-search"))
        list_panel.compose_add_child(filter_bar)

        # List content
        list_content = VerticalScroll(classes="list-content")
        if filtered_issues:
            for issue in filtered_issues:
                is_selected = issue.number == self.selected_issue_number
                list_content.compose_add_child(
                    IssueListItem(issue, is_selected=is_selected, id=f"issue-{issue.number}")
                )
        else:
            list_content.compose_add_child(
                EmptyGitHubState(message="No issues found", description="")
            )
        list_panel.compose_add_child(list_content)
        container.compose_add_child(list_panel)

        # Detail panel
        detail_panel = Container(classes="detail-panel", id="issues-detail-panel")
        selected_issue = self._get_selected_issue()
        if selected_issue:
            linked_task_id = self._issue_to_task_map.get(selected_issue.number)
            detail_panel.compose_add_child(
                IssueDetailPanel(selected_issue, linked_task_id=linked_task_id)
            )
        else:
            detail_panel.compose_add_child(
                EmptyGitHubState(message="Select an issue", description="to view details")
            )
        container.compose_add_child(detail_panel)

        return container

    def _compose_prs_tab(self) -> Widget:
        """Compose the PRs tab content."""
        filtered_prs = self._get_filtered_prs()
        open_count = len([p for p in self._prs if p.state == "open"])

        container = Container(classes="tab-content")

        # List panel
        list_panel = Container(classes="list-panel", id="prs-list-panel")

        # List header
        list_header = Container(classes="list-header")
        list_header.compose_add_child(Static(f"🔀 Pull Requests", classes="list-title"))
        list_header.compose_add_child(Static(f"{open_count} open", classes="list-count"))
        list_panel.compose_add_child(list_header)

        # Filter bar (hidden by default)
        filter_bar = Container(classes="list-filter", id="prs-filter")
        filter_bar.compose_add_child(Input(placeholder="Search PRs...", id="prs-search"))
        list_panel.compose_add_child(filter_bar)

        # List content
        list_content = VerticalScroll(classes="list-content")
        if filtered_prs:
            for pr in filtered_prs:
                is_selected = pr.number == self.selected_pr_number
                list_content.compose_add_child(
                    PRListItem(pr, is_selected=is_selected, id=f"pr-{pr.number}")
                )
        else:
            list_content.compose_add_child(
                EmptyGitHubState(message="No pull requests found", description="")
            )
        list_panel.compose_add_child(list_content)
        container.compose_add_child(list_panel)

        # Detail panel
        detail_panel = Container(classes="detail-panel", id="prs-detail-panel")
        selected_pr = self._get_selected_pr()
        if selected_pr:
            # PR detail panel would be similar to issue detail
            detail_panel.compose_add_child(
                Static(f"PR #{selected_pr.number}: {selected_pr.title}")
            )
        else:
            detail_panel.compose_add_child(
                EmptyGitHubState(message="Select a PR", description="to view details")
            )
        container.compose_add_child(detail_panel)

        return container

    # ========================================
    # Actions
    # ========================================

    def action_exit(self) -> None:
        """Exit the screen."""
        self.app.pop_screen()

    def action_refresh(self) -> None:
        """Refresh the data."""
        if self._on_refresh:
            self._on_refresh()
        self.post_message(self.RefreshRequested())
        self.notify("Refreshing GitHub data...")

    def action_open_settings(self) -> None:
        """Open settings."""
        if self._on_open_settings:
            self._on_open_settings()
        self.post_message(self.OpenSettingsRequested())

    def action_switch_tab(self, tab_id: str) -> None:
        """Switch to a specific tab.

        Args:
            tab_id: The tab to switch to.
        """
        self.active_tab = tab_id
        try:
            tabs = self.query_one("#github-tabs", TabbedContent)
            tabs.active = f"tab-{tab_id}"
        except Exception:
            pass

    def action_toggle_filter(self) -> None:
        """Toggle filter visibility."""
        self.show_filter = not self.show_filter
        try:
            if self.active_tab == "issues":
                filter_bar = self.query_one("#issues-filter", Container)
            else:
                filter_bar = self.query_one("#prs-filter", Container)
            filter_bar.set_class(self.show_filter, "-visible")
        except Exception:
            pass

    def action_previous_item(self) -> None:
        """Select previous item."""
        if self.active_tab == "issues":
            issues = self._get_filtered_issues()
            if not issues:
                return
            if self.selected_issue_number is None:
                self.selected_issue_number = issues[0].number
            else:
                for i, issue in enumerate(issues):
                    if issue.number == self.selected_issue_number and i > 0:
                        self.selected_issue_number = issues[i - 1].number
                        break
        else:
            prs = self._get_filtered_prs()
            if not prs:
                return
            if self.selected_pr_number is None:
                self.selected_pr_number = prs[0].number
            else:
                for i, pr in enumerate(prs):
                    if pr.number == self.selected_pr_number and i > 0:
                        self.selected_pr_number = prs[i - 1].number
                        break

    def action_next_item(self) -> None:
        """Select next item."""
        if self.active_tab == "issues":
            issues = self._get_filtered_issues()
            if not issues:
                return
            if self.selected_issue_number is None:
                self.selected_issue_number = issues[0].number
            else:
                for i, issue in enumerate(issues):
                    if issue.number == self.selected_issue_number and i < len(issues) - 1:
                        self.selected_issue_number = issues[i + 1].number
                        break
        else:
            prs = self._get_filtered_prs()
            if not prs:
                return
            if self.selected_pr_number is None:
                self.selected_pr_number = prs[0].number
            else:
                for i, pr in enumerate(prs):
                    if pr.number == self.selected_pr_number and i < len(prs) - 1:
                        self.selected_pr_number = prs[i + 1].number
                        break

    def action_select_item(self) -> None:
        """Select current item (show details)."""
        # The selection already shows details via reactive updates
        pass

    # ========================================
    # Event Handlers
    # ========================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-refresh":
            self.action_refresh()
        elif event.button.id == "btn-settings":
            self.action_open_settings()

    def on_issue_list_item_selected(self, event: IssueListItem.Selected) -> None:
        """Handle issue selection."""
        self.selected_issue_number = event.issue_number

    def on_pr_list_item_selected(self, event: PRListItem.Selected) -> None:
        """Handle PR selection."""
        self.selected_pr_number = event.pr_number

    def on_issue_detail_panel_investigate_requested(
        self, event: IssueDetailPanel.InvestigateRequested
    ) -> None:
        """Handle investigate request."""
        if self._on_investigate:
            self._on_investigate(event.issue_number)
        self.post_message(self.InvestigateRequested(event.issue_number))

    def on_issue_detail_panel_view_task_requested(
        self, event: IssueDetailPanel.ViewTaskRequested
    ) -> None:
        """Handle view task request."""
        if self._on_view_task:
            self._on_view_task(event.task_id)
        self.post_message(self.ViewTaskRequested(event.task_id))

    def on_not_connected_state_open_settings_requested(
        self, event: NotConnectedState.OpenSettingsRequested
    ) -> None:
        """Handle open settings from not connected state."""
        self.action_open_settings()

    def on_empty_github_state_open_settings_requested(
        self, event: EmptyGitHubState.OpenSettingsRequested
    ) -> None:
        """Handle open settings from empty state."""
        self.action_open_settings()

    # ========================================
    # Public API
    # ========================================

    def set_sync_status(self, status: GitHubSyncStatus) -> None:
        """Set the sync status.

        Args:
            status: The sync status.
        """
        self._sync_status = status
        self.refresh()

    def set_issues(self, issues: List[GitHubIssue]) -> None:
        """Set the issues list.

        Args:
            issues: List of issues.
        """
        self._issues = issues
        self.refresh()

    def set_prs(self, prs: List[GitHubPR]) -> None:
        """Set the PRs list.

        Args:
            prs: List of PRs.
        """
        self._prs = prs
        self.refresh()

    def set_issue_to_task_map(self, mapping: Dict[int, str]) -> None:
        """Set the issue to task mapping.

        Args:
            mapping: Map of issue numbers to task IDs.
        """
        self._issue_to_task_map = mapping

    def get_open_issues_count(self) -> int:
        """Get count of open issues.

        Returns:
            Number of open issues.
        """
        return len([i for i in self._issues if i.state == "open"])

    def get_open_prs_count(self) -> int:
        """Get count of open PRs.

        Returns:
            Number of open PRs.
        """
        return len([p for p in self._prs if p.state == "open"])
