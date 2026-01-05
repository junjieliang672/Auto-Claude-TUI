"""
Worktrees Screen - Git worktree management for specs.

This screen provides worktree management functionality:
- View all task worktrees (linked to specs)
- View terminal worktrees (standalone)
- Merge worktrees back to base branch
- Delete/discard worktrees
- Copy worktree paths

Equivalent to: apps/frontend/src/renderer/components/Worktrees.tsx
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Dict, List, Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, VerticalScroll
from textual.message import Message
from textual.reactive import reactive
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import Button, Label, Static


# Type definitions matching TypeScript frontend
@dataclass
class WorktreeListItem:
    """Information about a single spec worktree."""

    spec_name: str
    path: str
    branch: str
    base_branch: str
    commit_count: int = 0
    files_changed: int = 0
    additions: int = 0
    deletions: int = 0


@dataclass
class TerminalWorktreeConfig:
    """Configuration for a terminal worktree."""

    name: str
    worktree_path: str
    branch_name: str
    base_branch: str
    has_git_branch: bool = False
    task_id: Optional[str] = None
    created_at: Optional[str] = None
    terminal_id: Optional[str] = None


@dataclass
class WorktreeMergeResult:
    """Result of a worktree merge operation."""

    success: bool
    message: str
    merged: bool = False
    conflict_files: List[str] = field(default_factory=list)
    staged: bool = False
    already_staged: bool = False


# Status icons and labels
WORKTREE_ICONS = {
    "task": "",  # Git branch icon (using emoji fallback)
    "terminal": "📁",  # Folder icon
}


def truncate_path(path: str, max_length: int = 40) -> str:
    """Truncate a path for display.

    Args:
        path: Path to truncate.
        max_length: Maximum length.

    Returns:
        Truncated path with ellipsis.
    """
    if len(path) <= max_length:
        return path
    return "..." + path[-(max_length - 3):]


def format_date(date_str: Optional[str]) -> str:
    """Format an ISO date string for display.

    Args:
        date_str: ISO date string.

    Returns:
        Formatted date string.
    """
    if not date_str:
        return ""
    try:
        dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        return dt.strftime("%b %d, %Y")
    except (ValueError, TypeError):
        return date_str


class WorktreeStatBadge(Static):
    """Badge displaying worktree statistics."""

    DEFAULT_CSS = """
    WorktreeStatBadge {
        width: auto;
        height: 1;
        padding: 0 1;
        margin-right: 1;
    }

    WorktreeStatBadge.-files {
        color: $text-muted;
    }

    WorktreeStatBadge.-commits {
        color: $info;
    }

    WorktreeStatBadge.-additions {
        color: $success;
    }

    WorktreeStatBadge.-deletions {
        color: $error;
    }
    """

    def __init__(
        self,
        icon: str,
        value: int,
        stat_type: str,
        **kwargs,
    ) -> None:
        """Initialize the stat badge.

        Args:
            icon: Icon to display.
            value: Stat value.
            stat_type: Type of stat (files, commits, additions, deletions).
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._icon = icon
        self._value = value
        self.add_class(f"-{stat_type}")

    def render(self) -> str:
        """Render the badge content."""
        return f"{self._icon} {self._value}"


class BranchBadge(Static):
    """Badge displaying branch information."""

    DEFAULT_CSS = """
    BranchBadge {
        width: 100%;
        height: 1;
        padding: 0 1;
        background: $surface-darken-1;
    }

    BranchBadge .branch-base {
        color: $text-muted;
    }

    BranchBadge .branch-arrow {
        color: $text-muted;
        margin: 0 1;
    }

    BranchBadge .branch-current {
        color: $info;
    }
    """

    def __init__(
        self,
        base_branch: str,
        current_branch: str,
        **kwargs,
    ) -> None:
        """Initialize the branch badge.

        Args:
            base_branch: Base branch name.
            current_branch: Current branch name.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._base = base_branch
        self._current = current_branch

    def render(self) -> str:
        """Render the badge content."""
        return f"{self._base} → {self._current}"


class TaskWorktreeCard(Widget):
    """Card widget for displaying a task worktree."""

    DEFAULT_CSS = """
    TaskWorktreeCard {
        width: 100%;
        height: auto;
        min-height: 9;
        background: $surface;
        border: solid $border;
        padding: 1;
        margin-bottom: 1;
    }

    TaskWorktreeCard:hover {
        background: $surface-lighten-1;
    }

    TaskWorktreeCard:focus {
        border: solid $primary;
    }

    TaskWorktreeCard.-selected {
        border: solid $primary;
        background: $accent;
    }

    TaskWorktreeCard .card-header {
        layout: horizontal;
        height: 2;
        margin-bottom: 1;
    }

    TaskWorktreeCard .card-header .branch-icon {
        width: 2;
        content-align: center middle;
        color: $info;
    }

    TaskWorktreeCard .card-header .branch-name {
        width: 1fr;
        text-style: bold;
        content-align: left middle;
    }

    TaskWorktreeCard .card-header .spec-badge {
        width: auto;
        padding: 0 1;
        background: $muted;
        color: $text-muted;
    }

    TaskWorktreeCard .task-title {
        color: $text-muted;
        margin-bottom: 1;
    }

    TaskWorktreeCard .stats-row {
        layout: horizontal;
        height: 1;
        margin-bottom: 1;
    }

    TaskWorktreeCard .branch-row {
        height: 1;
        margin-bottom: 1;
    }

    TaskWorktreeCard .actions-row {
        layout: horizontal;
        height: 3;
    }

    TaskWorktreeCard .actions-row Button {
        margin-right: 1;
        min-width: 8;
    }

    TaskWorktreeCard .actions-row .btn-delete {
        background: transparent;
        color: $error;
        border: solid $error;
    }

    TaskWorktreeCard .actions-row .btn-delete:hover {
        background: $error;
        color: $error-foreground;
    }
    """

    is_selected: bool = reactive(False)

    class Selected(Message):
        """Message sent when worktree is selected."""

        def __init__(self, spec_name: str) -> None:
            self.spec_name = spec_name
            super().__init__()

    class MergeRequested(Message):
        """Message sent when merge is requested."""

        def __init__(self, worktree: WorktreeListItem) -> None:
            self.worktree = worktree
            super().__init__()

    class CopyPathRequested(Message):
        """Message sent when copy path is requested."""

        def __init__(self, path: str) -> None:
            self.path = path
            super().__init__()

    class DeleteRequested(Message):
        """Message sent when delete is requested."""

        def __init__(self, worktree: WorktreeListItem) -> None:
            self.worktree = worktree
            super().__init__()

    def __init__(
        self,
        worktree: WorktreeListItem,
        task_title: Optional[str] = None,
        is_selected: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the worktree card.

        Args:
            worktree: Worktree data.
            task_title: Associated task title.
            is_selected: Whether this card is selected.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.worktree = worktree
        self._task_title = task_title
        self.is_selected = is_selected
        self.can_focus = True

    def compose(self) -> ComposeResult:
        """Compose the card content."""
        # Header with branch name and spec badge
        with Horizontal(classes="card-header"):
            yield Static("⎇", classes="branch-icon")
            yield Static(self.worktree.branch, classes="branch-name")
            yield Static(self.worktree.spec_name, classes="spec-badge")

        # Task title if available
        if self._task_title:
            yield Static(self._task_title, classes="task-title")

        # Stats row
        with Horizontal(classes="stats-row"):
            yield WorktreeStatBadge("📄", self.worktree.files_changed, "files")
            yield WorktreeStatBadge("→", self.worktree.commit_count, "commits")
            yield WorktreeStatBadge("+", self.worktree.additions, "additions")
            yield WorktreeStatBadge("-", self.worktree.deletions, "deletions")

        # Branch info row
        yield BranchBadge(
            self.worktree.base_branch,
            self.worktree.branch,
            classes="branch-row",
        )

        # Actions row
        with Horizontal(classes="actions-row"):
            yield Button(
                f"Merge to {self.worktree.base_branch}",
                id="btn-merge",
                variant="primary",
            )
            yield Button("Copy Path", id="btn-copy", variant="default")
            yield Button("Delete", id="btn-delete", classes="btn-delete")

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
        """Handle click - select the worktree."""
        self.post_message(self.Selected(self.worktree.spec_name))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        event.stop()
        if event.button.id == "btn-merge":
            self.post_message(self.MergeRequested(self.worktree))
        elif event.button.id == "btn-copy":
            self.post_message(self.CopyPathRequested(self.worktree.path))
        elif event.button.id == "btn-delete":
            self.post_message(self.DeleteRequested(self.worktree))


class TerminalWorktreeCard(Widget):
    """Card widget for displaying a terminal worktree."""

    DEFAULT_CSS = """
    TerminalWorktreeCard {
        width: 100%;
        height: auto;
        min-height: 7;
        background: $surface;
        border: solid $border;
        padding: 1;
        margin-bottom: 1;
    }

    TerminalWorktreeCard:hover {
        background: $surface-lighten-1;
    }

    TerminalWorktreeCard:focus {
        border: solid $primary;
    }

    TerminalWorktreeCard .card-header {
        layout: horizontal;
        height: 2;
        margin-bottom: 1;
    }

    TerminalWorktreeCard .card-header .folder-icon {
        width: 2;
        content-align: center middle;
        color: $warning;
    }

    TerminalWorktreeCard .card-header .worktree-name {
        width: 1fr;
        text-style: bold;
        content-align: left middle;
    }

    TerminalWorktreeCard .card-header .task-badge {
        width: auto;
        padding: 0 1;
        background: $muted;
        color: $text-muted;
    }

    TerminalWorktreeCard .branch-name {
        color: $text-muted;
        margin-bottom: 1;
    }

    TerminalWorktreeCard .branch-row {
        height: 1;
        margin-bottom: 1;
    }

    TerminalWorktreeCard .created-date {
        color: $text-muted;
        margin-bottom: 1;
    }

    TerminalWorktreeCard .actions-row {
        layout: horizontal;
        height: 3;
    }

    TerminalWorktreeCard .actions-row Button {
        margin-right: 1;
        min-width: 8;
    }

    TerminalWorktreeCard .actions-row .btn-delete {
        background: transparent;
        color: $error;
        border: solid $error;
    }

    TerminalWorktreeCard .actions-row .btn-delete:hover {
        background: $error;
        color: $error-foreground;
    }
    """

    class CopyPathRequested(Message):
        """Message sent when copy path is requested."""

        def __init__(self, path: str) -> None:
            self.path = path
            super().__init__()

    class DeleteRequested(Message):
        """Message sent when delete is requested."""

        def __init__(self, worktree: TerminalWorktreeConfig) -> None:
            self.worktree = worktree
            super().__init__()

    def __init__(
        self,
        worktree: TerminalWorktreeConfig,
        **kwargs,
    ) -> None:
        """Initialize the terminal worktree card.

        Args:
            worktree: Terminal worktree data.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.worktree = worktree
        self.can_focus = True

    def compose(self) -> ComposeResult:
        """Compose the card content."""
        # Header with name and optional task badge
        with Horizontal(classes="card-header"):
            yield Static("📁", classes="folder-icon")
            yield Static(self.worktree.name, classes="worktree-name")
            if self.worktree.task_id:
                yield Static(self.worktree.task_id, classes="task-badge")

        # Branch name
        if self.worktree.branch_name:
            yield Static(self.worktree.branch_name, classes="branch-name")

        # Branch info row (if branches exist)
        if self.worktree.base_branch and self.worktree.branch_name:
            yield BranchBadge(
                self.worktree.base_branch,
                self.worktree.branch_name,
                classes="branch-row",
            )

        # Created date
        if self.worktree.created_at:
            yield Static(
                f"Created {format_date(self.worktree.created_at)}",
                classes="created-date",
            )

        # Actions row
        with Horizontal(classes="actions-row"):
            yield Button("Copy Path", id="btn-copy", variant="default")
            yield Button("Delete", id="btn-delete", classes="btn-delete")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        event.stop()
        if event.button.id == "btn-copy":
            self.post_message(self.CopyPathRequested(self.worktree.worktree_path))
        elif event.button.id == "btn-delete":
            self.post_message(self.DeleteRequested(self.worktree))


class EmptyWorktreesState(Widget):
    """Empty state widget when no worktrees exist."""

    DEFAULT_CSS = """
    EmptyWorktreesState {
        width: 100%;
        height: 100%;
        content-align: center middle;
    }

    EmptyWorktreesState .empty-container {
        width: auto;
        max-width: 60;
        height: auto;
        background: $surface;
        border: solid $border;
        padding: 3;
        text-align: center;
    }

    EmptyWorktreesState .empty-icon {
        text-align: center;
        color: $text-muted;
        margin-bottom: 1;
    }

    EmptyWorktreesState .empty-title {
        text-style: bold;
        text-align: center;
        margin-bottom: 1;
    }

    EmptyWorktreesState .empty-description {
        color: $text-muted;
        text-align: center;
    }
    """

    def compose(self) -> ComposeResult:
        """Compose the empty state."""
        with Container(classes="empty-container"):
            yield Static("⎇", classes="empty-icon")
            yield Static("No Worktrees", classes="empty-title")
            yield Static(
                "Worktrees are created automatically when Auto Claude builds features. "
                "You can also create terminal worktrees from the Agent Terminals tab.",
                classes="empty-description",
            )


class MergeConfirmDialog(Widget):
    """Dialog for confirming worktree merge."""

    DEFAULT_CSS = """
    MergeConfirmDialog {
        width: 50;
        height: auto;
        background: $surface;
        border: solid $primary;
        padding: 2;
    }

    MergeConfirmDialog .dialog-title {
        text-style: bold;
        margin-bottom: 1;
    }

    MergeConfirmDialog .dialog-description {
        color: $text-muted;
        margin-bottom: 2;
    }

    MergeConfirmDialog .merge-info {
        background: $surface-darken-1;
        padding: 1;
        margin-bottom: 2;
    }

    MergeConfirmDialog .merge-info .info-row {
        layout: horizontal;
        height: 1;
        margin-bottom: 1;
    }

    MergeConfirmDialog .merge-info .info-row:last-child {
        margin-bottom: 0;
    }

    MergeConfirmDialog .merge-info .info-label {
        width: 14;
        color: $text-muted;
    }

    MergeConfirmDialog .merge-info .info-value {
        width: 1fr;
    }

    MergeConfirmDialog .merge-result {
        padding: 1;
        margin-bottom: 2;
    }

    MergeConfirmDialog .merge-result.-success {
        background: $success-muted;
        border: solid $success;
    }

    MergeConfirmDialog .merge-result.-error {
        background: $error-muted;
        border: solid $error;
    }

    MergeConfirmDialog .result-icon {
        margin-right: 1;
    }

    MergeConfirmDialog .result-title {
        text-style: bold;
    }

    MergeConfirmDialog .result-message {
        color: $text-muted;
        margin-top: 1;
    }

    MergeConfirmDialog .dialog-actions {
        layout: horizontal;
        height: 3;
    }

    MergeConfirmDialog .dialog-actions Button {
        margin-right: 1;
    }
    """

    class CancelRequested(Message):
        """Message sent when cancel is requested."""

        pass

    class MergeConfirmed(Message):
        """Message sent when merge is confirmed."""

        def __init__(self, worktree: WorktreeListItem) -> None:
            self.worktree = worktree
            super().__init__()

    def __init__(
        self,
        worktree: WorktreeListItem,
        merge_result: Optional[WorktreeMergeResult] = None,
        is_merging: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the merge dialog.

        Args:
            worktree: Worktree to merge.
            merge_result: Result of merge if completed.
            is_merging: Whether merge is in progress.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.worktree = worktree
        self._merge_result = merge_result
        self._is_merging = is_merging

    def compose(self) -> ComposeResult:
        """Compose the dialog content."""
        # Title
        yield Static("⎇ Merge Worktree", classes="dialog-title")

        # Description
        yield Static(
            "Merge changes from this worktree into the base branch.",
            classes="dialog-description",
        )

        # Show result if available
        if self._merge_result:
            result_class = "-success" if self._merge_result.success else "-error"
            with Container(classes=f"merge-result {result_class}"):
                icon = "✓" if self._merge_result.success else "✗"
                title = "Merge Successful" if self._merge_result.success else "Merge Failed"
                yield Static(f"{icon} {title}", classes="result-title")
                yield Static(self._merge_result.message, classes="result-message")
                if self._merge_result.conflict_files:
                    yield Static("Conflicting files:", classes="result-message")
                    for f in self._merge_result.conflict_files[:5]:
                        yield Static(f"  • {f}", classes="result-message")
                    if len(self._merge_result.conflict_files) > 5:
                        remaining = len(self._merge_result.conflict_files) - 5
                        yield Static(f"  ... and {remaining} more", classes="result-message")
        else:
            # Merge info
            with Container(classes="merge-info"):
                with Horizontal(classes="info-row"):
                    yield Static("Source Branch", classes="info-label")
                    yield Static(self.worktree.branch, classes="info-value")
                with Horizontal(classes="info-row"):
                    yield Static("Target Branch", classes="info-label")
                    yield Static(self.worktree.base_branch, classes="info-value")
                with Horizontal(classes="info-row"):
                    yield Static("Changes", classes="info-label")
                    yield Static(
                        f"{self.worktree.commit_count} commits, {self.worktree.files_changed} files",
                        classes="info-value",
                    )

        # Actions
        with Horizontal(classes="dialog-actions"):
            if self._merge_result:
                yield Button("Close", id="btn-cancel", variant="default")
            else:
                yield Button("Cancel", id="btn-cancel", variant="default")
                merge_label = "Merging..." if self._is_merging else "Merge"
                yield Button(
                    merge_label,
                    id="btn-merge",
                    variant="primary",
                    disabled=self._is_merging,
                )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        event.stop()
        if event.button.id == "btn-cancel":
            self.post_message(self.CancelRequested())
        elif event.button.id == "btn-merge":
            self.post_message(self.MergeConfirmed(self.worktree))


class DeleteConfirmDialog(Widget):
    """Dialog for confirming worktree deletion."""

    DEFAULT_CSS = """
    DeleteConfirmDialog {
        width: 50;
        height: auto;
        background: $surface;
        border: solid $error;
        padding: 2;
    }

    DeleteConfirmDialog .dialog-title {
        text-style: bold;
        margin-bottom: 1;
    }

    DeleteConfirmDialog .dialog-description {
        color: $text-muted;
        margin-bottom: 1;
    }

    DeleteConfirmDialog .dialog-warning {
        color: $error;
        margin-bottom: 2;
    }

    DeleteConfirmDialog .branch-name {
        background: $surface-darken-1;
        padding: 1;
        margin-bottom: 2;
    }

    DeleteConfirmDialog .dialog-actions {
        layout: horizontal;
        height: 3;
    }

    DeleteConfirmDialog .dialog-actions Button {
        margin-right: 1;
    }

    DeleteConfirmDialog .dialog-actions .btn-delete {
        background: $error;
        color: $error-foreground;
    }
    """

    class CancelRequested(Message):
        """Message sent when cancel is requested."""

        pass

    class DeleteConfirmed(Message):
        """Message sent when delete is confirmed."""

        def __init__(
            self,
            spec_name: Optional[str] = None,
            terminal_worktree: Optional[TerminalWorktreeConfig] = None,
        ) -> None:
            self.spec_name = spec_name
            self.terminal_worktree = terminal_worktree
            super().__init__()

    def __init__(
        self,
        branch_name: str,
        spec_name: Optional[str] = None,
        terminal_worktree: Optional[TerminalWorktreeConfig] = None,
        is_deleting: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the delete dialog.

        Args:
            branch_name: Branch name to display.
            spec_name: Spec name if task worktree.
            terminal_worktree: Terminal worktree config if terminal worktree.
            is_deleting: Whether deletion is in progress.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._branch_name = branch_name
        self._spec_name = spec_name
        self._terminal_worktree = terminal_worktree
        self._is_deleting = is_deleting

    def compose(self) -> ComposeResult:
        """Compose the dialog content."""
        is_terminal = self._terminal_worktree is not None
        title = "Delete Terminal Worktree?" if is_terminal else "Delete Worktree?"

        yield Static(f"🗑 {title}", classes="dialog-title")

        if is_terminal:
            yield Static(
                "This will permanently delete the worktree and its branch. "
                "Any uncommitted changes will be lost.",
                classes="dialog-description",
            )
        else:
            yield Static(
                "This will permanently delete the worktree and all uncommitted changes.",
                classes="dialog-description",
            )

        yield Static(self._branch_name, classes="branch-name")
        yield Static("This action cannot be undone.", classes="dialog-warning")

        # Actions
        with Horizontal(classes="dialog-actions"):
            yield Button(
                "Cancel",
                id="btn-cancel",
                variant="default",
                disabled=self._is_deleting,
            )
            delete_label = "Deleting..." if self._is_deleting else "Delete"
            yield Button(
                delete_label,
                id="btn-delete",
                classes="btn-delete",
                disabled=self._is_deleting,
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        event.stop()
        if event.button.id == "btn-cancel":
            self.post_message(self.CancelRequested())
        elif event.button.id == "btn-delete":
            self.post_message(
                self.DeleteConfirmed(
                    spec_name=self._spec_name,
                    terminal_worktree=self._terminal_worktree,
                )
            )


class WorktreesScreen(Screen):
    """Worktrees screen for managing git worktrees.

    Provides views for:
    - Task worktrees linked to specs
    - Terminal worktrees for development

    Supports operations:
    - Merge: Merge worktree changes to base branch
    - Copy Path: Copy worktree path to clipboard
    - Delete: Remove worktree and optionally branch
    """

    BINDINGS = [
        Binding("escape", "close_dialog_or_exit", "Close/Exit", show=True),
        Binding("r", "refresh", "Refresh", show=True),
        Binding("m", "merge_selected", "Merge", show=True),
        Binding("c", "copy_path", "Copy Path", show=True),
        Binding("d", "delete_selected", "Delete", show=False),
        Binding("up", "previous", "Previous", show=False),
        Binding("down", "next", "Next", show=False),
        Binding("enter", "select", "Select", show=False),
    ]

    DEFAULT_CSS = """
    WorktreesScreen {
        layout: vertical;
        background: $background;
    }

    WorktreesScreen #worktrees-header {
        height: 4;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    WorktreesScreen #worktrees-header #header-left {
        width: 1fr;
        layout: vertical;
        content-align: left middle;
    }

    WorktreesScreen #worktrees-header #header-title {
        text-style: bold;
    }

    WorktreesScreen #worktrees-header #header-subtitle {
        color: $text-muted;
    }

    WorktreesScreen #worktrees-header #header-actions {
        width: auto;
        layout: horizontal;
        content-align: right middle;
    }

    WorktreesScreen #worktrees-header Button {
        margin-left: 1;
    }

    WorktreesScreen #worktrees-content {
        height: 1fr;
        padding: 1;
    }

    WorktreesScreen .section-header {
        text-style: bold;
        margin-bottom: 1;
        margin-top: 1;
    }

    WorktreesScreen .section-header .section-icon {
        margin-right: 1;
        color: $text-muted;
    }

    WorktreesScreen .loading-state {
        width: 100%;
        height: 100%;
        content-align: center middle;
        color: $text-muted;
    }

    WorktreesScreen .error-state {
        width: 100%;
        height: auto;
        padding: 1;
        margin-bottom: 1;
        background: $error-muted;
        border: solid $error;
    }

    WorktreesScreen .error-icon {
        color: $error;
    }

    WorktreesScreen .error-message {
        color: $text-muted;
        margin-left: 1;
    }

    WorktreesScreen .status-hint {
        height: 1;
        padding: 0 1;
        background: $surface;
        color: $text-muted;
        text-align: center;
    }

    WorktreesScreen #dialog-container {
        width: 100%;
        height: 100%;
        content-align: center middle;
        background: $background 60%;
        display: none;
    }

    WorktreesScreen #dialog-container.-visible {
        display: block;
    }
    """

    # Reactive state
    project_id: Optional[str] = reactive(None)
    is_loading: bool = reactive(False)
    error: Optional[str] = reactive(None)
    selected_spec_name: Optional[str] = reactive(None)

    class RefreshRequested(Message):
        """Message sent when refresh is requested."""

        pass

    class MergeRequested(Message):
        """Message sent when merge is requested."""

        def __init__(self, spec_name: str) -> None:
            self.spec_name = spec_name
            super().__init__()

    class DeleteRequested(Message):
        """Message sent when delete is requested."""

        def __init__(
            self,
            spec_name: Optional[str] = None,
            terminal_worktree: Optional[TerminalWorktreeConfig] = None,
        ) -> None:
            self.spec_name = spec_name
            self.terminal_worktree = terminal_worktree
            super().__init__()

    class PathCopied(Message):
        """Message sent when path is copied."""

        def __init__(self, path: str) -> None:
            self.path = path
            super().__init__()

    def __init__(
        self,
        project_id: Optional[str] = None,
        worktrees: Optional[List[WorktreeListItem]] = None,
        terminal_worktrees: Optional[List[TerminalWorktreeConfig]] = None,
        task_titles: Optional[Dict[str, str]] = None,
        on_refresh: Optional[Callable[[], None]] = None,
        on_merge: Optional[Callable[[str], None]] = None,
        on_delete: Optional[Callable[[str], None]] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the worktrees screen.

        Args:
            project_id: Current project ID.
            worktrees: List of task worktrees.
            terminal_worktrees: List of terminal worktrees.
            task_titles: Mapping of spec_name to task title.
            on_refresh: Callback for refresh.
            on_merge: Callback for merge.
            on_delete: Callback for delete.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self.project_id = project_id
        self._worktrees: List[WorktreeListItem] = worktrees or []
        self._terminal_worktrees: List[TerminalWorktreeConfig] = terminal_worktrees or []
        self._task_titles: Dict[str, str] = task_titles or {}
        self._on_refresh = on_refresh
        self._on_merge = on_merge
        self._on_delete = on_delete
        self._show_merge_dialog = False
        self._show_delete_dialog = False
        self._merge_worktree: Optional[WorktreeListItem] = None
        self._delete_spec_name: Optional[str] = None
        self._delete_terminal_worktree: Optional[TerminalWorktreeConfig] = None
        self._merge_result: Optional[WorktreeMergeResult] = None
        self._is_merging = False
        self._is_deleting = False

    @property
    def worktrees(self) -> List[WorktreeListItem]:
        """Get task worktrees."""
        return self._worktrees

    @property
    def terminal_worktrees(self) -> List[TerminalWorktreeConfig]:
        """Get terminal worktrees."""
        return self._terminal_worktrees

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        # Header
        with Container(id="worktrees-header"):
            with Container(id="header-left"):
                yield Static("⎇ Worktrees", id="header-title")
                yield Static(
                    "Manage isolated workspaces for your Auto Claude tasks",
                    id="header-subtitle",
                )
            with Container(id="header-actions"):
                yield Button("Refresh", id="btn-refresh", variant="default")

        # Main content area
        with Container(id="worktrees-content"):
            if self.is_loading and not self._worktrees and not self._terminal_worktrees:
                yield Static("Loading worktrees...", classes="loading-state")
            elif not self._worktrees and not self._terminal_worktrees:
                yield EmptyWorktreesState(id="empty-state")
            else:
                # Error message
                if self.error:
                    with Horizontal(classes="error-state"):
                        yield Static("⚠", classes="error-icon")
                        yield Static(self.error, classes="error-message")

                with VerticalScroll():
                    # Task Worktrees section
                    if self._worktrees:
                        with Horizontal(classes="section-header"):
                            yield Static("⎇", classes="section-icon")
                            yield Static("Task Worktrees")
                        for wt in self._worktrees:
                            task_title = self._task_titles.get(wt.spec_name)
                            yield TaskWorktreeCard(
                                wt,
                                task_title=task_title,
                                is_selected=wt.spec_name == self.selected_spec_name,
                                id=f"task-wt-{wt.spec_name}",
                            )

                    # Terminal Worktrees section
                    if self._terminal_worktrees:
                        with Horizontal(classes="section-header"):
                            yield Static("📁", classes="section-icon")
                            yield Static("Terminal Worktrees")
                        for wt in self._terminal_worktrees:
                            yield TerminalWorktreeCard(
                                wt,
                                id=f"terminal-wt-{wt.name}",
                            )

        # Status hint
        yield Static(
            "↑ ↓ Navigate | Enter Select | m Merge | c Copy Path | r Refresh",
            classes="status-hint",
        )

        # Dialog container
        yield Container(id="dialog-container")

    # ========================================
    # Actions
    # ========================================

    def action_close_dialog_or_exit(self) -> None:
        """Close dialog or exit screen."""
        if self._show_merge_dialog or self._show_delete_dialog:
            self._hide_dialogs()
        else:
            self.app.pop_screen()

    def action_refresh(self) -> None:
        """Refresh the worktrees list."""
        if self._on_refresh:
            self._on_refresh()
        self.post_message(self.RefreshRequested())
        self.notify("Refreshing worktrees...")

    def action_merge_selected(self) -> None:
        """Merge the selected worktree."""
        if self.selected_spec_name:
            worktree = self._get_worktree_by_spec(self.selected_spec_name)
            if worktree:
                self._show_merge_dialog_for(worktree)

    def action_copy_path(self) -> None:
        """Copy path of selected worktree."""
        if self.selected_spec_name:
            worktree = self._get_worktree_by_spec(self.selected_spec_name)
            if worktree:
                self._copy_path(worktree.path)

    def action_delete_selected(self) -> None:
        """Delete the selected worktree."""
        if self.selected_spec_name:
            worktree = self._get_worktree_by_spec(self.selected_spec_name)
            if worktree:
                self._show_delete_dialog_for(worktree=worktree)

    def action_previous(self) -> None:
        """Select previous worktree."""
        if not self._worktrees:
            return

        if not self.selected_spec_name:
            self.selected_spec_name = self._worktrees[0].spec_name
        else:
            for i, wt in enumerate(self._worktrees):
                if wt.spec_name == self.selected_spec_name:
                    if i > 0:
                        self.selected_spec_name = self._worktrees[i - 1].spec_name
                    break

    def action_next(self) -> None:
        """Select next worktree."""
        if not self._worktrees:
            return

        if not self.selected_spec_name:
            self.selected_spec_name = self._worktrees[0].spec_name
        else:
            for i, wt in enumerate(self._worktrees):
                if wt.spec_name == self.selected_spec_name:
                    if i < len(self._worktrees) - 1:
                        self.selected_spec_name = self._worktrees[i + 1].spec_name
                    break

    def action_select(self) -> None:
        """Select/focus the current worktree."""
        if self.selected_spec_name:
            self.action_merge_selected()

    # ========================================
    # Event Handlers
    # ========================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-refresh":
            self.action_refresh()

    def on_task_worktree_card_selected(
        self, event: TaskWorktreeCard.Selected
    ) -> None:
        """Handle worktree selection."""
        self.selected_spec_name = event.spec_name
        self._update_card_selection()

    def on_task_worktree_card_merge_requested(
        self, event: TaskWorktreeCard.MergeRequested
    ) -> None:
        """Handle merge request."""
        self._show_merge_dialog_for(event.worktree)

    def on_task_worktree_card_copy_path_requested(
        self, event: TaskWorktreeCard.CopyPathRequested
    ) -> None:
        """Handle copy path request."""
        self._copy_path(event.path)

    def on_task_worktree_card_delete_requested(
        self, event: TaskWorktreeCard.DeleteRequested
    ) -> None:
        """Handle delete request."""
        self._show_delete_dialog_for(worktree=event.worktree)

    def on_terminal_worktree_card_copy_path_requested(
        self, event: TerminalWorktreeCard.CopyPathRequested
    ) -> None:
        """Handle copy path request for terminal worktree."""
        self._copy_path(event.path)

    def on_terminal_worktree_card_delete_requested(
        self, event: TerminalWorktreeCard.DeleteRequested
    ) -> None:
        """Handle delete request for terminal worktree."""
        self._show_delete_dialog_for(terminal_worktree=event.worktree)

    def on_merge_confirm_dialog_cancel_requested(
        self, event: MergeConfirmDialog.CancelRequested
    ) -> None:
        """Handle merge dialog cancel."""
        self._hide_dialogs()

    def on_merge_confirm_dialog_merge_confirmed(
        self, event: MergeConfirmDialog.MergeConfirmed
    ) -> None:
        """Handle merge confirmation."""
        self._perform_merge(event.worktree)

    def on_delete_confirm_dialog_cancel_requested(
        self, event: DeleteConfirmDialog.CancelRequested
    ) -> None:
        """Handle delete dialog cancel."""
        self._hide_dialogs()

    def on_delete_confirm_dialog_delete_confirmed(
        self, event: DeleteConfirmDialog.DeleteConfirmed
    ) -> None:
        """Handle delete confirmation."""
        self._perform_delete(
            spec_name=event.spec_name,
            terminal_worktree=event.terminal_worktree,
        )

    # ========================================
    # Internal Methods
    # ========================================

    def _get_worktree_by_spec(self, spec_name: str) -> Optional[WorktreeListItem]:
        """Get worktree by spec name."""
        for wt in self._worktrees:
            if wt.spec_name == spec_name:
                return wt
        return None

    def _update_card_selection(self) -> None:
        """Update card selection state."""
        for wt in self._worktrees:
            try:
                card = self.query_one(f"#task-wt-{wt.spec_name}", TaskWorktreeCard)
                card.is_selected = wt.spec_name == self.selected_spec_name
            except Exception:
                pass

    def _show_merge_dialog_for(self, worktree: WorktreeListItem) -> None:
        """Show merge dialog for a worktree."""
        self._show_merge_dialog = True
        self._merge_worktree = worktree
        self._merge_result = None
        self._is_merging = False
        self._update_dialog()

    def _show_delete_dialog_for(
        self,
        worktree: Optional[WorktreeListItem] = None,
        terminal_worktree: Optional[TerminalWorktreeConfig] = None,
    ) -> None:
        """Show delete dialog."""
        self._show_delete_dialog = True
        self._delete_spec_name = worktree.spec_name if worktree else None
        self._delete_terminal_worktree = terminal_worktree
        self._is_deleting = False
        self._update_dialog()

    def _hide_dialogs(self) -> None:
        """Hide all dialogs."""
        self._show_merge_dialog = False
        self._show_delete_dialog = False
        self._merge_worktree = None
        self._merge_result = None
        self._delete_spec_name = None
        self._delete_terminal_worktree = None
        self._update_dialog()

    def _update_dialog(self) -> None:
        """Update dialog container content."""
        try:
            container = self.query_one("#dialog-container", Container)

            # Clear existing dialog
            for child in list(container.children):
                child.remove()

            if self._show_merge_dialog and self._merge_worktree:
                container.add_class("-visible")
                dialog = MergeConfirmDialog(
                    self._merge_worktree,
                    merge_result=self._merge_result,
                    is_merging=self._is_merging,
                )
                container.mount(dialog)
            elif self._show_delete_dialog:
                container.add_class("-visible")
                if self._delete_terminal_worktree:
                    branch_name = self._delete_terminal_worktree.name
                    if self._delete_terminal_worktree.branch_name:
                        branch_name += f" ({self._delete_terminal_worktree.branch_name})"
                    dialog = DeleteConfirmDialog(
                        branch_name,
                        terminal_worktree=self._delete_terminal_worktree,
                        is_deleting=self._is_deleting,
                    )
                else:
                    worktree = self._get_worktree_by_spec(self._delete_spec_name) if self._delete_spec_name else None
                    branch_name = worktree.branch if worktree else self._delete_spec_name or ""
                    dialog = DeleteConfirmDialog(
                        branch_name,
                        spec_name=self._delete_spec_name,
                        is_deleting=self._is_deleting,
                    )
                container.mount(dialog)
            else:
                container.remove_class("-visible")
        except Exception:
            pass

    def _copy_path(self, path: str) -> None:
        """Copy path to clipboard."""
        # Note: In a real implementation, this would use platform clipboard
        # For now, just post a message and show notification
        self.post_message(self.PathCopied(path))
        self.notify(f"Copied: {truncate_path(path, 30)}")

    def _perform_merge(self, worktree: WorktreeListItem) -> None:
        """Perform merge operation."""
        self._is_merging = True
        self._update_dialog()

        if self._on_merge:
            self._on_merge(worktree.spec_name)

        self.post_message(self.MergeRequested(worktree.spec_name))

    def _perform_delete(
        self,
        spec_name: Optional[str] = None,
        terminal_worktree: Optional[TerminalWorktreeConfig] = None,
    ) -> None:
        """Perform delete operation."""
        self._is_deleting = True
        self._update_dialog()

        if self._on_delete and spec_name:
            self._on_delete(spec_name)

        self.post_message(
            self.DeleteRequested(
                spec_name=spec_name,
                terminal_worktree=terminal_worktree,
            )
        )

    # ========================================
    # Public API
    # ========================================

    def set_worktrees(
        self,
        worktrees: List[WorktreeListItem],
        terminal_worktrees: Optional[List[TerminalWorktreeConfig]] = None,
    ) -> None:
        """Set the worktrees lists.

        Args:
            worktrees: List of task worktrees.
            terminal_worktrees: List of terminal worktrees.
        """
        self._worktrees = worktrees
        if terminal_worktrees is not None:
            self._terminal_worktrees = terminal_worktrees
        self.refresh()

    def set_task_titles(self, titles: Dict[str, str]) -> None:
        """Set task titles mapping.

        Args:
            titles: Mapping of spec_name to task title.
        """
        self._task_titles = titles
        self.refresh()

    def set_loading(self, loading: bool) -> None:
        """Set loading state.

        Args:
            loading: Whether loading is in progress.
        """
        self.is_loading = loading
        self.refresh()

    def set_error(self, error: Optional[str]) -> None:
        """Set error message.

        Args:
            error: Error message or None to clear.
        """
        self.error = error
        self.refresh()

    def set_merge_result(self, result: WorktreeMergeResult) -> None:
        """Set merge result and update dialog.

        Args:
            result: Merge result.
        """
        self._merge_result = result
        self._is_merging = False
        self._update_dialog()

        if result.success:
            self.notify("Merge successful!")
        else:
            self.notify(f"Merge failed: {result.message}", severity="error")

    def complete_delete(self, success: bool, message: str = "") -> None:
        """Complete delete operation.

        Args:
            success: Whether delete was successful.
            message: Optional message.
        """
        self._is_deleting = False
        if success:
            self._hide_dialogs()
            self.notify("Worktree deleted successfully")
            self.action_refresh()
        else:
            self.notify(f"Delete failed: {message}", severity="error")
            self._update_dialog()

    def get_worktree_count(self) -> int:
        """Get total worktree count.

        Returns:
            Number of worktrees.
        """
        return len(self._worktrees) + len(self._terminal_worktrees)

    def has_worktrees(self) -> bool:
        """Check if there are any worktrees.

        Returns:
            True if there are worktrees.
        """
        return bool(self._worktrees or self._terminal_worktrees)
