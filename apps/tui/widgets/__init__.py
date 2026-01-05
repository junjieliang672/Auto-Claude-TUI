"""
TUI Widgets - Reusable UI components.

This package contains custom widgets used across screens:
- Sidebar: Navigation sidebar with view items and actions
- TaskCard: Card component for displaying task information
- TaskDetailModal: Modal screen for viewing/editing task details
- ProjectTabs: Tab bar for managing open projects
- KanbanColumn: Column component for kanban board
- SpecCard: Card component for displaying spec information
- TaskList: List component for tasks and subtasks
- StatusIndicator: Visual status indicators
- AddProjectDialog: Modal for adding new projects
- OpenProjectDialog: Modal for opening existing projects
- FormInput, FormSelect, FormSwitch, FormCheckbox: Reusable form widgets
- ErrorDialog: Modal for displaying errors with recovery options
"""

from widgets.sidebar import Sidebar, NavButton, NavItem, SidebarView
from widgets.task_card import (
    TaskCard,
    Task,
    Subtask,
    TaskMetadata,
    ExecutionProgress,
    StatusBadge,
    MetadataBadge,
    SubtaskProgress,
)
from widgets.task_detail import (
    TaskDetailModal,
    ConfirmDialog,
    SubtaskItem,
    MetadataRow,
    calculate_progress,
)
from widgets.project_tabs import ProjectTabs, ProjectTab
from widgets.dialogs import AddProjectDialog, OpenProjectDialog, DirectoryInput
from widgets.forms import (
    FormGroup,
    FormInput,
    FormSelect,
    FormSwitch,
    FormCheckbox,
    FormTextArea,
    SelectOption,
)
from widgets.task_wizard import TaskCreationWizard, TaskCreationData
from widgets.error_dialog import (
    ErrorDialog,
    ErrorInfo,
    ErrorRecoveryOption,
    ErrorSeverity,
    SeverityBadge,
    create_network_error,
    create_file_error,
    create_backend_error,
    create_validation_error,
    create_critical_error,
)

__all__ = [
    # Sidebar components
    "Sidebar",
    "NavButton",
    "NavItem",
    "SidebarView",
    # Task card components
    "TaskCard",
    "Task",
    "Subtask",
    "TaskMetadata",
    "ExecutionProgress",
    "StatusBadge",
    "MetadataBadge",
    "SubtaskProgress",
    # Task detail components
    "TaskDetailModal",
    "ConfirmDialog",
    "SubtaskItem",
    "MetadataRow",
    "calculate_progress",
    # Project tabs components
    "ProjectTabs",
    "ProjectTab",
    # Dialog components
    "AddProjectDialog",
    "OpenProjectDialog",
    "DirectoryInput",
    # Form components
    "FormGroup",
    "FormInput",
    "FormSelect",
    "FormSwitch",
    "FormCheckbox",
    "FormTextArea",
    "SelectOption",
    # Task wizard components
    "TaskCreationWizard",
    "TaskCreationData",
    # Error dialog components
    "ErrorDialog",
    "ErrorInfo",
    "ErrorRecoveryOption",
    "ErrorSeverity",
    "SeverityBadge",
    "create_network_error",
    "create_file_error",
    "create_backend_error",
    "create_validation_error",
    "create_critical_error",
]
