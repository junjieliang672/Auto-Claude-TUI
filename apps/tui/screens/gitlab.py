"""
GitLab Screen - View GitLab Issues and Merge Requests.

This screen provides GitLab integration views matching the React components:
- GitLab Issues list with filtering and selection
- Merge Requests list with state filtering
- Issue/MR detail view with metadata
- Empty states for not connected / no items

Equivalent to: apps/frontend/src/renderer/components/GitLabIssues.tsx
              apps/frontend/src/renderer/components/gitlab-merge-requests/GitLabMergeRequests.tsx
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
GitLabIssueState = Literal["opened", "closed"]
GitLabMRState = Literal["opened", "closed", "merged"]


# Constants matching React frontend
GITLAB_ISSUE_STATE_LABELS: Dict[str, str] = {
    "opened": "Open",
    "closed": "Closed",
}

GITLAB_MR_STATE_LABELS: Dict[str, str] = {
    "opened": "Open",
    "closed": "Closed",
    "merged": "Merged",
}


@dataclass
class GitLabLabel:
    """GitLab label data structure."""

    id: int
    name: str
    color: str
    description: Optional[str] = None


@dataclass
class GitLabUser:
    """GitLab user data structure."""

    id: int
    username: str
    name: str
    avatar_url: Optional[str] = None


@dataclass
class GitLabMilestone:
    """GitLab milestone data structure."""

    id: int
    title: str
    state: Literal["active", "closed"] = "active"


@dataclass
class GitLabIssue:
    """GitLab issue data structure."""

    id: int
    iid: int
    title: str
    state: GitLabIssueState
    author: GitLabUser
    description: Optional[str] = None
    labels: List[str] = field(default_factory=list)
    assignees: List[GitLabUser] = field(default_factory=list)
    milestone: Optional[GitLabMilestone] = None
    created_at: str = ""
    updated_at: str = ""
    closed_at: Optional[str] = None
    user_notes_count: int = 0
    web_url: str = ""


@dataclass
class GitLabMergeRequest:
    """GitLab merge request data structure."""

    id: int
    iid: int
    title: str
    state: GitLabMRState
    author: GitLabUser
    source_branch: str
    target_branch: str
    description: Optional[str] = None
    labels: List[str] = field(default_factory=list)
    assignees: List[GitLabUser] = field(default_factory=list)
    merge_status: Optional[str] = None
    created_at: str = ""
    updated_at: str = ""
    merged_at: Optional[str] = None
    web_url: str = ""


@dataclass
class GitLabSyncStatus:
    """GitLab sync status data structure."""

    connected: bool
    project_path_with_namespace: Optional[str] = None
    project_description: Optional[str] = None
    issue_count: Optional[int] = None
    mr_count: Optional[int] = None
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


class GitLabStateBadge(Static):
    """Badge for displaying issue/MR state."""

    DEFAULT_CSS = """
    GitLabStateBadge {
        padding: 0 1;
        height: 1;
        min-width: 6;
        text-align: center;
    }

    GitLabStateBadge.-opened {
        background: $success;
        color: $success-foreground;
    }

    GitLabStateBadge.-closed {
        background: $error;
        color: $error-foreground;
    }

    GitLabStateBadge.-merged {
        background: $purple;
        color: $purple-foreground;
    }
    """

    def __init__(self, state: str, **kwargs) -> None:
        """Initialize the state badge.

        Args:
            state: The state value (opened, closed, merged).
            **kwargs: Additional arguments.
        """
        label = GITLAB_ISSUE_STATE_LABELS.get(state) or GITLAB_MR_STATE_LABELS.get(state, state.title())
        super().__init__(label, **kwargs)
        self.add_class(f"-{state}")


class GitLabLabelBadge(Static):
    """Badge for displaying a GitLab label."""

    DEFAULT_CSS = """
    GitLabLabelBadge {
        padding: 0 1;
        height: 1;
        margin-right: 1;
        background: $muted;
    }
    """

    def __init__(self, label_name: str, **kwargs) -> None:
        """Initialize the label badge.

        Args:
            label_name: The label name.
            **kwargs: Additional arguments.
        """
        super().__init__(label_name, **kwargs)


class GitLabIssueListItem(Widget):
    """List item widget for displaying a GitLab issue."""

    DEFAULT_CSS = """
    GitLabIssueListItem {
        width: 100%;
        height: auto;
        min-height: 4;
        background: $surface;
        padding: 1;
        margin-bottom: 1;
        border: solid $border;
    }

    GitLabIssueListItem:hover {
        background: $surface-lighten-1;
    }

    GitLabIssueListItem:focus {
        border: solid $primary;
    }

    GitLabIssueListItem.-selected {
        border: solid $primary;
        background: $accent;
    }

    GitLabIssueListItem .issue-header {
        layout: horizontal;
        height: auto;
        margin-bottom: 1;
    }

    GitLabIssueListItem .issue-number {
        color: $text-muted;
        margin-right: 1;
    }

    GitLabIssueListItem .issue-title {
        width: 1fr;
        text-style: bold;
    }

    GitLabIssueListItem .issue-meta {
        layout: horizontal;
        height: 1;
        color: $text-muted;
    }

    GitLabIssueListItem .issue-meta > * {
        margin-right: 2;
    }

    GitLabIssueListItem .issue-labels {
        layout: horizontal;
        height: auto;
        margin-top: 1;
    }
    """

    is_selected: bool = reactive(False)

    class Selected(Message):
        """Message sent when issue is selected."""

        def __init__(self, issue_iid: int) -> None:
            self.issue_iid = issue_iid
            super().__init__()

    class InvestigateRequested(Message):
        """Message sent when investigate is requested."""

        def __init__(self, issue_iid: int) -> None:
            self.issue_iid = issue_iid
            super().__init__()

    def __init__(
        self,
        issue: GitLabIssue,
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
            yield Static(f"#{self.issue.iid}", classes="issue-number")
            yield GitLabStateBadge(self.issue.state)

        # Title
        yield Static(truncate_text(self.issue.title, 60), classes="issue-title")

        # Meta info
        with Horizontal(classes="issue-meta"):
            yield Static(f"@{self.issue.author.username}")
            yield Static(format_relative_time(self.issue.created_at))
            if self.issue.user_notes_count > 0:
                yield Static(f"💬 {self.issue.user_notes_count}")

        # Labels
        if self.issue.labels:
            with Horizontal(classes="issue-labels"):
                for label in self.issue.labels[:3]:
                    yield GitLabLabelBadge(label)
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
        self.post_message(self.Selected(self.issue.iid))


class GitLabMRListItem(Widget):
    """List item widget for displaying a GitLab merge request."""

    DEFAULT_CSS = """
    GitLabMRListItem {
        width: 100%;
        height: auto;
        min-height: 5;
        background: $surface;
        padding: 1;
        margin-bottom: 1;
        border: solid $border;
    }

    GitLabMRListItem:hover {
        background: $surface-lighten-1;
    }

    GitLabMRListItem:focus {
        border: solid $primary;
    }

    GitLabMRListItem.-selected {
        border: solid $primary;
        background: $accent;
    }

    GitLabMRListItem .mr-header {
        layout: horizontal;
        height: auto;
        margin-bottom: 1;
    }

    GitLabMRListItem .mr-number {
        color: $text-muted;
        margin-right: 1;
    }

    GitLabMRListItem .mr-title {
        width: 1fr;
        text-style: bold;
    }

    GitLabMRListItem .mr-branch {
        padding: 0 1;
        background: $muted;
        color: $text-muted;
        margin-left: 1;
    }

    GitLabMRListItem .mr-meta {
        layout: horizontal;
        height: 1;
        color: $text-muted;
    }

    GitLabMRListItem .mr-meta > * {
        margin-right: 2;
    }

    GitLabMRListItem .mr-branches {
        margin-top: 1;
        color: $text-muted;
    }
    """

    is_selected: bool = reactive(False)

    class Selected(Message):
        """Message sent when MR is selected."""

        def __init__(self, mr_iid: int) -> None:
            self.mr_iid = mr_iid
            super().__init__()

    class ReviewRequested(Message):
        """Message sent when review is requested."""

        def __init__(self, mr_iid: int) -> None:
            self.mr_iid = mr_iid
            super().__init__()

    def __init__(
        self,
        mr: GitLabMergeRequest,
        is_selected: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the MR list item.

        Args:
            mr: The MR data.
            is_selected: Whether this item is selected.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.mr = mr
        self.is_selected = is_selected
        self.can_focus = True

    def compose(self) -> ComposeResult:
        """Compose the MR item content."""
        # Header with number and state
        with Horizontal(classes="mr-header"):
            yield Static(f"!{self.mr.iid}", classes="mr-number")
            yield GitLabStateBadge(self.mr.state)

        # Title
        yield Static(truncate_text(self.mr.title, 55), classes="mr-title")

        # Meta info
        with Horizontal(classes="mr-meta"):
            yield Static(f"@{self.mr.author.username}")
            yield Static(format_relative_time(self.mr.updated_at))

        # Branch info
        yield Static(
            f"🌿 {self.mr.source_branch} → {self.mr.target_branch}",
            classes="mr-branches",
        )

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
        """Handle click - select the MR."""
        self.post_message(self.Selected(self.mr.iid))


class GitLabIssueDetailPanel(Widget):
    """Panel for displaying GitLab issue details."""

    DEFAULT_CSS = """
    GitLabIssueDetailPanel {
        width: 100%;
        height: 100%;
        background: $surface;
        padding: 1;
    }

    GitLabIssueDetailPanel .detail-header {
        layout: horizontal;
        height: 3;
        margin-bottom: 1;
        border-bottom: solid $border;
    }

    GitLabIssueDetailPanel .detail-header .detail-number {
        color: $text-muted;
        margin-right: 1;
    }

    GitLabIssueDetailPanel .detail-title {
        text-style: bold;
        margin-bottom: 1;
    }

    GitLabIssueDetailPanel .detail-meta {
        layout: horizontal;
        height: auto;
        color: $text-muted;
        margin-bottom: 1;
    }

    GitLabIssueDetailPanel .detail-meta > * {
        margin-right: 2;
    }

    GitLabIssueDetailPanel .detail-labels {
        layout: horizontal;
        height: auto;
        margin-bottom: 1;
    }

    GitLabIssueDetailPanel .detail-body {
        background: $background;
        padding: 1;
        margin: 1 0;
        border: solid $border;
    }

    GitLabIssueDetailPanel .detail-section {
        margin-top: 1;
        padding-top: 1;
        border-top: solid $border;
    }

    GitLabIssueDetailPanel .section-title {
        text-style: bold;
        margin-bottom: 1;
    }

    GitLabIssueDetailPanel .detail-actions {
        layout: horizontal;
        height: 3;
        margin-top: 2;
    }

    GitLabIssueDetailPanel .detail-actions Button {
        margin-right: 1;
    }
    """

    class InvestigateRequested(Message):
        """Message sent when investigate is requested."""

        def __init__(self, issue_iid: int) -> None:
            self.issue_iid = issue_iid
            super().__init__()

    class ViewTaskRequested(Message):
        """Message sent when view task is requested."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    def __init__(
        self,
        issue: GitLabIssue,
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
            yield GitLabStateBadge(self.issue.state)
            yield Static(f"#{self.issue.iid}", classes="detail-number")

        # Title
        yield Static(self.issue.title, classes="detail-title")

        # Meta
        with Horizontal(classes="detail-meta"):
            yield Static(f"👤 {self.issue.author.username}")
            yield Static(f"📅 {format_relative_time(self.issue.created_at)}")
            if self.issue.user_notes_count > 0:
                yield Static(f"💬 {self.issue.user_notes_count}")

        # Labels
        if self.issue.labels:
            with Horizontal(classes="detail-labels"):
                for label in self.issue.labels:
                    yield GitLabLabelBadge(label)

        # Body
        with Container(classes="detail-body"):
            if self.issue.description:
                yield Static(truncate_text(self.issue.description, 500))
            else:
                yield Static("No description provided.", classes="text-muted")

        # Assignees
        if self.issue.assignees:
            with Container(classes="detail-section"):
                yield Static("Assignees", classes="section-title")
                for assignee in self.issue.assignees:
                    yield Static(f"• {assignee.username}")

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
            yield Button("Open in GitLab", id="btn-open-gitlab", variant="default")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-create-task":
            self.post_message(self.InvestigateRequested(self.issue.iid))
        elif event.button.id == "btn-view-task" and self.linked_task_id:
            self.post_message(self.ViewTaskRequested(self.linked_task_id))


class GitLabMRDetailPanel(Widget):
    """Panel for displaying GitLab merge request details."""

    DEFAULT_CSS = """
    GitLabMRDetailPanel {
        width: 100%;
        height: 100%;
        background: $surface;
        padding: 1;
    }

    GitLabMRDetailPanel .detail-header {
        layout: horizontal;
        height: 3;
        margin-bottom: 1;
        border-bottom: solid $border;
    }

    GitLabMRDetailPanel .detail-header .detail-number {
        color: $text-muted;
        margin-right: 1;
    }

    GitLabMRDetailPanel .detail-title {
        text-style: bold;
        margin-bottom: 1;
    }

    GitLabMRDetailPanel .detail-meta {
        layout: horizontal;
        height: auto;
        color: $text-muted;
        margin-bottom: 1;
    }

    GitLabMRDetailPanel .detail-meta > * {
        margin-right: 2;
    }

    GitLabMRDetailPanel .detail-branches {
        padding: 1;
        background: $muted;
        margin-bottom: 1;
    }

    GitLabMRDetailPanel .detail-labels {
        layout: horizontal;
        height: auto;
        margin-bottom: 1;
    }

    GitLabMRDetailPanel .detail-body {
        background: $background;
        padding: 1;
        margin: 1 0;
        border: solid $border;
    }

    GitLabMRDetailPanel .detail-section {
        margin-top: 1;
        padding-top: 1;
        border-top: solid $border;
    }

    GitLabMRDetailPanel .section-title {
        text-style: bold;
        margin-bottom: 1;
    }

    GitLabMRDetailPanel .detail-actions {
        layout: horizontal;
        height: 3;
        margin-top: 2;
    }

    GitLabMRDetailPanel .detail-actions Button {
        margin-right: 1;
    }

    GitLabMRDetailPanel .merge-status {
        padding: 0 1;
        margin-bottom: 1;
    }

    GitLabMRDetailPanel .merge-status.-can_be_merged {
        background: $success;
        color: $success-foreground;
    }

    GitLabMRDetailPanel .merge-status.-cannot_be_merged {
        background: $error;
        color: $error-foreground;
    }
    """

    class ReviewRequested(Message):
        """Message sent when review is requested."""

        def __init__(self, mr_iid: int) -> None:
            self.mr_iid = mr_iid
            super().__init__()

    def __init__(
        self,
        mr: GitLabMergeRequest,
        **kwargs,
    ) -> None:
        """Initialize the detail panel.

        Args:
            mr: The merge request to display.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.mr = mr

    def compose(self) -> ComposeResult:
        """Compose the panel content."""
        # Header with state and number
        with Horizontal(classes="detail-header"):
            yield GitLabStateBadge(self.mr.state)
            yield Static(f"!{self.mr.iid}", classes="detail-number")

        # Title
        yield Static(self.mr.title, classes="detail-title")

        # Meta
        with Horizontal(classes="detail-meta"):
            yield Static(f"👤 {self.mr.author.username}")
            yield Static(f"📅 {format_relative_time(self.mr.created_at)}")

        # Branch info
        yield Static(
            f"🌿 {self.mr.source_branch} → {self.mr.target_branch}",
            classes="detail-branches",
        )

        # Merge status
        if self.mr.merge_status:
            merge_class = f"-{self.mr.merge_status.replace(' ', '_')}"
            yield Static(
                f"Merge status: {self.mr.merge_status}",
                classes=f"merge-status {merge_class}",
            )

        # Labels
        if self.mr.labels:
            with Horizontal(classes="detail-labels"):
                for label in self.mr.labels:
                    yield GitLabLabelBadge(label)

        # Description
        with Container(classes="detail-body"):
            if self.mr.description:
                yield Static(truncate_text(self.mr.description, 500))
            else:
                yield Static("No description provided.", classes="text-muted")

        # Assignees
        if self.mr.assignees:
            with Container(classes="detail-section"):
                yield Static("Assignees", classes="section-title")
                for assignee in self.mr.assignees:
                    yield Static(f"• {assignee.username}")

        # Actions
        with Horizontal(classes="detail-actions"):
            yield Button("Run AI Review", id="btn-review", variant="primary")
            yield Button("Open in GitLab", id="btn-open-gitlab", variant="default")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-review":
            self.post_message(self.ReviewRequested(self.mr.iid))


class EmptyGitLabState(Widget):
    """Empty state widget for GitLab integration."""

    DEFAULT_CSS = """
    EmptyGitLabState {
        width: 100%;
        height: 100%;
        content-align: center middle;
    }

    EmptyGitLabState .empty-container {
        width: auto;
        max-width: 60;
        height: auto;
        background: $surface;
        border: solid $border;
        padding: 3;
        text-align: center;
    }

    EmptyGitLabState .empty-icon {
        text-align: center;
        color: $text-muted;
        margin-bottom: 1;
    }

    EmptyGitLabState .empty-title {
        text-style: bold;
        text-align: center;
        margin-bottom: 1;
    }

    EmptyGitLabState .empty-description {
        color: $text-muted;
        text-align: center;
        margin-bottom: 2;
    }

    EmptyGitLabState Button {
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
            yield Static("🦊", classes="empty-icon")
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


class GitLabNotConnectedState(Widget):
    """Not connected state widget for GitLab."""

    DEFAULT_CSS = """
    GitLabNotConnectedState {
        width: 100%;
        height: 100%;
        content-align: center middle;
    }

    GitLabNotConnectedState .not-connected-container {
        width: auto;
        max-width: 60;
        height: auto;
        background: $surface;
        border: solid $border;
        padding: 3;
        text-align: center;
    }

    GitLabNotConnectedState .not-connected-icon {
        text-align: center;
        color: $text-muted;
        margin-bottom: 1;
    }

    GitLabNotConnectedState .not-connected-title {
        text-style: bold;
        text-align: center;
        margin-bottom: 1;
    }

    GitLabNotConnectedState .not-connected-error {
        color: $error;
        text-align: center;
        margin-bottom: 2;
    }

    GitLabNotConnectedState .not-connected-hint {
        color: $text-muted;
        text-align: center;
        margin-bottom: 2;
    }

    GitLabNotConnectedState Button {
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
            yield Static("🦊", classes="not-connected-icon")
            yield Static("GitLab Not Connected", classes="not-connected-title")
            if self._error:
                yield Static(self._error, classes="not-connected-error")
            yield Static(
                "Configure your GitLab connection in settings to view issues and MRs.",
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


class GitLabScreen(Screen):
    """GitLab screen for viewing Issues and Merge Requests.

    Provides views of GitLab integration with:
    - Issues: List of project issues
    - Merge Requests: List of project MRs
    - Details: Selected item details

    Attributes:
        sync_status: Current sync status.
        issues: List of GitLab issues.
        merge_requests: List of GitLab MRs.
        selected_issue_iid: Currently selected issue.
        selected_mr_iid: Currently selected MR.
    """

    BINDINGS = [
        Binding("escape", "exit", "Exit", show=True),
        Binding("r", "refresh", "Refresh", show=True),
        Binding("s", "open_settings", "Settings", show=True),
        Binding("up", "previous_item", "Previous", show=False),
        Binding("down", "next_item", "Next", show=False),
        Binding("enter", "select_item", "Select", show=False),
        Binding("1", "switch_tab('issues')", "Issues", show=False),
        Binding("2", "switch_tab('mrs')", "MRs", show=False),
        Binding("f", "toggle_filter", "Filter", show=True),
    ]

    DEFAULT_CSS = """
    GitLabScreen {
        layout: vertical;
        background: $background;
    }

    GitLabScreen #gitlab-header {
        height: 3;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    GitLabScreen #gitlab-header #header-title {
        width: 1fr;
        content-align: left middle;
        text-style: bold;
    }

    GitLabScreen #gitlab-header .header-info {
        width: auto;
        content-align: right middle;
        color: $text-muted;
        margin-right: 2;
    }

    GitLabScreen #gitlab-header .header-actions {
        width: auto;
        layout: horizontal;
    }

    GitLabScreen #gitlab-header Button {
        margin-left: 1;
        min-width: 8;
    }

    GitLabScreen #gitlab-content {
        height: 1fr;
    }

    GitLabScreen TabbedContent {
        height: 100%;
    }

    GitLabScreen TabPane {
        padding: 0;
    }

    GitLabScreen .tab-content {
        height: 100%;
        layout: horizontal;
    }

    GitLabScreen .list-panel {
        width: 50%;
        height: 100%;
        border-right: solid $border;
    }

    GitLabScreen .list-header {
        height: 3;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    GitLabScreen .list-header .list-title {
        width: 1fr;
        content-align: left middle;
    }

    GitLabScreen .list-header .list-count {
        width: auto;
        color: $text-muted;
        content-align: right middle;
    }

    GitLabScreen .list-filter {
        height: 3;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $border;
        display: none;
    }

    GitLabScreen .list-filter.-visible {
        display: block;
    }

    GitLabScreen .list-content {
        height: 1fr;
        padding: 1;
    }

    GitLabScreen .detail-panel {
        width: 50%;
        height: 100%;
    }

    GitLabScreen .status-hint {
        height: 1;
        padding: 0 1;
        background: $surface;
        color: $text-muted;
        text-align: center;
    }
    """

    # Reactive state
    active_tab: str = reactive("issues")
    selected_issue_iid: Optional[int] = reactive(None)
    selected_mr_iid: Optional[int] = reactive(None)
    show_filter: bool = reactive(False)
    filter_state: str = reactive("opened")
    search_query: str = reactive("")

    class RefreshRequested(Message):
        """Message sent when refresh is requested."""

        pass

    class OpenSettingsRequested(Message):
        """Message sent when open settings is requested."""

        pass

    class InvestigateRequested(Message):
        """Message sent when investigate issue is requested."""

        def __init__(self, issue_iid: int) -> None:
            self.issue_iid = issue_iid
            super().__init__()

    class ReviewMRRequested(Message):
        """Message sent when MR review is requested."""

        def __init__(self, mr_iid: int) -> None:
            self.mr_iid = mr_iid
            super().__init__()

    class ViewTaskRequested(Message):
        """Message sent when view task is requested."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    def __init__(
        self,
        sync_status: Optional[GitLabSyncStatus] = None,
        issues: Optional[List[GitLabIssue]] = None,
        merge_requests: Optional[List[GitLabMergeRequest]] = None,
        issue_to_task_map: Optional[Dict[int, str]] = None,
        on_refresh: Optional[Callable[[], None]] = None,
        on_open_settings: Optional[Callable[[], None]] = None,
        on_investigate: Optional[Callable[[int], None]] = None,
        on_review_mr: Optional[Callable[[int], None]] = None,
        on_view_task: Optional[Callable[[str], None]] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the GitLab screen.

        Args:
            sync_status: Current sync status.
            issues: List of GitLab issues.
            merge_requests: List of GitLab MRs.
            issue_to_task_map: Map of issue IIDs to task IDs.
            on_refresh: Callback when refresh is requested.
            on_open_settings: Callback when settings is requested.
            on_investigate: Callback when investigate is requested.
            on_review_mr: Callback when MR review is requested.
            on_view_task: Callback when view task is requested.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self._sync_status = sync_status
        self._issues = issues or []
        self._merge_requests = merge_requests or []
        self._issue_to_task_map = issue_to_task_map or {}
        self._on_refresh = on_refresh
        self._on_open_settings = on_open_settings
        self._on_investigate = on_investigate
        self._on_review_mr = on_review_mr
        self._on_view_task = on_view_task

    @property
    def sync_status(self) -> Optional[GitLabSyncStatus]:
        """Get the sync status."""
        return self._sync_status

    @sync_status.setter
    def sync_status(self, value: Optional[GitLabSyncStatus]) -> None:
        """Set the sync status and refresh."""
        self._sync_status = value
        self.refresh()

    @property
    def issues(self) -> List[GitLabIssue]:
        """Get the issues list."""
        return self._issues

    @issues.setter
    def issues(self, value: List[GitLabIssue]) -> None:
        """Set the issues list and refresh."""
        self._issues = value
        self.refresh()

    @property
    def merge_requests(self) -> List[GitLabMergeRequest]:
        """Get the MRs list."""
        return self._merge_requests

    @merge_requests.setter
    def merge_requests(self, value: List[GitLabMergeRequest]) -> None:
        """Set the MRs list and refresh."""
        self._merge_requests = value
        self.refresh()

    def _get_filtered_issues(self) -> List[GitLabIssue]:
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
                if query in i.title.lower() or (i.description and query in i.description.lower())
            ]

        return filtered

    def _get_filtered_mrs(self) -> List[GitLabMergeRequest]:
        """Get filtered MRs based on current filters.

        Returns:
            Filtered list of MRs.
        """
        filtered = self._merge_requests

        # Filter by state
        if self.filter_state != "all":
            filtered = [m for m in filtered if m.state == self.filter_state]

        # Filter by search query
        if self.search_query:
            query = self.search_query.lower()
            filtered = [
                m for m in filtered
                if query in m.title.lower() or (m.description and query in m.description.lower())
                or query in m.source_branch.lower() or query in m.target_branch.lower()
            ]

        return filtered

    def _get_selected_issue(self) -> Optional[GitLabIssue]:
        """Get the currently selected issue.

        Returns:
            Selected issue or None.
        """
        if not self.selected_issue_iid:
            return None

        for issue in self._issues:
            if issue.iid == self.selected_issue_iid:
                return issue
        return None

    def _get_selected_mr(self) -> Optional[GitLabMergeRequest]:
        """Get the currently selected MR.

        Returns:
            Selected MR or None.
        """
        if not self.selected_mr_iid:
            return None

        for mr in self._merge_requests:
            if mr.iid == self.selected_mr_iid:
                return mr
        return None

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        # Not connected state
        if not self._sync_status or not self._sync_status.connected:
            error = self._sync_status.error if self._sync_status else None
            yield GitLabNotConnectedState(error=error, id="not-connected")
            return

        # Header
        with Container(id="gitlab-header"):
            yield Static("🦊 GitLab", id="header-title")
            if self._sync_status.project_path_with_namespace:
                yield Static(
                    self._sync_status.project_path_with_namespace,
                    classes="header-info",
                )
            with Container(classes="header-actions"):
                yield Button("Refresh", id="btn-refresh", variant="default")
                yield Button("Settings", id="btn-settings", variant="default")

        # Main content with tabs
        with Container(id="gitlab-content"):
            with TabbedContent(id="gitlab-tabs"):
                # Issues tab
                with TabPane("Issues", id="tab-issues"):
                    yield self._compose_issues_tab()

                # MRs tab
                with TabPane("Merge Requests", id="tab-mrs"):
                    yield self._compose_mrs_tab()

        # Status hint
        yield Static(
            "↑ ↓ Navigate | Enter Select | r Refresh | f Filter | 1 Issues | 2 MRs",
            classes="status-hint",
        )

    def _compose_issues_tab(self) -> Widget:
        """Compose the issues tab content."""
        filtered_issues = self._get_filtered_issues()
        open_count = len([i for i in self._issues if i.state == "opened"])

        container = Container(classes="tab-content")

        # List panel
        list_panel = Container(classes="list-panel", id="issues-list-panel")

        # List header
        list_header = Container(classes="list-header")
        list_header.compose_add_child(Static("📋 Issues", classes="list-title"))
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
                is_selected = issue.iid == self.selected_issue_iid
                list_content.compose_add_child(
                    GitLabIssueListItem(issue, is_selected=is_selected, id=f"issue-{issue.iid}")
                )
        else:
            list_content.compose_add_child(
                EmptyGitLabState(message="No issues found", description="")
            )
        list_panel.compose_add_child(list_content)
        container.compose_add_child(list_panel)

        # Detail panel
        detail_panel = Container(classes="detail-panel", id="issues-detail-panel")
        selected_issue = self._get_selected_issue()
        if selected_issue:
            linked_task_id = self._issue_to_task_map.get(selected_issue.iid)
            detail_panel.compose_add_child(
                GitLabIssueDetailPanel(selected_issue, linked_task_id=linked_task_id)
            )
        else:
            detail_panel.compose_add_child(
                EmptyGitLabState(message="Select an issue", description="to view details")
            )
        container.compose_add_child(detail_panel)

        return container

    def _compose_mrs_tab(self) -> Widget:
        """Compose the MRs tab content."""
        filtered_mrs = self._get_filtered_mrs()
        open_count = len([m for m in self._merge_requests if m.state == "opened"])

        container = Container(classes="tab-content")

        # List panel
        list_panel = Container(classes="list-panel", id="mrs-list-panel")

        # List header
        list_header = Container(classes="list-header")
        list_header.compose_add_child(Static("🔀 Merge Requests", classes="list-title"))
        list_header.compose_add_child(Static(f"{open_count} open", classes="list-count"))
        list_panel.compose_add_child(list_header)

        # Filter bar (hidden by default)
        filter_bar = Container(classes="list-filter", id="mrs-filter")
        filter_bar.compose_add_child(Input(placeholder="Search MRs...", id="mrs-search"))
        list_panel.compose_add_child(filter_bar)

        # List content
        list_content = VerticalScroll(classes="list-content")
        if filtered_mrs:
            for mr in filtered_mrs:
                is_selected = mr.iid == self.selected_mr_iid
                list_content.compose_add_child(
                    GitLabMRListItem(mr, is_selected=is_selected, id=f"mr-{mr.iid}")
                )
        else:
            list_content.compose_add_child(
                EmptyGitLabState(message="No merge requests found", description="")
            )
        list_panel.compose_add_child(list_content)
        container.compose_add_child(list_panel)

        # Detail panel
        detail_panel = Container(classes="detail-panel", id="mrs-detail-panel")
        selected_mr = self._get_selected_mr()
        if selected_mr:
            detail_panel.compose_add_child(
                GitLabMRDetailPanel(selected_mr)
            )
        else:
            detail_panel.compose_add_child(
                EmptyGitLabState(message="Select a MR", description="to view details")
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
        self.notify("Refreshing GitLab data...")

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
            tabs = self.query_one("#gitlab-tabs", TabbedContent)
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
                filter_bar = self.query_one("#mrs-filter", Container)
            filter_bar.set_class(self.show_filter, "-visible")
        except Exception:
            pass

    def action_previous_item(self) -> None:
        """Select previous item."""
        if self.active_tab == "issues":
            issues = self._get_filtered_issues()
            if not issues:
                return
            if self.selected_issue_iid is None:
                self.selected_issue_iid = issues[0].iid
            else:
                for i, issue in enumerate(issues):
                    if issue.iid == self.selected_issue_iid and i > 0:
                        self.selected_issue_iid = issues[i - 1].iid
                        break
        else:
            mrs = self._get_filtered_mrs()
            if not mrs:
                return
            if self.selected_mr_iid is None:
                self.selected_mr_iid = mrs[0].iid
            else:
                for i, mr in enumerate(mrs):
                    if mr.iid == self.selected_mr_iid and i > 0:
                        self.selected_mr_iid = mrs[i - 1].iid
                        break

    def action_next_item(self) -> None:
        """Select next item."""
        if self.active_tab == "issues":
            issues = self._get_filtered_issues()
            if not issues:
                return
            if self.selected_issue_iid is None:
                self.selected_issue_iid = issues[0].iid
            else:
                for i, issue in enumerate(issues):
                    if issue.iid == self.selected_issue_iid and i < len(issues) - 1:
                        self.selected_issue_iid = issues[i + 1].iid
                        break
        else:
            mrs = self._get_filtered_mrs()
            if not mrs:
                return
            if self.selected_mr_iid is None:
                self.selected_mr_iid = mrs[0].iid
            else:
                for i, mr in enumerate(mrs):
                    if mr.iid == self.selected_mr_iid and i < len(mrs) - 1:
                        self.selected_mr_iid = mrs[i + 1].iid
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

    def on_git_lab_issue_list_item_selected(self, event: GitLabIssueListItem.Selected) -> None:
        """Handle issue selection."""
        self.selected_issue_iid = event.issue_iid

    def on_git_lab_mr_list_item_selected(self, event: GitLabMRListItem.Selected) -> None:
        """Handle MR selection."""
        self.selected_mr_iid = event.mr_iid

    def on_git_lab_issue_detail_panel_investigate_requested(
        self, event: GitLabIssueDetailPanel.InvestigateRequested
    ) -> None:
        """Handle investigate request."""
        if self._on_investigate:
            self._on_investigate(event.issue_iid)
        self.post_message(self.InvestigateRequested(event.issue_iid))

    def on_git_lab_issue_detail_panel_view_task_requested(
        self, event: GitLabIssueDetailPanel.ViewTaskRequested
    ) -> None:
        """Handle view task request."""
        if self._on_view_task:
            self._on_view_task(event.task_id)
        self.post_message(self.ViewTaskRequested(event.task_id))

    def on_git_lab_mr_detail_panel_review_requested(
        self, event: GitLabMRDetailPanel.ReviewRequested
    ) -> None:
        """Handle MR review request."""
        if self._on_review_mr:
            self._on_review_mr(event.mr_iid)
        self.post_message(self.ReviewMRRequested(event.mr_iid))

    def on_git_lab_not_connected_state_open_settings_requested(
        self, event: GitLabNotConnectedState.OpenSettingsRequested
    ) -> None:
        """Handle open settings from not connected state."""
        self.action_open_settings()

    def on_empty_git_lab_state_open_settings_requested(
        self, event: EmptyGitLabState.OpenSettingsRequested
    ) -> None:
        """Handle open settings from empty state."""
        self.action_open_settings()

    # ========================================
    # Public API
    # ========================================

    def set_sync_status(self, status: GitLabSyncStatus) -> None:
        """Set the sync status.

        Args:
            status: The sync status.
        """
        self._sync_status = status
        self.refresh()

    def set_issues(self, issues: List[GitLabIssue]) -> None:
        """Set the issues list.

        Args:
            issues: List of issues.
        """
        self._issues = issues
        self.refresh()

    def set_merge_requests(self, merge_requests: List[GitLabMergeRequest]) -> None:
        """Set the MRs list.

        Args:
            merge_requests: List of MRs.
        """
        self._merge_requests = merge_requests
        self.refresh()

    def set_issue_to_task_map(self, mapping: Dict[int, str]) -> None:
        """Set the issue to task mapping.

        Args:
            mapping: Map of issue IIDs to task IDs.
        """
        self._issue_to_task_map = mapping

    def get_open_issues_count(self) -> int:
        """Get count of open issues.

        Returns:
            Number of open issues.
        """
        return len([i for i in self._issues if i.state == "opened"])

    def get_open_mrs_count(self) -> int:
        """Get count of open MRs.

        Returns:
            Number of open MRs.
        """
        return len([m for m in self._merge_requests if m.state == "opened"])
