"""
Task Card Widget - Card component for displaying task information in Kanban board.

This widget provides a task card matching the React TaskCard.tsx component,
including title, status badge, metadata (priority, complexity), and keyboard
navigation support for actions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Literal, Optional

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Button, Label, ProgressBar, Static


# Type aliases matching React frontend types
TaskStatus = Literal["backlog", "in_progress", "ai_review", "human_review", "done"]
SubtaskStatus = Literal["pending", "in_progress", "completed", "failed"]
TaskCategory = Literal[
    "feature",
    "bug_fix",
    "refactoring",
    "documentation",
    "security",
    "performance",
    "ui_ux",
    "infrastructure",
    "testing",
]
TaskComplexity = Literal["trivial", "small", "medium", "large", "complex"]
TaskPriority = Literal["low", "medium", "high", "urgent"]
TaskImpact = Literal["low", "medium", "high", "critical"]
ReviewReason = Literal["completed", "errors", "qa_rejected", "plan_review"]
ExecutionPhase = Literal[
    "idle", "planning", "coding", "qa_review", "qa_fixing", "complete", "failed"
]


# Constants matching React frontend constants/task.ts
TASK_STATUS_LABELS = {
    "backlog": "Planning",
    "in_progress": "In Progress",
    "ai_review": "AI Review",
    "human_review": "Human Review",
    "done": "Done",
}

TASK_CATEGORY_LABELS = {
    "feature": "Feature",
    "bug_fix": "Bug Fix",
    "refactoring": "Refactoring",
    "documentation": "Docs",
    "security": "Security",
    "performance": "Performance",
    "ui_ux": "UI/UX",
    "infrastructure": "Infrastructure",
    "testing": "Testing",
}

TASK_CATEGORY_ICONS = {
    "feature": "T",  # Target
    "bug_fix": "B",  # Bug
    "refactoring": "R",  # Wrench
    "documentation": "D",  # FileCode
    "security": "S",  # Shield
    "performance": "P",  # Gauge
    "ui_ux": "U",  # Palette
    "infrastructure": "I",  # Wrench
    "testing": "T",  # FileCode
}

TASK_COMPLEXITY_LABELS = {
    "trivial": "Trivial",
    "small": "Small",
    "medium": "Medium",
    "large": "Large",
    "complex": "Complex",
}

TASK_PRIORITY_LABELS = {
    "low": "Low",
    "medium": "Medium",
    "high": "High",
    "urgent": "Urgent",
}

TASK_IMPACT_LABELS = {
    "low": "Low Impact",
    "medium": "Medium Impact",
    "high": "High Impact",
    "critical": "Critical",
}

EXECUTION_PHASE_LABELS = {
    "idle": "Idle",
    "planning": "Planning",
    "coding": "Coding",
    "qa_review": "AI Review",
    "qa_fixing": "Fixing Issues",
    "complete": "Complete",
    "failed": "Failed",
}

REVIEW_REASON_LABELS = {
    "completed": "Complete",
    "errors": "Has Errors",
    "qa_rejected": "QA Issues",
    "plan_review": "Review Plan",
}


@dataclass
class Subtask:
    """Subtask data structure."""

    id: str
    title: str
    description: str
    status: SubtaskStatus
    files: List[str] = field(default_factory=list)


@dataclass
class ExecutionProgress:
    """Execution progress data structure."""

    phase: ExecutionPhase
    phase_progress: int = 0  # 0-100 within current phase
    overall_progress: int = 0  # 0-100 overall
    current_subtask: Optional[str] = None
    message: Optional[str] = None


@dataclass
class TaskMetadata:
    """Task metadata from ideation or manual entry."""

    category: Optional[TaskCategory] = None
    complexity: Optional[TaskComplexity] = None
    impact: Optional[TaskImpact] = None
    priority: Optional[TaskPriority] = None
    archived_at: Optional[str] = None


@dataclass
class Task:
    """Task data structure matching React frontend types."""

    id: str
    spec_id: str
    project_id: str
    title: str
    description: str
    status: TaskStatus
    subtasks: List[Subtask] = field(default_factory=list)
    metadata: Optional[TaskMetadata] = None
    execution_progress: Optional[ExecutionProgress] = None
    review_reason: Optional[ReviewReason] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


def format_relative_time(dt: datetime) -> str:
    """Format a datetime as a relative time string.

    Args:
        dt: The datetime to format.

    Returns:
        A human-readable relative time string.
    """
    now = datetime.now()
    diff = now - dt
    seconds = int(diff.total_seconds())

    if seconds < 60:
        return "just now"
    elif seconds < 3600:
        minutes = seconds // 60
        return f"{minutes}m ago"
    elif seconds < 86400:
        hours = seconds // 3600
        return f"{hours}h ago"
    elif seconds < 604800:
        days = seconds // 86400
        return f"{days}d ago"
    else:
        weeks = seconds // 604800
        return f"{weeks}w ago"


def truncate_text(text: str, max_length: int = 50) -> str:
    """Truncate text to a maximum length with ellipsis.

    Args:
        text: The text to truncate.
        max_length: Maximum length before truncation.

    Returns:
        Truncated text with ellipsis if needed.
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


class StatusBadge(Static):
    """Status badge widget for displaying task status."""

    DEFAULT_CSS = """
    StatusBadge {
        padding: 0 1;
        min-width: 10;
        height: 1;
        text-align: center;
    }

    StatusBadge.-backlog {
        background: $muted;
        color: $text-muted;
    }

    StatusBadge.-in-progress {
        background: $info;
        color: $info-foreground;
    }

    StatusBadge.-ai-review {
        background: $warning;
        color: $warning-foreground;
    }

    StatusBadge.-human-review {
        background: $purple;
        color: $purple-foreground;
    }

    StatusBadge.-done {
        background: $success;
        color: $success-foreground;
    }

    StatusBadge.-stuck {
        background: $warning;
        color: $warning-foreground;
    }

    StatusBadge.-phase {
        background: $info;
        color: $info-foreground;
    }
    """

    def __init__(self, status: str, label: str, **kwargs) -> None:
        """Initialize the status badge.

        Args:
            status: The status key for styling.
            label: The display label.
            **kwargs: Additional arguments passed to Static.
        """
        super().__init__(label, **kwargs)
        # Convert status to CSS class format (e.g., in_progress -> -in-progress)
        css_status = status.replace("_", "-")
        self.add_class(f"-{css_status}")


class MetadataBadge(Static):
    """Badge for displaying metadata like priority, complexity, category."""

    DEFAULT_CSS = """
    MetadataBadge {
        padding: 0 1;
        height: 1;
        text-align: center;
    }

    MetadataBadge.-category {
        background: $primary;
        color: $primary-foreground;
    }

    MetadataBadge.-complexity-trivial {
        background: $success;
        color: $success-foreground;
    }

    MetadataBadge.-complexity-small {
        background: $info;
        color: $info-foreground;
    }

    MetadataBadge.-complexity-medium {
        background: $warning;
        color: $warning-foreground;
    }

    MetadataBadge.-complexity-large,
    MetadataBadge.-complexity-complex {
        background: $error;
        color: $error-foreground;
    }

    MetadataBadge.-priority-high,
    MetadataBadge.-priority-urgent {
        background: $error;
        color: $error-foreground;
    }

    MetadataBadge.-impact-high,
    MetadataBadge.-impact-critical {
        background: $warning;
        color: $warning-foreground;
    }
    """

    def __init__(
        self, badge_type: str, value: str, label: str, **kwargs
    ) -> None:
        """Initialize the metadata badge.

        Args:
            badge_type: The type of badge (category, complexity, priority, impact).
            value: The value for styling class.
            label: The display label.
            **kwargs: Additional arguments passed to Static.
        """
        super().__init__(label, **kwargs)
        self.add_class(f"-{badge_type}")
        if badge_type != "category":
            self.add_class(f"-{badge_type}-{value}")


class SubtaskProgress(Widget):
    """Widget for displaying subtask progress."""

    DEFAULT_CSS = """
    SubtaskProgress {
        height: 2;
        width: 100%;
        layout: vertical;
    }

    SubtaskProgress .progress-label {
        height: 1;
        color: $text-muted;
    }

    SubtaskProgress ProgressBar {
        height: 1;
        width: 100%;
    }
    """

    def __init__(
        self,
        completed: int,
        total: int,
        **kwargs,
    ) -> None:
        """Initialize the subtask progress widget.

        Args:
            completed: Number of completed subtasks.
            total: Total number of subtasks.
            **kwargs: Additional arguments passed to Widget.
        """
        super().__init__(**kwargs)
        self.completed = completed
        self.total = total

    def compose(self) -> ComposeResult:
        """Compose the progress widget."""
        progress_percent = (
            (self.completed / self.total * 100) if self.total > 0 else 0
        )
        yield Static(
            f"Subtasks: {self.completed}/{self.total}", classes="progress-label"
        )
        yield ProgressBar(total=100, show_eta=False)

    def on_mount(self) -> None:
        """Initialize progress bar value on mount."""
        progress_bar = self.query_one(ProgressBar)
        progress_percent = (
            (self.completed / self.total * 100) if self.total > 0 else 0
        )
        progress_bar.advance(progress_percent)


class TaskCard(Widget):
    """Task card widget for Kanban board.

    Displays task information including title, status, metadata, and progress.
    Supports keyboard navigation and actions (start, stop, recover).

    Attributes:
        task: The task data to display.
        is_selected: Whether this card is currently selected.
        is_stuck: Whether the task appears stuck.
    """

    DEFAULT_CSS = """
    TaskCard {
        width: 100%;
        height: auto;
        min-height: 5;
        background: $surface;
        border: solid $border;
        padding: 1;
        margin-bottom: 1;
    }

    TaskCard:hover {
        background: $surface-lighten-1;
    }

    TaskCard:focus {
        border: solid $primary;
    }

    TaskCard.-selected {
        border: solid $primary;
        background: $accent;
    }

    TaskCard.-running {
        border: solid $info;
    }

    TaskCard.-stuck {
        border: solid $warning;
    }

    TaskCard.-archived {
        opacity: 0.6;
    }

    TaskCard .task-title {
        text-style: bold;
        color: $foreground;
        height: auto;
    }

    TaskCard .task-description {
        color: $text-muted;
        height: auto;
        margin-top: 1;
    }

    TaskCard .badge-container {
        layout: horizontal;
        height: auto;
        margin-top: 1;
    }

    TaskCard .badge-container > * {
        margin-right: 1;
    }

    TaskCard .task-footer {
        layout: horizontal;
        height: 3;
        margin-top: 1;
        align: left middle;
    }

    TaskCard .task-footer .time-label {
        color: $text-muted;
    }

    TaskCard .task-footer .spacer {
        width: 1fr;
    }

    TaskCard .task-footer Button {
        min-width: 8;
        height: 3;
    }
    """

    # Reactive attributes
    is_selected: bool = reactive(False)
    is_stuck: bool = reactive(False)

    class Selected(Message):
        """Message sent when the card is selected."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    class StartRequested(Message):
        """Message sent when start action is requested."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    class StopRequested(Message):
        """Message sent when stop action is requested."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    class RecoverRequested(Message):
        """Message sent when recover action is requested."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    class ArchiveRequested(Message):
        """Message sent when archive action is requested."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    def __init__(
        self,
        task: Task,
        is_selected: bool = False,
        is_stuck: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the task card.

        Args:
            task: The task data to display.
            is_selected: Whether this card is selected.
            is_stuck: Whether the task is stuck.
            **kwargs: Additional arguments passed to Widget.
        """
        super().__init__(**kwargs)
        self.task = task
        self.is_selected = is_selected
        self.is_stuck = is_stuck
        self.can_focus = True

        # Set ID for easy querying
        self.id = f"task-card-{task.id}"

    def _get_completed_subtasks(self) -> int:
        """Get the number of completed subtasks."""
        return sum(1 for s in self.task.subtasks if s.status == "completed")

    def _get_status_label(self) -> str:
        """Get the display label for the current status."""
        if self.is_stuck:
            return "Stuck"

        # Show execution phase if actively running
        if (
            self.task.execution_progress
            and self.task.execution_progress.phase not in ("idle", "complete", "failed")
            and self.task.status == "in_progress"
        ):
            return EXECUTION_PHASE_LABELS.get(
                self.task.execution_progress.phase, "Running"
            )

        return TASK_STATUS_LABELS.get(self.task.status, "Unknown")

    def _is_running(self) -> bool:
        """Check if the task is currently running."""
        return self.task.status == "in_progress" and not self.is_stuck

    def compose(self) -> ComposeResult:
        """Compose the task card content."""
        # Title
        yield Static(
            truncate_text(self.task.title, 40), classes="task-title"
        )

        # Description (if present)
        if self.task.description:
            yield Static(
                truncate_text(self.task.description, 60),
                classes="task-description",
            )

        # Badge container for status and metadata
        with Horizontal(classes="badge-container"):
            # Status badge
            status_class = "phase" if self._is_running() else self.task.status
            yield StatusBadge(
                status_class, self._get_status_label(), classes="status-badge"
            )

            # Category badge (if set)
            if self.task.metadata and self.task.metadata.category:
                icon = TASK_CATEGORY_ICONS.get(self.task.metadata.category, "")
                label = TASK_CATEGORY_LABELS.get(
                    self.task.metadata.category, ""
                )
                yield MetadataBadge(
                    "category",
                    self.task.metadata.category,
                    f"{icon} {label}",
                )

            # Complexity badge (if set)
            if self.task.metadata and self.task.metadata.complexity:
                label = TASK_COMPLEXITY_LABELS.get(
                    self.task.metadata.complexity, ""
                )
                yield MetadataBadge(
                    "complexity",
                    self.task.metadata.complexity,
                    label,
                )

            # Priority badge (only high/urgent)
            if self.task.metadata and self.task.metadata.priority in (
                "high",
                "urgent",
            ):
                label = TASK_PRIORITY_LABELS.get(
                    self.task.metadata.priority, ""
                )
                yield MetadataBadge(
                    "priority",
                    self.task.metadata.priority,
                    label,
                )

            # Impact badge (only high/critical)
            if self.task.metadata and self.task.metadata.impact in (
                "high",
                "critical",
            ):
                label = TASK_IMPACT_LABELS.get(self.task.metadata.impact, "")
                yield MetadataBadge(
                    "impact",
                    self.task.metadata.impact,
                    label,
                )

        # Subtask progress (if has subtasks)
        if self.task.subtasks:
            completed = self._get_completed_subtasks()
            yield SubtaskProgress(completed, len(self.task.subtasks))

        # Footer with time and action button
        with Horizontal(classes="task-footer"):
            yield Static(
                f"@ {format_relative_time(self.task.updated_at)}",
                classes="time-label",
            )
            yield Static("", classes="spacer")

            # Action button based on status
            if self.is_stuck:
                yield Button("Recover", id="btn-recover", variant="warning")
            elif self.task.status == "done" and not (
                self.task.metadata and self.task.metadata.archived_at
            ):
                yield Button("Archive", id="btn-archive", variant="default")
            elif self.task.status in ("backlog", "in_progress"):
                if self._is_running():
                    yield Button("Stop", id="btn-stop", variant="error")
                else:
                    yield Button("Start", id="btn-start", variant="primary")

    def on_mount(self) -> None:
        """Update classes on mount."""
        self._update_classes()

    def _update_classes(self) -> None:
        """Update CSS classes based on state."""
        self.set_class(self.is_selected, "-selected")
        self.set_class(self._is_running(), "-running")
        self.set_class(self.is_stuck, "-stuck")
        self.set_class(
            bool(self.task.metadata and self.task.metadata.archived_at),
            "-archived",
        )

    def watch_is_selected(self, value: bool) -> None:
        """React to selection changes."""
        self.set_class(value, "-selected")

    def watch_is_stuck(self, value: bool) -> None:
        """React to stuck state changes."""
        self.set_class(value, "-stuck")

    def on_click(self) -> None:
        """Handle click events - select the card."""
        self.post_message(self.Selected(self.task.id))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events.

        Args:
            event: The button pressed event.
        """
        event.stop()  # Prevent click from bubbling to card

        if event.button.id == "btn-start":
            self.post_message(self.StartRequested(self.task.id))
        elif event.button.id == "btn-stop":
            self.post_message(self.StopRequested(self.task.id))
        elif event.button.id == "btn-recover":
            self.post_message(self.RecoverRequested(self.task.id))
        elif event.button.id == "btn-archive":
            self.post_message(self.ArchiveRequested(self.task.id))

    def key_enter(self) -> None:
        """Handle Enter key - same as click."""
        self.post_message(self.Selected(self.task.id))

    def key_space(self) -> None:
        """Handle Space key - toggle start/stop."""
        if self.is_stuck:
            self.post_message(self.RecoverRequested(self.task.id))
        elif self._is_running():
            self.post_message(self.StopRequested(self.task.id))
        elif self.task.status in ("backlog", "in_progress"):
            self.post_message(self.StartRequested(self.task.id))

    def update_task(self, task: Task) -> None:
        """Update the task data and refresh the widget.

        Args:
            task: The new task data.
        """
        self.task = task
        self._update_classes()
        self.refresh()
