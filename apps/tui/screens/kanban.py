"""
Kanban Screen - Kanban board view for task management.

This screen provides a 5-column Kanban board matching the React KanbanBoard.tsx:
- Backlog (Planning)
- In Progress
- AI Review
- Human Review
- Done

Features:
- Task cards grouped by status
- Keyboard navigation between columns (Left/Right) and tasks (Up/Down)
- Task status change via Enter key
- Task filtering by status or search
- Task selection and actions

Equivalent to: apps/frontend/src/renderer/components/KanbanBoard.tsx
"""

from __future__ import annotations

from typing import Callable, Dict, List, Literal, Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, VerticalScroll
from textual.message import Message
from textual.reactive import reactive
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import Button, Label, Static

from widgets.task_card import (
    Task,
    TaskCard,
    TaskStatus,
    TASK_STATUS_LABELS,
)


# Column status constants matching React frontend
TASK_STATUS_COLUMNS: List[TaskStatus] = [
    "backlog",
    "in_progress",
    "ai_review",
    "human_review",
    "done",
]


# Empty state messages for each column
EMPTY_STATE_MESSAGES = {
    "backlog": ("No tasks yet", "Create a new task to get started"),
    "in_progress": ("No active tasks", "Start a task from the backlog"),
    "ai_review": ("Nothing in review", "Tasks move here during QA"),
    "human_review": ("Nothing to review", "Completed tasks appear here"),
    "done": ("No completed tasks", "Finished tasks will show here"),
}


# Column icons for TUI
COLUMN_ICONS = {
    "backlog": "📋",
    "in_progress": "🔄",
    "ai_review": "🤖",
    "human_review": "👁",
    "done": "✅",
}


class EmptyColumnState(Static):
    """Empty state placeholder for columns with no tasks."""

    DEFAULT_CSS = """
    EmptyColumnState {
        width: 100%;
        height: auto;
        min-height: 5;
        content-align: center middle;
        padding: 2;
    }

    EmptyColumnState .empty-icon {
        text-align: center;
        color: $text-muted;
        margin-bottom: 1;
    }

    EmptyColumnState .empty-message {
        text-align: center;
        color: $text-muted;
    }

    EmptyColumnState .empty-hint {
        text-align: center;
        color: $text-muted;
        opacity: 0.7;
    }
    """

    def __init__(self, status: TaskStatus, **kwargs) -> None:
        """Initialize empty state.

        Args:
            status: The column status for appropriate message.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.status = status

    def compose(self) -> ComposeResult:
        """Compose the empty state content."""
        message, hint = EMPTY_STATE_MESSAGES.get(
            self.status, ("No items", "")
        )
        icon = COLUMN_ICONS.get(self.status, "📦")

        yield Static(icon, classes="empty-icon")
        yield Static(message, classes="empty-message")
        if hint:
            yield Static(hint, classes="empty-hint")


class KanbanColumn(Widget):
    """A single column in the Kanban board.

    Displays tasks of a specific status with header showing count.
    Supports keyboard navigation within the column.
    """

    DEFAULT_CSS = """
    KanbanColumn {
        width: 1fr;
        height: 100%;
        min-width: 24;
        background: $surface;
        border: solid $border;
        margin-right: 1;
    }

    KanbanColumn:last-of-type {
        margin-right: 0;
    }

    KanbanColumn:focus-within {
        border: solid $primary;
    }

    KanbanColumn.-selected {
        border: solid $primary;
    }

    KanbanColumn.-backlog .column-header {
        border-top: tall $text-muted;
    }

    KanbanColumn.-in-progress .column-header {
        border-top: tall $info;
    }

    KanbanColumn.-ai-review .column-header {
        border-top: tall $warning;
    }

    KanbanColumn.-human-review .column-header {
        border-top: tall $purple;
    }

    KanbanColumn.-done .column-header {
        border-top: tall $success;
    }

    KanbanColumn .column-header {
        height: 3;
        padding: 0 1;
        border-bottom: solid $border;
        layout: horizontal;
    }

    KanbanColumn .column-header .column-title {
        width: 1fr;
        content-align: left middle;
        text-style: bold;
    }

    KanbanColumn .column-header .column-count {
        width: auto;
        min-width: 3;
        height: 1;
        margin-top: 1;
        content-align: center middle;
        background: $muted;
        color: $text-muted;
        padding: 0 1;
    }

    KanbanColumn .column-content {
        height: 1fr;
        padding: 1;
    }

    KanbanColumn .column-actions {
        height: 3;
        padding: 0 1;
        border-top: solid $border;
        display: none;
    }

    KanbanColumn.-backlog .column-actions {
        display: block;
    }
    """

    # Reactive state
    is_selected: bool = reactive(False)
    selected_task_index: int = reactive(-1)

    class TaskSelected(Message):
        """Message sent when a task is selected in this column."""

        def __init__(self, task_id: str, status: TaskStatus) -> None:
            self.task_id = task_id
            self.status = status
            super().__init__()

    class TaskMoveRequested(Message):
        """Message sent when task status change is requested."""

        def __init__(self, task_id: str, new_status: TaskStatus) -> None:
            self.task_id = task_id
            self.new_status = new_status
            super().__init__()

    class AddTaskClicked(Message):
        """Message sent when add task button is clicked."""

        pass

    def __init__(
        self,
        status: TaskStatus,
        tasks: List[Task],
        is_selected: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the Kanban column.

        Args:
            status: The status this column represents.
            tasks: List of tasks to display.
            is_selected: Whether this column is currently selected.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.status = status
        self._tasks = tasks
        self.is_selected = is_selected
        self.can_focus = True

        # Add status class for styling
        css_status = status.replace("_", "-")
        self.add_class(f"-{css_status}")

    @property
    def tasks(self) -> List[Task]:
        """Get the tasks in this column."""
        return self._tasks

    @tasks.setter
    def tasks(self, value: List[Task]) -> None:
        """Set the tasks in this column."""
        self._tasks = value
        # Reset selection if out of bounds
        if self.selected_task_index >= len(value):
            self.selected_task_index = len(value) - 1 if value else -1

    def compose(self) -> ComposeResult:
        """Create the column content."""
        label = TASK_STATUS_LABELS.get(self.status, self.status.title())
        icon = COLUMN_ICONS.get(self.status, "")

        # Column header with title and count
        with Container(classes="column-header"):
            yield Static(f"{icon} {label}", classes="column-title")
            yield Static(str(len(self._tasks)), classes="column-count", id=f"count-{self.status}")

        # Column content with tasks or empty state
        with VerticalScroll(classes="column-content"):
            if self._tasks:
                for i, task in enumerate(self._tasks):
                    is_task_selected = (
                        self.is_selected and i == self.selected_task_index
                    )
                    yield TaskCard(
                        task,
                        is_selected=is_task_selected,
                        id=f"task-{task.id}",
                    )
            else:
                yield EmptyColumnState(self.status)

        # Add button for backlog column
        if self.status == "backlog":
            with Container(classes="column-actions"):
                yield Button("+ Add Task", id="btn-add-task", variant="primary")

    def on_mount(self) -> None:
        """Initialize on mount."""
        self._update_selection_classes()

    def _update_selection_classes(self) -> None:
        """Update CSS classes based on selection state."""
        self.set_class(self.is_selected, "-selected")

    def watch_is_selected(self, value: bool) -> None:
        """React to column selection changes."""
        self._update_selection_classes()
        if value and self._tasks and self.selected_task_index < 0:
            self.selected_task_index = 0

    def watch_selected_task_index(self, old_value: int, new_value: int) -> None:
        """React to task selection changes."""
        # Update task card selection states
        try:
            if old_value >= 0 and old_value < len(self._tasks):
                old_card = self.query_one(f"#task-{self._tasks[old_value].id}", TaskCard)
                old_card.is_selected = False

            if new_value >= 0 and new_value < len(self._tasks):
                new_card = self.query_one(f"#task-{self._tasks[new_value].id}", TaskCard)
                new_card.is_selected = True
                # Emit selection message
                self.post_message(self.TaskSelected(self._tasks[new_value].id, self.status))
        except Exception:
            # Cards may not exist yet
            pass

    def get_selected_task(self) -> Optional[Task]:
        """Get the currently selected task.

        Returns:
            Selected Task or None.
        """
        if 0 <= self.selected_task_index < len(self._tasks):
            return self._tasks[self.selected_task_index]
        return None

    def select_next_task(self) -> bool:
        """Select the next task in the column.

        Returns:
            True if selection changed.
        """
        if self.selected_task_index < len(self._tasks) - 1:
            self.selected_task_index += 1
            return True
        return False

    def select_previous_task(self) -> bool:
        """Select the previous task in the column.

        Returns:
            True if selection changed.
        """
        if self.selected_task_index > 0:
            self.selected_task_index -= 1
            return True
        return False

    def select_first_task(self) -> None:
        """Select the first task in the column."""
        if self._tasks:
            self.selected_task_index = 0

    def select_last_task(self) -> None:
        """Select the last task in the column."""
        if self._tasks:
            self.selected_task_index = len(self._tasks) - 1

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-add-task":
            self.post_message(self.AddTaskClicked())

    def on_task_card_selected(self, event: TaskCard.Selected) -> None:
        """Handle task card selection."""
        # Find task index
        for i, task in enumerate(self._tasks):
            if task.id == event.task_id:
                self.selected_task_index = i
                break

    def update_tasks(self, tasks: List[Task]) -> None:
        """Update the tasks displayed in this column.

        Args:
            tasks: New list of tasks.
        """
        self._tasks = tasks
        # Update count badge
        try:
            count_widget = self.query_one(f"#count-{self.status}", Static)
            count_widget.update(str(len(tasks)))
        except Exception:
            pass
        # Refresh to show new tasks
        self.refresh()


class KanbanScreen(Screen):
    """Kanban board screen for task management.

    Provides a 5-column view of tasks organized by status:
    - Backlog (Planning)
    - In Progress
    - AI Review
    - Human Review
    - Done

    Supports keyboard navigation:
    - Left/Right: Move between columns
    - Up/Down: Move between tasks in column
    - Enter: Change task status (move to next column)
    - Escape: Deselect
    - n: New task
    - r: Refresh tasks
    """

    BINDINGS = [
        Binding("left", "select_previous_column", "Previous Column", show=False),
        Binding("right", "select_next_column", "Next Column", show=False),
        Binding("up", "select_previous_task", "Previous Task", show=False),
        Binding("down", "select_next_task", "Next Task", show=False),
        Binding("home", "select_first_task", "First Task", show=False),
        Binding("end", "select_last_task", "Last Task", show=False),
        Binding("enter", "move_task_forward", "Move Forward", show=True),
        Binding("shift+enter", "move_task_backward", "Move Back", show=False),
        Binding("escape", "deselect", "Deselect", show=False),
        Binding("n", "new_task", "New Task", show=True),
        Binding("r", "refresh", "Refresh", show=True),
        Binding("f", "toggle_filter", "Filter", show=True),
    ]

    DEFAULT_CSS = """
    KanbanScreen {
        layout: vertical;
        background: $background;
    }

    KanbanScreen #kanban-header {
        height: 3;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    KanbanScreen #kanban-header #header-title {
        width: 1fr;
        content-align: left middle;
        text-style: bold;
    }

    KanbanScreen #kanban-header .header-actions {
        width: auto;
        layout: horizontal;
    }

    KanbanScreen #kanban-header Button {
        margin-left: 1;
        min-width: 10;
    }

    KanbanScreen #kanban-board {
        height: 1fr;
        padding: 1;
        layout: horizontal;
    }

    KanbanScreen #filter-bar {
        height: 3;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $border;
        display: none;
    }

    KanbanScreen #filter-bar.-visible {
        display: block;
    }

    KanbanScreen .status-hint {
        height: 1;
        padding: 0 1;
        background: $surface;
        color: $text-muted;
        text-align: center;
    }
    """

    # Reactive state
    selected_column_index: int = reactive(0)
    filter_text: str = reactive("")
    show_filter: bool = reactive(False)
    show_archived: bool = reactive(False)

    class TaskStatusChanged(Message):
        """Message sent when a task status is changed."""

        def __init__(self, task_id: str, old_status: TaskStatus, new_status: TaskStatus) -> None:
            self.task_id = task_id
            self.old_status = old_status
            self.new_status = new_status
            super().__init__()

    class NewTaskRequested(Message):
        """Message sent when new task is requested."""

        pass

    class RefreshRequested(Message):
        """Message sent when refresh is requested."""

        pass

    def __init__(
        self,
        tasks: Optional[List[Task]] = None,
        on_task_click: Optional[Callable[[Task], None]] = None,
        on_new_task: Optional[Callable[[], None]] = None,
        on_refresh: Optional[Callable[[], None]] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the Kanban screen.

        Args:
            tasks: Initial list of tasks to display.
            on_task_click: Callback when task is clicked.
            on_new_task: Callback when new task is requested.
            on_refresh: Callback when refresh is requested.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self._all_tasks = tasks or []
        self._on_task_click = on_task_click
        self._on_new_task = on_new_task
        self._on_refresh = on_refresh

    @property
    def tasks(self) -> List[Task]:
        """Get all tasks."""
        return self._all_tasks

    @tasks.setter
    def tasks(self, value: List[Task]) -> None:
        """Set all tasks and update columns."""
        self._all_tasks = value
        self._update_columns()

    def _get_filtered_tasks(self) -> List[Task]:
        """Get tasks filtered by current filter settings.

        Returns:
            Filtered list of tasks.
        """
        tasks = self._all_tasks

        # Filter archived tasks
        if not self.show_archived:
            tasks = [t for t in tasks if not (t.metadata and t.metadata.archived_at)]

        # Filter by text
        if self.filter_text:
            filter_lower = self.filter_text.lower()
            tasks = [
                t for t in tasks
                if filter_lower in t.title.lower() or filter_lower in t.description.lower()
            ]

        return tasks

    def _get_tasks_by_status(self) -> Dict[TaskStatus, List[Task]]:
        """Group tasks by status.

        Returns:
            Dictionary of status -> tasks list.
        """
        filtered = self._get_filtered_tasks()
        grouped: Dict[TaskStatus, List[Task]] = {
            status: [] for status in TASK_STATUS_COLUMNS
        }

        for task in filtered:
            if task.status in grouped:
                grouped[task.status].append(task)

        # Sort by created_at (newest first)
        for status in grouped:
            grouped[status].sort(
                key=lambda t: t.created_at if t.created_at else 0,
                reverse=True,
            )

        return grouped

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        # Header with title and actions
        with Container(id="kanban-header"):
            yield Static("Kanban Board", id="header-title")
            with Container(classes="header-actions"):
                yield Button("Refresh", id="btn-refresh", variant="default")
                yield Button("+ New Task", id="btn-new", variant="primary")

        # Filter bar (hidden by default)
        with Container(id="filter-bar"):
            yield Static("Filter: ", id="filter-label")

        # Kanban board with columns
        tasks_by_status = self._get_tasks_by_status()
        with Horizontal(id="kanban-board"):
            for i, status in enumerate(TASK_STATUS_COLUMNS):
                is_selected = i == self.selected_column_index
                yield KanbanColumn(
                    status=status,
                    tasks=tasks_by_status.get(status, []),
                    is_selected=is_selected,
                    id=f"column-{status}",
                )

        # Status hint
        yield Static(
            "← → Navigate columns | ↑ ↓ Navigate tasks | Enter Move task | n New task",
            classes="status-hint",
        )

    def on_mount(self) -> None:
        """Handle mount event."""
        # Select first column
        self._update_column_selection()

    def _update_columns(self) -> None:
        """Update all column contents with current tasks."""
        tasks_by_status = self._get_tasks_by_status()

        for status in TASK_STATUS_COLUMNS:
            try:
                column = self.query_one(f"#column-{status}", KanbanColumn)
                column.update_tasks(tasks_by_status.get(status, []))
            except Exception:
                pass

    def _update_column_selection(self) -> None:
        """Update column selection states."""
        for i, status in enumerate(TASK_STATUS_COLUMNS):
            try:
                column = self.query_one(f"#column-{status}", KanbanColumn)
                column.is_selected = i == self.selected_column_index
            except Exception:
                pass

    def _get_selected_column(self) -> Optional[KanbanColumn]:
        """Get the currently selected column.

        Returns:
            Selected KanbanColumn or None.
        """
        if 0 <= self.selected_column_index < len(TASK_STATUS_COLUMNS):
            status = TASK_STATUS_COLUMNS[self.selected_column_index]
            try:
                return self.query_one(f"#column-{status}", KanbanColumn)
            except Exception:
                pass
        return None

    def _get_selected_task(self) -> Optional[Task]:
        """Get the currently selected task.

        Returns:
            Selected Task or None.
        """
        column = self._get_selected_column()
        if column:
            return column.get_selected_task()
        return None

    # ========================================
    # Actions
    # ========================================

    def action_select_next_column(self) -> None:
        """Move selection to next column."""
        if self.selected_column_index < len(TASK_STATUS_COLUMNS) - 1:
            self.selected_column_index += 1
            self._update_column_selection()

    def action_select_previous_column(self) -> None:
        """Move selection to previous column."""
        if self.selected_column_index > 0:
            self.selected_column_index -= 1
            self._update_column_selection()

    def action_select_next_task(self) -> None:
        """Move selection to next task in column."""
        column = self._get_selected_column()
        if column:
            column.select_next_task()

    def action_select_previous_task(self) -> None:
        """Move selection to previous task in column."""
        column = self._get_selected_column()
        if column:
            column.select_previous_task()

    def action_select_first_task(self) -> None:
        """Select first task in column."""
        column = self._get_selected_column()
        if column:
            column.select_first_task()

    def action_select_last_task(self) -> None:
        """Select last task in column."""
        column = self._get_selected_column()
        if column:
            column.select_last_task()

    def action_move_task_forward(self) -> None:
        """Move selected task to next status column."""
        task = self._get_selected_task()
        if not task:
            return

        current_index = TASK_STATUS_COLUMNS.index(task.status)
        if current_index < len(TASK_STATUS_COLUMNS) - 1:
            new_status = TASK_STATUS_COLUMNS[current_index + 1]
            self._change_task_status(task, new_status)

    def action_move_task_backward(self) -> None:
        """Move selected task to previous status column."""
        task = self._get_selected_task()
        if not task:
            return

        current_index = TASK_STATUS_COLUMNS.index(task.status)
        if current_index > 0:
            new_status = TASK_STATUS_COLUMNS[current_index - 1]
            self._change_task_status(task, new_status)

    def action_deselect(self) -> None:
        """Clear task selection."""
        column = self._get_selected_column()
        if column:
            column.selected_task_index = -1

    def action_new_task(self) -> None:
        """Request new task creation."""
        if self._on_new_task:
            self._on_new_task()
        self.post_message(self.NewTaskRequested())

    def action_refresh(self) -> None:
        """Request task refresh."""
        if self._on_refresh:
            self._on_refresh()
        self.post_message(self.RefreshRequested())

    def action_toggle_filter(self) -> None:
        """Toggle filter bar visibility."""
        self.show_filter = not self.show_filter
        try:
            filter_bar = self.query_one("#filter-bar", Container)
            filter_bar.set_class(self.show_filter, "-visible")
        except Exception:
            pass

    # ========================================
    # Task Status Management
    # ========================================

    def _change_task_status(self, task: Task, new_status: TaskStatus) -> None:
        """Change a task's status.

        Args:
            task: The task to update.
            new_status: The new status.
        """
        old_status = task.status

        # Update task in our list
        for t in self._all_tasks:
            if t.id == task.id:
                t.status = new_status
                break

        # Update columns
        self._update_columns()

        # Move selection to new column
        new_column_index = TASK_STATUS_COLUMNS.index(new_status)
        self.selected_column_index = new_column_index
        self._update_column_selection()

        # Notify
        self.post_message(self.TaskStatusChanged(task.id, old_status, new_status))
        self.notify(f"Moved '{task.title[:20]}...' to {TASK_STATUS_LABELS.get(new_status, new_status)}")

    def move_task(self, task_id: str, new_status: TaskStatus) -> bool:
        """Move a task to a new status.

        Args:
            task_id: ID of the task to move.
            new_status: Target status.

        Returns:
            True if successful.
        """
        for task in self._all_tasks:
            if task.id == task_id:
                self._change_task_status(task, new_status)
                return True
        return False

    # ========================================
    # Event Handlers
    # ========================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-refresh":
            self.action_refresh()
        elif event.button.id == "btn-new":
            self.action_new_task()

    def on_kanban_column_task_selected(self, event: KanbanColumn.TaskSelected) -> None:
        """Handle task selection from column."""
        # Find the task and call callback
        for task in self._all_tasks:
            if task.id == event.task_id:
                if self._on_task_click:
                    self._on_task_click(task)
                break

    def on_kanban_column_task_move_requested(
        self, event: KanbanColumn.TaskMoveRequested
    ) -> None:
        """Handle task move request from column."""
        self.move_task(event.task_id, event.new_status)

    def on_kanban_column_add_task_clicked(
        self, event: KanbanColumn.AddTaskClicked
    ) -> None:
        """Handle add task button click."""
        self.action_new_task()

    def on_task_card_selected(self, event: TaskCard.Selected) -> None:
        """Handle task card selection."""
        for task in self._all_tasks:
            if task.id == event.task_id:
                if self._on_task_click:
                    self._on_task_click(task)
                break

    def on_task_card_start_requested(self, event: TaskCard.StartRequested) -> None:
        """Handle task start request."""
        self.move_task(event.task_id, "in_progress")

    def on_task_card_stop_requested(self, event: TaskCard.StopRequested) -> None:
        """Handle task stop request."""
        self.move_task(event.task_id, "backlog")

    # ========================================
    # Public API
    # ========================================

    def set_tasks(self, tasks: List[Task]) -> None:
        """Set the tasks to display.

        Args:
            tasks: List of tasks.
        """
        self._all_tasks = tasks
        self._update_columns()

    def add_task(self, task: Task) -> None:
        """Add a new task.

        Args:
            task: Task to add.
        """
        self._all_tasks.append(task)
        self._update_columns()

    def remove_task(self, task_id: str) -> bool:
        """Remove a task.

        Args:
            task_id: ID of task to remove.

        Returns:
            True if task was removed.
        """
        for i, task in enumerate(self._all_tasks):
            if task.id == task_id:
                self._all_tasks.pop(i)
                self._update_columns()
                return True
        return False

    def set_filter(self, filter_text: str) -> None:
        """Set filter text.

        Args:
            filter_text: Text to filter tasks by.
        """
        self.filter_text = filter_text
        self._update_columns()

    def toggle_archived(self) -> None:
        """Toggle showing archived tasks."""
        self.show_archived = not self.show_archived
        self._update_columns()

    def get_task_count_by_status(self) -> Dict[TaskStatus, int]:
        """Get task counts by status.

        Returns:
            Dictionary of status -> count.
        """
        tasks_by_status = self._get_tasks_by_status()
        return {status: len(tasks) for status, tasks in tasks_by_status.items()}
