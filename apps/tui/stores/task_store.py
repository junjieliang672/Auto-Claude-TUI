"""
Task Store - State management for tasks.

This module provides the TaskStore class which manages:
- Task list and selection state
- Task status updates
- Subtask tracking
- Execution progress
- Loading/updating tasks by project

Equivalent to: apps/frontend/src/renderer/stores/task-store.ts
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from textual.reactive import reactive
from textual.widget import Widget

from utils.backend import Task, Subtask, TaskStatus, get_backend_client


# Execution phases matching TypeScript definitions
ExecutionPhase = str  # 'idle' | 'planning' | 'coding' | 'qa_review' | 'qa_fixing' | 'completed'

# Review reasons matching TypeScript definitions
ReviewReason = str  # 'completed' | 'errors' | 'qa_rejected' | 'plan_review'


class ExecutionProgress:
    """Represents the execution progress of a task."""

    def __init__(
        self,
        phase: ExecutionPhase = "idle",
        phase_progress: int = 0,
        overall_progress: int = 0,
        current_subtask: Optional[str] = None,
        message: Optional[str] = None,
        started_at: Optional[datetime] = None,
        sequence_number: int = 0,
    ) -> None:
        """Initialize execution progress.

        Args:
            phase: Current execution phase
            phase_progress: Progress within current phase (0-100)
            overall_progress: Overall progress (0-100)
            current_subtask: ID of current subtask being processed
            message: Current status message
            started_at: When execution started
            sequence_number: Monotonically increasing counter for ordering
        """
        self.phase = phase
        self.phase_progress = phase_progress
        self.overall_progress = overall_progress
        self.current_subtask = current_subtask
        self.message = message
        self.started_at = started_at
        self.sequence_number = sequence_number

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "phase": self.phase,
            "phase_progress": self.phase_progress,
            "overall_progress": self.overall_progress,
            "current_subtask": self.current_subtask,
            "message": self.message,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "sequence_number": self.sequence_number,
        }


class TaskWithProgress:
    """Task with additional execution progress tracking."""

    def __init__(
        self,
        task: Task,
        execution_progress: Optional[ExecutionProgress] = None,
        review_reason: Optional[ReviewReason] = None,
    ) -> None:
        """Initialize task with progress.

        Args:
            task: The base Task object
            execution_progress: Current execution progress
            review_reason: Reason for human review if applicable
        """
        self.task = task
        self.execution_progress = execution_progress
        self.review_reason = review_reason
        self.logs: List[str] = list(task.logs) if task.logs else []

    @property
    def id(self) -> str:
        """Get task ID."""
        return self.task.id

    @property
    def spec_id(self) -> str:
        """Get spec ID."""
        return self.task.spec_id

    @property
    def project_id(self) -> str:
        """Get project ID."""
        return self.task.project_id

    @property
    def title(self) -> str:
        """Get task title."""
        return self.task.title

    @property
    def description(self) -> str:
        """Get task description."""
        return self.task.description

    @property
    def status(self) -> TaskStatus:
        """Get task status."""
        return self.task.status

    @property
    def subtasks(self) -> List[Subtask]:
        """Get subtasks."""
        return self.task.subtasks

    @property
    def metadata(self) -> Optional[Dict[str, Any]]:
        """Get task metadata."""
        return self.task.metadata


def _find_task_index(tasks: List[TaskWithProgress], task_id: str) -> int:
    """Find task index by id or spec_id.

    Args:
        tasks: List of tasks
        task_id: Task ID or spec ID to find

    Returns:
        Index of task, or -1 if not found
    """
    for i, t in enumerate(tasks):
        if t.id == task_id or t.spec_id == task_id:
            return i
    return -1


class TaskStore(Widget):
    """
    Manages task state - equivalent to task-store.ts.

    This store handles:
    - List of tasks for the active project
    - Currently selected task
    - Task status and progress updates
    - Log management

    Uses Textual's reactive attributes for automatic UI updates.

    Example:
        store = TaskStore()
        store.load_tasks("project-123")
        store.select_task("task-001")
        store.update_task_status("task-001", "in_progress")
    """

    # Reactive attributes for state that should trigger UI updates
    tasks: List[TaskWithProgress] = reactive(list, init=False)
    selected_task_id: Optional[str] = reactive(None, init=False)
    is_loading: bool = reactive(False, init=False)
    error: Optional[str] = reactive(None, init=False)
    current_project_id: Optional[str] = reactive(None, init=False)

    def __init__(
        self,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the task store.

        Args:
            name: Widget name
            id: Widget ID
            classes: CSS classes
        """
        super().__init__(name=name, id=id, classes=classes)
        # Initialize reactive lists properly
        self.tasks = []

    # ========================================
    # Core State Setters
    # ========================================

    def set_tasks(self, tasks: List[TaskWithProgress]) -> None:
        """Set the tasks list.

        Args:
            tasks: List of TaskWithProgress instances
        """
        self.tasks = list(tasks)

    def set_loading(self, loading: bool) -> None:
        """Set the loading state.

        Args:
            loading: Whether loading is in progress
        """
        self.is_loading = loading

    def set_error(self, error: Optional[str]) -> None:
        """Set the error message.

        Args:
            error: Error message or None to clear
        """
        self.error = error

    def clear_tasks(self) -> None:
        """Clear all tasks and selection."""
        self.tasks = []
        self.selected_task_id = None

    # ========================================
    # Task Management
    # ========================================

    def add_task(self, task: Task) -> None:
        """Add a task to the list.

        Args:
            task: Task instance to add
        """
        task_with_progress = TaskWithProgress(task)
        self.tasks = [*self.tasks, task_with_progress]

    def update_task(self, task_id: str, **updates) -> None:
        """Update a task's attributes.

        Args:
            task_id: ID of task to update
            **updates: Attributes to update on the underlying task
        """
        index = _find_task_index(self.tasks, task_id)
        if index == -1:
            return

        # Create new list with updated task
        new_tasks = list(self.tasks)
        task_with_progress = new_tasks[index]

        # Update the underlying task attributes
        task = task_with_progress.task
        for key, value in updates.items():
            if hasattr(task, key):
                setattr(task, key, value)

        # Update timestamp
        task.updated_at = datetime.now()

        self.tasks = new_tasks

    def update_task_status(self, task_id: str, status: TaskStatus) -> None:
        """Update a task's status.

        Handles special status transitions:
        - backlog: Resets execution progress to idle
        - in_progress: Sets default planning phase if not set

        Args:
            task_id: ID of task to update
            status: New status value
        """
        index = _find_task_index(self.tasks, task_id)
        if index == -1:
            return

        new_tasks = list(self.tasks)
        task_with_progress = new_tasks[index]

        # Update status on underlying task
        task_with_progress.task.status = status
        task_with_progress.task.updated_at = datetime.now()

        # Handle execution progress based on status
        if status == "backlog":
            # Reset execution progress when task is stopped
            task_with_progress.execution_progress = ExecutionProgress(
                phase="idle",
                phase_progress=0,
                overall_progress=0,
            )
        elif status == "in_progress":
            # Set default planning phase if not already set
            if not task_with_progress.execution_progress or not task_with_progress.execution_progress.phase:
                task_with_progress.execution_progress = ExecutionProgress(
                    phase="planning",
                    phase_progress=0,
                    overall_progress=0,
                )

        self.tasks = new_tasks

    def update_execution_progress(
        self,
        task_id: str,
        phase: Optional[ExecutionPhase] = None,
        phase_progress: Optional[int] = None,
        overall_progress: Optional[int] = None,
        current_subtask: Optional[str] = None,
        message: Optional[str] = None,
        sequence_number: Optional[int] = None,
    ) -> None:
        """Update a task's execution progress.

        Handles out-of-order updates using sequence numbers.

        Args:
            task_id: ID of task to update
            phase: New execution phase
            phase_progress: Progress within current phase (0-100)
            overall_progress: Overall progress (0-100)
            current_subtask: Current subtask being processed
            message: Status message
            sequence_number: Sequence number for ordering
        """
        index = _find_task_index(self.tasks, task_id)
        if index == -1:
            return

        new_tasks = list(self.tasks)
        task_with_progress = new_tasks[index]

        # Get or create execution progress
        existing = task_with_progress.execution_progress or ExecutionProgress()

        # Check for out-of-order updates
        incoming_seq = sequence_number or 0
        current_seq = existing.sequence_number or 0
        if incoming_seq > 0 and current_seq > 0 and incoming_seq < current_seq:
            # Skip out-of-order update
            return

        # Track if phase changed for timestamp update
        phase_changed = phase is not None and phase != existing.phase

        # Apply updates
        if phase is not None:
            existing.phase = phase
        if phase_progress is not None:
            existing.phase_progress = phase_progress
        if overall_progress is not None:
            existing.overall_progress = overall_progress
        if current_subtask is not None:
            existing.current_subtask = current_subtask
        if message is not None:
            existing.message = message
        if sequence_number is not None:
            existing.sequence_number = sequence_number

        task_with_progress.execution_progress = existing

        # Only update timestamp on phase changes
        if phase_changed:
            task_with_progress.task.updated_at = datetime.now()

        self.tasks = new_tasks

    def append_log(self, task_id: str, log: str) -> None:
        """Append a log entry to a task.

        Args:
            task_id: ID of task to update
            log: Log entry to append
        """
        index = _find_task_index(self.tasks, task_id)
        if index == -1:
            return

        new_tasks = list(self.tasks)
        new_tasks[index].logs.append(log)
        self.tasks = new_tasks

    def batch_append_logs(self, task_id: str, logs: List[str]) -> None:
        """Append multiple log entries to a task at once.

        More efficient than calling append_log multiple times.

        Args:
            task_id: ID of task to update
            logs: Log entries to append
        """
        if not logs:
            return

        index = _find_task_index(self.tasks, task_id)
        if index == -1:
            return

        new_tasks = list(self.tasks)
        new_tasks[index].logs.extend(logs)
        self.tasks = new_tasks

    def select_task(self, task_id: Optional[str]) -> None:
        """Select a task.

        Args:
            task_id: ID of task to select, or None to deselect
        """
        self.selected_task_id = task_id

    # ========================================
    # Selectors (Computed Properties)
    # ========================================

    def get_selected_task(self) -> Optional[TaskWithProgress]:
        """Get the currently selected task.

        Returns:
            Selected TaskWithProgress instance or None
        """
        if not self.selected_task_id:
            return None
        index = _find_task_index(self.tasks, self.selected_task_id)
        if index == -1:
            return None
        return self.tasks[index]

    def get_tasks_by_status(self, status: TaskStatus) -> List[TaskWithProgress]:
        """Get all tasks with a specific status.

        Args:
            status: Status to filter by

        Returns:
            List of matching tasks
        """
        return [t for t in self.tasks if t.status == status]

    def get_task_by_id(self, task_id: str) -> Optional[TaskWithProgress]:
        """Get a task by ID.

        Args:
            task_id: Task ID or spec ID to find

        Returns:
            TaskWithProgress instance or None
        """
        index = _find_task_index(self.tasks, task_id)
        if index == -1:
            return None
        return self.tasks[index]

    def get_task_progress(self, task_id: str) -> Dict[str, int]:
        """Get progress information for a task.

        Args:
            task_id: Task ID to get progress for

        Returns:
            Dictionary with completed, total, and percentage keys
        """
        task = self.get_task_by_id(task_id)
        if not task:
            return {"completed": 0, "total": 0, "percentage": 0}

        total = len(task.subtasks)
        completed = len([s for s in task.subtasks if s.status == "completed"])
        percentage = round((completed / total) * 100) if total > 0 else 0

        return {"completed": completed, "total": total, "percentage": percentage}

    # ========================================
    # Watchers (Side Effects)
    # ========================================

    def watch_selected_task_id(
        self, old_value: Optional[str], new_value: Optional[str]
    ) -> None:
        """React to task selection changes.

        Args:
            old_value: Previous task ID
            new_value: New task ID
        """
        self.log.info(f"Task selection changed: {old_value} -> {new_value}")

    def watch_tasks(
        self, old_value: List[TaskWithProgress], new_value: List[TaskWithProgress]
    ) -> None:
        """React to tasks list changes.

        Args:
            old_value: Previous tasks list
            new_value: New tasks list
        """
        self.log.info(f"Tasks updated: {len(old_value)} -> {len(new_value)}")

    # ========================================
    # Backend Integration
    # ========================================

    def load_tasks(self, project_id: str) -> None:
        """Load tasks for a project from backend.

        This is a synchronous method that should be called from
        an async context using run_worker or similar.

        Args:
            project_id: ID of project to load tasks for
        """
        self.set_loading(True)
        self.set_error(None)
        self.current_project_id = project_id

        try:
            client = get_backend_client()
            tasks = client.get_tasks(project_id)

            # Convert to TaskWithProgress
            tasks_with_progress = [TaskWithProgress(task) for task in tasks]
            self.set_tasks(tasks_with_progress)

            # Clear selection if it no longer exists
            if self.selected_task_id:
                if _find_task_index(tasks_with_progress, self.selected_task_id) == -1:
                    self.selected_task_id = None

        except Exception as e:
            self.set_error(str(e))
        finally:
            self.set_loading(False)

    def reload_tasks(self) -> None:
        """Reload tasks for the current project."""
        if self.current_project_id:
            self.load_tasks(self.current_project_id)

    def persist_task_status(self, task_id: str, status: TaskStatus) -> bool:
        """Update task status and persist to file.

        Args:
            task_id: ID of task to update
            status: New status value

        Returns:
            True if successful
        """
        if not self.current_project_id:
            return False

        # Update local state first
        self.update_task_status(task_id, status)

        # Persist to backend
        try:
            client = get_backend_client()
            return client.update_task_status(task_id, self.current_project_id, status)
        except Exception as e:
            self.set_error(str(e))
            return False

    def start_task(
        self,
        task_id: str,
        options: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Start task execution.

        Args:
            task_id: ID of task to start
            options: Task options (parallel, workers, model, etc.)

        Returns:
            True if started successfully
        """
        if not self.current_project_id:
            return False

        try:
            client = get_backend_client()
            success = client.start_task(task_id, self.current_project_id, options)

            if success:
                self.update_task_status(task_id, "in_progress")

            return success
        except Exception as e:
            self.set_error(str(e))
            return False

    def stop_task(self, task_id: str) -> bool:
        """Stop a running task.

        Args:
            task_id: ID of task to stop

        Returns:
            True if stopped successfully
        """
        try:
            client = get_backend_client()
            success = client.stop_task(task_id)

            if success:
                self.update_task_status(task_id, "backlog")

            return success
        except Exception as e:
            self.set_error(str(e))
            return False

    def is_task_running(self, task_id: str) -> bool:
        """Check if a task is currently running.

        Args:
            task_id: ID of task to check

        Returns:
            True if task is running
        """
        try:
            client = get_backend_client()
            return client.is_task_running(task_id)
        except Exception:
            return False
