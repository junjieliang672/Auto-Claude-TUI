"""
Task Detail Modal - Modal screen for viewing and editing task details.

This widget provides a comprehensive task detail view matching the React
TaskDetailModal.tsx component, including:
- Task metadata (status, category, complexity, etc.)
- Subtask list with progress
- QA report viewing
- Action buttons (Start, Stop, Recover, Delete, Merge, Discard)
- Tabbed interface for Overview, Subtasks, and Logs

Equivalent to: apps/frontend/src/renderer/components/task-detail/TaskDetailModal.tsx
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.message import Message
from textual.reactive import reactive
from textual.screen import ModalScreen
from textual.widgets import (
    Button,
    Label,
    ProgressBar,
    Rule,
    Static,
    TabbedContent,
    TabPane,
    TextArea,
)

from widgets.task_card import (
    ExecutionProgress,
    Subtask,
    Task,
    TaskMetadata,
    TaskStatus,
    SubtaskStatus,
    EXECUTION_PHASE_LABELS,
    REVIEW_REASON_LABELS,
    TASK_CATEGORY_ICONS,
    TASK_CATEGORY_LABELS,
    TASK_COMPLEXITY_LABELS,
    TASK_IMPACT_LABELS,
    TASK_PRIORITY_LABELS,
    TASK_STATUS_LABELS,
    format_relative_time,
    truncate_text,
    MetadataBadge,
    StatusBadge,
)


# Subtask status icons
SUBTASK_STATUS_ICONS = {
    "pending": "○",
    "in_progress": "◐",
    "completed": "●",
    "failed": "✗",
}


def calculate_progress(subtasks: List[Subtask]) -> int:
    """Calculate progress percentage from subtasks.

    Args:
        subtasks: List of subtasks.

    Returns:
        Progress percentage (0-100).
    """
    if not subtasks:
        return 0
    completed = sum(1 for s in subtasks if s.status == "completed")
    return int((completed / len(subtasks)) * 100)


class SubtaskItem(Static):
    """Individual subtask item widget."""

    DEFAULT_CSS = """
    SubtaskItem {
        width: 100%;
        height: auto;
        min-height: 3;
        padding: 0 1;
        margin-bottom: 1;
        background: $surface;
        border: solid $border;
    }

    SubtaskItem.-completed {
        opacity: 0.7;
    }

    SubtaskItem.-in-progress {
        border-left: tall $info;
    }

    SubtaskItem.-failed {
        border-left: tall $error;
    }

    SubtaskItem .subtask-header {
        layout: horizontal;
        height: 2;
    }

    SubtaskItem .subtask-icon {
        width: 3;
        content-align: center middle;
    }

    SubtaskItem .subtask-icon.-completed {
        color: $success;
    }

    SubtaskItem .subtask-icon.-in-progress {
        color: $info;
    }

    SubtaskItem .subtask-icon.-failed {
        color: $error;
    }

    SubtaskItem .subtask-icon.-pending {
        color: $text-muted;
    }

    SubtaskItem .subtask-title {
        width: 1fr;
        content-align: left middle;
    }

    SubtaskItem .subtask-description {
        color: $text-muted;
        padding-left: 3;
        margin-bottom: 1;
    }

    SubtaskItem .subtask-files {
        padding-left: 3;
        color: $text-muted;
    }
    """

    def __init__(self, subtask: Subtask, index: int, **kwargs) -> None:
        """Initialize subtask item.

        Args:
            subtask: The subtask data.
            index: The subtask index.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.subtask = subtask
        self.index = index

        # Add status class
        self.add_class(f"-{subtask.status.replace('_', '-')}")

    def compose(self) -> ComposeResult:
        """Compose subtask content."""
        icon = SUBTASK_STATUS_ICONS.get(self.subtask.status, "○")

        with Container(classes="subtask-header"):
            yield Static(
                icon,
                classes=f"subtask-icon -{self.subtask.status.replace('_', '-')}",
            )
            yield Static(
                f"{self.index + 1}. {truncate_text(self.subtask.title, 60)}",
                classes="subtask-title",
            )

        if self.subtask.description:
            yield Static(
                truncate_text(self.subtask.description, 80),
                classes="subtask-description",
            )

        if self.subtask.files:
            files_text = ", ".join(self.subtask.files[:3])
            if len(self.subtask.files) > 3:
                files_text += f" +{len(self.subtask.files) - 3} more"
            yield Static(f"Files: {files_text}", classes="subtask-files")


class MetadataRow(Static):
    """Row for displaying task metadata."""

    DEFAULT_CSS = """
    MetadataRow {
        height: 2;
        layout: horizontal;
        margin-bottom: 1;
    }

    MetadataRow .meta-label {
        width: 12;
        color: $text-muted;
        content-align: left middle;
    }

    MetadataRow .meta-value {
        width: 1fr;
        content-align: left middle;
    }
    """

    def __init__(self, label: str, value: str, **kwargs) -> None:
        """Initialize metadata row.

        Args:
            label: The label text.
            value: The value text.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.label = label
        self.value = value

    def compose(self) -> ComposeResult:
        """Compose metadata row."""
        yield Static(f"{self.label}:", classes="meta-label")
        yield Static(self.value, classes="meta-value")


class ConfirmDialog(ModalScreen[bool]):
    """Confirmation dialog for destructive actions."""

    BINDINGS = [
        Binding("escape", "dismiss(False)", "Cancel"),
        Binding("enter", "confirm", "Confirm"),
    ]

    DEFAULT_CSS = """
    ConfirmDialog {
        align: center middle;
        background: $background 60%;
    }

    ConfirmDialog .confirm-dialog {
        width: 50;
        height: auto;
        max-height: 20;
        background: $surface;
        border: solid $border;
        padding: 1;
    }

    ConfirmDialog .dialog-title {
        text-style: bold;
        color: $foreground;
        margin-bottom: 1;
    }

    ConfirmDialog .dialog-message {
        color: $text-muted;
        margin-bottom: 1;
    }

    ConfirmDialog .dialog-warning {
        color: $error;
        margin-bottom: 1;
    }

    ConfirmDialog .dialog-buttons {
        layout: horizontal;
        height: auto;
        margin-top: 1;
        align: right middle;
    }

    ConfirmDialog .dialog-buttons Button {
        margin-left: 1;
    }
    """

    def __init__(
        self,
        title: str,
        message: str,
        warning: Optional[str] = None,
        confirm_label: str = "Confirm",
        cancel_label: str = "Cancel",
        destructive: bool = False,
        **kwargs,
    ) -> None:
        """Initialize confirm dialog.

        Args:
            title: Dialog title.
            message: Main message.
            warning: Optional warning text.
            confirm_label: Label for confirm button.
            cancel_label: Label for cancel button.
            destructive: Whether this is a destructive action.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.title_text = title
        self.message = message
        self.warning = warning
        self.confirm_label = confirm_label
        self.cancel_label = cancel_label
        self.destructive = destructive

    def compose(self) -> ComposeResult:
        """Compose dialog content."""
        with Vertical(classes="confirm-dialog"):
            yield Static(self.title_text, classes="dialog-title")
            yield Static(self.message, classes="dialog-message")
            if self.warning:
                yield Static(self.warning, classes="dialog-warning")
            with Horizontal(classes="dialog-buttons"):
                yield Button(
                    self.cancel_label, id="btn-cancel", variant="default"
                )
                yield Button(
                    self.confirm_label,
                    id="btn-confirm",
                    variant="error" if self.destructive else "primary",
                )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press."""
        if event.button.id == "btn-confirm":
            self.dismiss(True)
        else:
            self.dismiss(False)

    def action_confirm(self) -> None:
        """Confirm action."""
        self.dismiss(True)


class TaskDetailModal(ModalScreen[Optional[str]]):
    """Modal screen for viewing and editing task details.

    Provides a comprehensive task detail view with:
    - Overview tab: Metadata, status, progress
    - Subtasks tab: List of subtasks with status
    - Logs tab: Placeholder for execution logs

    Actions available:
    - Start/Stop task
    - Recover stuck task
    - Delete task
    - Merge/Discard changes (for completed tasks)
    """

    BINDINGS = [
        Binding("escape", "close", "Close"),
        Binding("tab", "next_tab", "Next Tab", show=False),
        Binding("shift+tab", "previous_tab", "Prev Tab", show=False),
        Binding("space", "toggle_action", "Start/Stop", show=True),
        Binding("d", "delete_task", "Delete", show=True),
        Binding("e", "edit_task", "Edit", show=True),
    ]

    DEFAULT_CSS = """
    TaskDetailModal {
        align: center middle;
        background: $background 60%;
    }

    TaskDetailModal #modal-container {
        width: 80;
        height: 80%;
        max-height: 40;
        background: $surface;
        border: solid $border;
    }

    TaskDetailModal #modal-header {
        height: auto;
        min-height: 5;
        padding: 1;
        border-bottom: solid $border;
    }

    TaskDetailModal #modal-header #header-top {
        layout: horizontal;
        height: 3;
    }

    TaskDetailModal #modal-header #task-title {
        width: 1fr;
        text-style: bold;
    }

    TaskDetailModal #modal-header #close-btn {
        width: 5;
        min-width: 5;
        height: 3;
    }

    TaskDetailModal #modal-header #header-badges {
        layout: horizontal;
        height: 2;
        margin-top: 1;
    }

    TaskDetailModal #modal-header #header-badges > * {
        margin-right: 1;
    }

    TaskDetailModal #modal-header #progress-row {
        layout: horizontal;
        height: 2;
        margin-top: 1;
    }

    TaskDetailModal #modal-header #progress-row ProgressBar {
        width: 1fr;
        height: 1;
    }

    TaskDetailModal #modal-header #progress-row #progress-label {
        width: 8;
        text-align: right;
        color: $text-muted;
    }

    TaskDetailModal #modal-body {
        height: 1fr;
    }

    TaskDetailModal #modal-footer {
        height: 5;
        padding: 1;
        border-top: solid $border;
        layout: horizontal;
        align: left middle;
    }

    TaskDetailModal #modal-footer #footer-left {
        width: 1fr;
        layout: horizontal;
    }

    TaskDetailModal #modal-footer #footer-right {
        width: auto;
        layout: horizontal;
    }

    TaskDetailModal #modal-footer Button {
        margin-left: 1;
    }

    TaskDetailModal #modal-footer #btn-delete {
        margin-left: 0;
    }

    /* Tab content styling */
    TaskDetailModal .tab-content {
        padding: 1;
    }

    TaskDetailModal .overview-section {
        margin-bottom: 2;
    }

    TaskDetailModal .section-title {
        text-style: bold;
        color: $foreground;
        margin-bottom: 1;
    }

    TaskDetailModal .review-section {
        background: $panel;
        border: solid $warning;
        padding: 1;
        margin-top: 1;
    }

    TaskDetailModal .review-section.-success {
        border: solid $success;
    }

    TaskDetailModal .review-section.-error {
        border: solid $error;
    }

    TaskDetailModal .warning-banner {
        background: $warning;
        color: $warning-foreground;
        padding: 1;
        margin-bottom: 1;
        text-align: center;
    }

    TaskDetailModal .stuck-banner {
        background: $error;
        color: $error-foreground;
        padding: 1;
        margin-bottom: 1;
    }

    TaskDetailModal .completion-state {
        color: $success;
        text-style: bold;
    }

    TaskDetailModal #feedback-area {
        height: 5;
        margin-top: 1;
    }

    TaskDetailModal .empty-state {
        color: $text-muted;
        text-align: center;
        padding: 2;
    }

    TaskDetailModal .log-entry {
        padding: 0 1;
        margin-bottom: 1;
        border-left: tall $border;
    }

    TaskDetailModal .log-timestamp {
        color: $text-muted;
    }
    """

    # Reactive state
    is_loading: bool = reactive(False)
    is_stuck: bool = reactive(False)
    is_running: bool = reactive(False)
    active_tab: str = reactive("overview")

    # Messages for parent communication
    class TaskStartRequested(Message):
        """Request to start the task."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    class TaskStopRequested(Message):
        """Request to stop the task."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    class TaskRecoverRequested(Message):
        """Request to recover stuck task."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    class TaskDeleteRequested(Message):
        """Request to delete the task."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    class TaskEditRequested(Message):
        """Request to edit the task."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    class TaskMergeRequested(Message):
        """Request to merge task changes."""

        def __init__(self, task_id: str, stage_only: bool = False) -> None:
            self.task_id = task_id
            self.stage_only = stage_only
            super().__init__()

    class TaskDiscardRequested(Message):
        """Request to discard task changes."""

        def __init__(self, task_id: str) -> None:
            self.task_id = task_id
            super().__init__()

    class ReviewSubmitted(Message):
        """Review feedback submitted."""

        def __init__(self, task_id: str, approved: bool, feedback: str) -> None:
            self.task_id = task_id
            self.approved = approved
            self.feedback = feedback
            super().__init__()

    def __init__(
        self,
        task: Task,
        is_stuck: bool = False,
        logs: Optional[List[str]] = None,
        **kwargs,
    ) -> None:
        """Initialize task detail modal.

        Args:
            task: The task to display.
            is_stuck: Whether the task is stuck.
            logs: Optional list of log entries.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.task = task
        self.is_stuck = is_stuck
        self._logs = logs or []

        # Determine running state
        self.is_running = (
            task.status == "in_progress"
            and not is_stuck
            and task.execution_progress is not None
            and task.execution_progress.phase not in ("idle", "complete", "failed")
        )

    def _get_status_label(self) -> str:
        """Get the display label for current status."""
        if self.is_stuck:
            return "Stuck"

        if (
            self.is_running
            and self.task.execution_progress
            and self.task.execution_progress.phase
        ):
            return EXECUTION_PHASE_LABELS.get(
                self.task.execution_progress.phase, "Running"
            )

        return TASK_STATUS_LABELS.get(self.task.status, "Unknown")

    def _get_status_variant(self) -> str:
        """Get status variant for styling."""
        if self.is_stuck:
            return "stuck"
        if self.is_running:
            return "phase"
        return self.task.status

    def _needs_review(self) -> bool:
        """Check if task needs human review."""
        return self.task.status == "human_review"

    def _is_completed(self) -> bool:
        """Check if task is completed."""
        return self.task.status == "done"

    def compose(self) -> ComposeResult:
        """Compose the modal content."""
        progress_percent = calculate_progress(self.task.subtasks)
        completed = sum(1 for s in self.task.subtasks if s.status == "completed")
        total = len(self.task.subtasks)

        with Vertical(id="modal-container"):
            # Header
            with Container(id="modal-header"):
                with Horizontal(id="header-top"):
                    yield Static(
                        truncate_text(self.task.title, 60), id="task-title"
                    )
                    yield Button("X", id="close-btn", variant="default")

                # Status badges
                with Horizontal(id="header-badges"):
                    yield Static(self.task.spec_id, classes="badge badge-outline")
                    yield StatusBadge(
                        self._get_status_variant(),
                        self._get_status_label(),
                    )

                    # Review reason badge
                    if self._needs_review() and self.task.review_reason:
                        reason_label = REVIEW_REASON_LABELS.get(
                            self.task.review_reason, ""
                        )
                        yield StatusBadge("review", reason_label)

                    # Subtask count
                    if total > 0:
                        yield Static(
                            f"{completed}/{total} subtasks",
                            classes="text-muted",
                        )

                # Progress bar (if running or has progress)
                if (self.is_running or completed > 0) and total > 0:
                    with Horizontal(id="progress-row"):
                        yield ProgressBar(total=100, show_eta=False)
                        yield Static(f"{progress_percent}%", id="progress-label")

                # Warning banners
                if self.is_stuck:
                    yield Static(
                        "Task appears stuck. Recovery may be needed.",
                        classes="stuck-banner",
                    )

            # Body with tabs
            with Container(id="modal-body"):
                with TabbedContent(id="task-tabs"):
                    # Overview tab
                    with TabPane("Overview", id="tab-overview"):
                        yield from self._compose_overview_tab()

                    # Subtasks tab
                    with TabPane(f"Subtasks ({total})", id="tab-subtasks"):
                        yield from self._compose_subtasks_tab()

                    # Logs tab
                    with TabPane("Logs", id="tab-logs"):
                        yield from self._compose_logs_tab()

            # Footer with actions
            with Container(id="modal-footer"):
                with Container(id="footer-left"):
                    yield Button(
                        "Delete",
                        id="btn-delete",
                        variant="error",
                        disabled=self.is_running,
                    )

                with Container(id="footer-right"):
                    yield from self._compose_action_buttons()
                    yield Button("Close", id="btn-close", variant="default")

    def _compose_overview_tab(self) -> ComposeResult:
        """Compose the overview tab content."""
        with VerticalScroll(classes="tab-content"):
            # Metadata section
            with Container(classes="overview-section"):
                yield Static("Task Details", classes="section-title")

                # Spec ID
                yield MetadataRow("Spec ID", self.task.spec_id)

                # Description
                if self.task.description:
                    yield MetadataRow(
                        "Description",
                        truncate_text(self.task.description, 50),
                    )

                # Category
                if self.task.metadata and self.task.metadata.category:
                    label = TASK_CATEGORY_LABELS.get(
                        self.task.metadata.category, ""
                    )
                    icon = TASK_CATEGORY_ICONS.get(
                        self.task.metadata.category, ""
                    )
                    yield MetadataRow("Category", f"{icon} {label}")

                # Complexity
                if self.task.metadata and self.task.metadata.complexity:
                    label = TASK_COMPLEXITY_LABELS.get(
                        self.task.metadata.complexity, ""
                    )
                    yield MetadataRow("Complexity", label)

                # Priority
                if self.task.metadata and self.task.metadata.priority:
                    label = TASK_PRIORITY_LABELS.get(
                        self.task.metadata.priority, ""
                    )
                    yield MetadataRow("Priority", label)

                # Impact
                if self.task.metadata and self.task.metadata.impact:
                    label = TASK_IMPACT_LABELS.get(
                        self.task.metadata.impact, ""
                    )
                    yield MetadataRow("Impact", label)

                # Timestamps
                yield MetadataRow(
                    "Created",
                    format_relative_time(self.task.created_at),
                )
                yield MetadataRow(
                    "Updated",
                    format_relative_time(self.task.updated_at),
                )

            # Execution progress
            if self.task.execution_progress:
                with Container(classes="overview-section"):
                    yield Static("Execution Progress", classes="section-title")
                    phase_label = EXECUTION_PHASE_LABELS.get(
                        self.task.execution_progress.phase, "Unknown"
                    )
                    yield MetadataRow("Phase", phase_label)
                    yield MetadataRow(
                        "Progress",
                        f"{self.task.execution_progress.overall_progress}%",
                    )
                    if self.task.execution_progress.current_subtask:
                        yield MetadataRow(
                            "Current",
                            self.task.execution_progress.current_subtask,
                        )
                    if self.task.execution_progress.message:
                        yield MetadataRow(
                            "Status",
                            truncate_text(
                                self.task.execution_progress.message, 40
                            ),
                        )

            # Human review section
            if self._needs_review():
                review_class = "review-section"
                if self.task.review_reason == "completed":
                    review_class += " -success"
                elif self.task.review_reason == "errors":
                    review_class += " -error"

                with Container(classes=review_class):
                    yield Static("Review Required", classes="section-title")

                    if self.task.review_reason:
                        reason_label = REVIEW_REASON_LABELS.get(
                            self.task.review_reason, "Review needed"
                        )
                        yield Static(f"Reason: {reason_label}")

                    yield Static(
                        "Provide feedback to reject:",
                        classes="text-muted mt-1",
                    )
                    yield TextArea(
                        placeholder="Enter feedback for rejection...",
                        id="feedback-area",
                    )

                    with Horizontal(classes="dialog-buttons"):
                        yield Button(
                            "Reject with Feedback",
                            id="btn-reject",
                            variant="error",
                        )
                        yield Button(
                            "Merge Changes",
                            id="btn-merge",
                            variant="success",
                        )

    def _compose_subtasks_tab(self) -> ComposeResult:
        """Compose the subtasks tab content."""
        with VerticalScroll(classes="tab-content"):
            if not self.task.subtasks:
                yield Static(
                    "No subtasks defined yet.",
                    classes="empty-state",
                )
            else:
                for i, subtask in enumerate(self.task.subtasks):
                    yield SubtaskItem(subtask, i)

    def _compose_logs_tab(self) -> ComposeResult:
        """Compose the logs tab content."""
        with VerticalScroll(classes="tab-content"):
            if not self._logs:
                yield Static(
                    "No logs available.",
                    classes="empty-state",
                )
            else:
                for log_entry in self._logs:
                    yield Static(log_entry, classes="log-entry")

    def _compose_action_buttons(self) -> ComposeResult:
        """Compose primary action buttons based on task state."""
        # Stuck task - show recover button
        if self.is_stuck:
            yield Button("Recover", id="btn-recover", variant="warning")
            return

        # Running task - show stop button
        if self.is_running:
            yield Button("Stop", id="btn-stop", variant="error")
            return

        # Completed task - show completion state
        if self._is_completed():
            yield Static("Task completed", classes="completion-state")
            return

        # Needs review - show merge/discard
        if self._needs_review():
            yield Button("Discard", id="btn-discard", variant="error")
            return

        # Backlog or stopped task - show start button
        if self.task.status in ("backlog", "in_progress"):
            button_label = "Resume" if self.task.status == "in_progress" else "Start"
            yield Button(button_label, id="btn-start", variant="primary")

    def on_mount(self) -> None:
        """Handle mount - initialize progress bar."""
        if (self.is_running or calculate_progress(self.task.subtasks) > 0) and self.task.subtasks:
            try:
                progress_bar = self.query_one(ProgressBar)
                progress_percent = calculate_progress(self.task.subtasks)
                progress_bar.advance(progress_percent)
            except Exception:
                pass

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        button_id = event.button.id

        if button_id == "close-btn" or button_id == "btn-close":
            self.dismiss(None)

        elif button_id == "btn-start":
            self.post_message(self.TaskStartRequested(self.task.id))

        elif button_id == "btn-stop":
            self.post_message(self.TaskStopRequested(self.task.id))

        elif button_id == "btn-recover":
            self.post_message(self.TaskRecoverRequested(self.task.id))

        elif button_id == "btn-delete":
            self._confirm_delete()

        elif button_id == "btn-merge":
            self.post_message(self.TaskMergeRequested(self.task.id))
            self.dismiss("merged")

        elif button_id == "btn-discard":
            self._confirm_discard()

        elif button_id == "btn-reject":
            self._submit_rejection()

    def _confirm_delete(self) -> None:
        """Show delete confirmation dialog."""

        def handle_confirm(result: bool) -> None:
            if result:
                self.post_message(self.TaskDeleteRequested(self.task.id))
                self.dismiss("deleted")

        self.app.push_screen(
            ConfirmDialog(
                title="Delete Task",
                message=f'Delete "{truncate_text(self.task.title, 30)}"?',
                warning="This action cannot be undone. All task files will be deleted.",
                confirm_label="Delete",
                destructive=True,
            ),
            handle_confirm,
        )

    def _confirm_discard(self) -> None:
        """Show discard confirmation dialog."""

        def handle_confirm(result: bool) -> None:
            if result:
                self.post_message(self.TaskDiscardRequested(self.task.id))
                self.dismiss("discarded")

        self.app.push_screen(
            ConfirmDialog(
                title="Discard Changes",
                message="Discard all changes from this task?",
                warning="This will remove the worktree and all uncommitted changes.",
                confirm_label="Discard",
                destructive=True,
            ),
            handle_confirm,
        )

    def _submit_rejection(self) -> None:
        """Submit rejection feedback."""
        try:
            feedback_area = self.query_one("#feedback-area", TextArea)
            feedback = feedback_area.text.strip()

            if not feedback:
                self.notify("Please provide feedback for rejection", severity="error")
                return

            self.post_message(
                self.ReviewSubmitted(self.task.id, approved=False, feedback=feedback)
            )
            self.dismiss("rejected")
        except Exception:
            self.notify("Failed to submit rejection", severity="error")

    # Actions
    def action_close(self) -> None:
        """Close the modal."""
        self.dismiss(None)

    def action_next_tab(self) -> None:
        """Switch to next tab."""
        try:
            tabs = self.query_one("#task-tabs", TabbedContent)
            # TabbedContent handles tab switching internally
            pass
        except Exception:
            pass

    def action_previous_tab(self) -> None:
        """Switch to previous tab."""
        try:
            tabs = self.query_one("#task-tabs", TabbedContent)
            # TabbedContent handles tab switching internally
            pass
        except Exception:
            pass

    def action_toggle_action(self) -> None:
        """Toggle start/stop based on current state."""
        if self.is_stuck:
            self.post_message(self.TaskRecoverRequested(self.task.id))
        elif self.is_running:
            self.post_message(self.TaskStopRequested(self.task.id))
        elif self.task.status in ("backlog", "in_progress"):
            self.post_message(self.TaskStartRequested(self.task.id))

    def action_delete_task(self) -> None:
        """Delete the task."""
        if not self.is_running:
            self._confirm_delete()

    def action_edit_task(self) -> None:
        """Edit the task."""
        if not self.is_running:
            self.post_message(self.TaskEditRequested(self.task.id))

    def update_task(self, task: Task, is_stuck: bool = False) -> None:
        """Update the displayed task.

        Args:
            task: Updated task data.
            is_stuck: Whether task is stuck.
        """
        self.task = task
        self.is_stuck = is_stuck
        self.is_running = (
            task.status == "in_progress"
            and not is_stuck
            and task.execution_progress is not None
            and task.execution_progress.phase not in ("idle", "complete", "failed")
        )
        self.refresh()

    def set_logs(self, logs: List[str]) -> None:
        """Set log entries.

        Args:
            logs: List of log entries.
        """
        self._logs = logs
        self.refresh()
