"""
Task Creation Wizard - Modal dialog for creating new tasks.

This widget provides a task creation wizard matching the React
TaskCreationWizard.tsx component, including:
- Task title (optional - auto-generated if empty)
- Task description (required)
- Classification options (category, priority, complexity, impact)
- Review requirement toggle

Equivalent to: apps/frontend/src/renderer/components/TaskCreationWizard.tsx
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Dict, List, Optional, Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.message import Message
from textual.reactive import reactive
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Static, Switch, TextArea

from widgets.forms import FormInput, FormSelect, FormSwitch, FormTextArea, SelectOption
from widgets.task_card import (
    TaskCategory,
    TaskComplexity,
    TaskImpact,
    TaskPriority,
    TASK_CATEGORY_LABELS,
    TASK_COMPLEXITY_LABELS,
    TASK_IMPACT_LABELS,
    TASK_PRIORITY_LABELS,
)


@dataclass
class TaskCreationData:
    """Data collected from the task creation wizard.

    Attributes:
        title: Task title (optional - can be auto-generated).
        description: Task description (required).
        category: Optional task category.
        priority: Optional task priority.
        complexity: Optional task complexity.
        impact: Optional task impact.
        require_review: Whether to require human review before coding.
    """

    title: str = ""
    description: str = ""
    category: Optional[TaskCategory] = None
    priority: Optional[TaskPriority] = None
    complexity: Optional[TaskComplexity] = None
    impact: Optional[TaskImpact] = None
    require_review: bool = False


class TaskCreationWizard(ModalScreen[Optional[TaskCreationData]]):
    """Modal dialog for creating new tasks.

    Provides a form for entering task details including:
    - Description (required) - What to build
    - Title (optional) - Auto-generated if empty
    - Classification options (collapsible)
    - Review requirement toggle

    Returns TaskCreationData on success, None if cancelled.

    Messages:
        TaskCreated: Emitted when a task is successfully created.
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel"),
        Binding("ctrl+enter", "submit", "Create", show=True),
    ]

    DEFAULT_CSS = """
    TaskCreationWizard {
        align: center middle;
        background: $background 60%;
    }

    TaskCreationWizard #wizard-container {
        width: 70;
        height: auto;
        max-height: 85%;
        background: $surface;
        border: solid $border;
        padding: 0;
    }

    TaskCreationWizard #wizard-header {
        height: auto;
        padding: 1;
        background: $surface;
        border-bottom: solid $border;
    }

    TaskCreationWizard #wizard-title {
        text-style: bold;
        color: $foreground;
    }

    TaskCreationWizard #wizard-description {
        color: $text-muted;
        margin-top: 1;
    }

    TaskCreationWizard #wizard-body {
        padding: 1;
        height: auto;
        max-height: 50;
    }

    TaskCreationWizard .form-section {
        height: auto;
        margin-bottom: 1;
    }

    TaskCreationWizard .form-section .section-label {
        color: $foreground;
        height: 1;
        margin-bottom: 1;
    }

    TaskCreationWizard .form-section .section-label.-required::after {
        content: " *";
        color: $error;
    }

    TaskCreationWizard .form-section .section-hint {
        color: $text-muted;
        height: 2;
        margin-top: 0;
    }

    TaskCreationWizard .description-input {
        height: 8;
        margin-bottom: 0;
    }

    TaskCreationWizard .title-input {
        height: 3;
    }

    TaskCreationWizard .optional-label {
        color: $text-muted;
    }

    TaskCreationWizard .toggle-button {
        width: 100%;
        height: 3;
        background: $surface;
        border: none;
        text-align: left;
        padding: 0 1;
        color: $text-muted;
    }

    TaskCreationWizard .toggle-button:hover {
        background: $surface-lighten-1;
        color: $foreground;
    }

    TaskCreationWizard .toggle-button:focus {
        background: $surface-lighten-1;
    }

    TaskCreationWizard #classification-section {
        background: $panel;
        border: solid $border;
        padding: 1;
        margin-top: 1;
        height: auto;
    }

    TaskCreationWizard #classification-section.-hidden {
        display: none;
    }

    TaskCreationWizard .classification-grid {
        layout: grid;
        grid-size: 2;
        grid-gutter: 1;
        height: auto;
    }

    TaskCreationWizard .classification-hint {
        color: $text-muted;
        margin-top: 1;
    }

    TaskCreationWizard #review-section {
        background: $panel;
        border: solid $border;
        padding: 1;
        margin-top: 1;
        height: auto;
    }

    TaskCreationWizard .review-content {
        width: 1fr;
        margin-left: 1;
    }

    TaskCreationWizard .review-label {
        color: $foreground;
    }

    TaskCreationWizard .review-description {
        color: $text-muted;
        margin-top: 0;
    }

    TaskCreationWizard .error-message {
        color: $error;
        background: $error 10%;
        padding: 1;
        margin-top: 1;
        border: solid $error;
    }

    TaskCreationWizard #wizard-footer {
        height: auto;
        padding: 1;
        border-top: solid $border;
        layout: horizontal;
        align: right middle;
    }

    TaskCreationWizard #wizard-footer Button {
        margin-left: 1;
    }
    """

    # Reactive state
    title: str = reactive("")
    description: str = reactive("")
    category: Optional[str] = reactive(None)
    priority: Optional[str] = reactive(None)
    complexity: Optional[str] = reactive(None)
    impact: Optional[str] = reactive(None)
    require_review: bool = reactive(False)
    show_classification: bool = reactive(False)
    error: Optional[str] = reactive(None)
    is_creating: bool = reactive(False)

    # Messages for parent communication
    class TaskCreated(Message):
        """Emitted when a task is successfully created."""

        def __init__(self, data: TaskCreationData) -> None:
            self.data = data
            super().__init__()

    def __init__(
        self,
        project_id: str,
        on_create: Optional[Callable[[TaskCreationData], None]] = None,
        **kwargs,
    ) -> None:
        """Initialize the task creation wizard.

        Args:
            project_id: The project ID to create the task in.
            on_create: Optional callback when task is created.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._project_id = project_id
        self._on_create = on_create

    def compose(self) -> ComposeResult:
        """Compose wizard content."""
        with Vertical(id="wizard-container"):
            yield from self._compose_header()
            yield from self._compose_body()
            yield from self._compose_footer()

    def _compose_header(self) -> ComposeResult:
        """Compose wizard header."""
        with Container(id="wizard-header"):
            yield Static("Create New Task", id="wizard-title")
            yield Static(
                "Describe what you want to build. The AI will analyze your "
                "request and create a detailed specification.",
                id="wizard-description",
            )

    def _compose_body(self) -> ComposeResult:
        """Compose wizard body with form fields."""
        with VerticalScroll(id="wizard-body"):
            # Description (Required - Primary)
            with Container(classes="form-section"):
                yield Static("Description", classes="section-label -required")
                yield TextArea(
                    text=self.description,
                    id="description-input",
                    classes="description-input",
                )
                yield Static(
                    "Describe the feature, bug fix, or improvement you want "
                    "to implement. Be specific about requirements.",
                    classes="section-hint",
                )

            # Title (Optional)
            with Container(classes="form-section"):
                with Horizontal():
                    yield Static("Task Title ", classes="section-label")
                    yield Static("(optional)", classes="optional-label")
                yield Input(
                    value=self.title,
                    placeholder="Leave empty to auto-generate from description",
                    id="title-input",
                    classes="title-input",
                )
                yield Static(
                    "A short title will be generated automatically if left empty.",
                    classes="section-hint",
                )

            # Classification Toggle
            toggle_text = "▼ Classification (optional)" if self.show_classification else "▶ Classification (optional)"
            yield Button(
                toggle_text,
                id="toggle-classification",
                classes="toggle-button",
            )

            # Classification Section (collapsible)
            classification_classes = "classification-section"
            if not self.show_classification:
                classification_classes += " -hidden"
            with Container(id="classification-section", classes=classification_classes):
                yield from self._compose_classification()

            # Review Section
            with Horizontal(id="review-section"):
                yield Switch(value=self.require_review, id="review-switch")
                with Vertical(classes="review-content"):
                    yield Static(
                        "Require human review before coding",
                        classes="review-label",
                    )
                    yield Static(
                        "When enabled, you'll review the spec and plan "
                        "before the coding phase begins.",
                        classes="review-description",
                    )

            # Error display
            if self.error:
                yield Static(self.error, classes="error-message")

    def _compose_classification(self) -> ComposeResult:
        """Compose classification options grid."""
        with Container(classes="classification-grid"):
            # Category select
            yield FormSelect(
                label="Category",
                options=self._get_category_options(),
                value=self.category or "",
                prompt="Select category",
                id="category-select",
            )

            # Priority select
            yield FormSelect(
                label="Priority",
                options=self._get_priority_options(),
                value=self.priority or "",
                prompt="Select priority",
                id="priority-select",
            )

            # Complexity select
            yield FormSelect(
                label="Complexity",
                options=self._get_complexity_options(),
                value=self.complexity or "",
                prompt="Select complexity",
                id="complexity-select",
            )

            # Impact select
            yield FormSelect(
                label="Impact",
                options=self._get_impact_options(),
                value=self.impact or "",
                prompt="Select impact",
                id="impact-select",
            )

        yield Static(
            "These labels help organize and prioritize tasks. "
            "They're optional but useful for filtering.",
            classes="classification-hint",
        )

    def _compose_footer(self) -> ComposeResult:
        """Compose wizard footer with action buttons."""
        with Container(id="wizard-footer"):
            yield Button("Cancel", id="btn-cancel", variant="default")
            yield Button(
                "Creating..." if self.is_creating else "Create Task",
                id="btn-create",
                variant="primary",
                disabled=self.is_creating,
            )

    def _get_category_options(self) -> List[SelectOption]:
        """Get category select options."""
        return [
            SelectOption(value=key, label=label)
            for key, label in TASK_CATEGORY_LABELS.items()
        ]

    def _get_priority_options(self) -> List[SelectOption]:
        """Get priority select options."""
        return [
            SelectOption(value=key, label=label)
            for key, label in TASK_PRIORITY_LABELS.items()
        ]

    def _get_complexity_options(self) -> List[SelectOption]:
        """Get complexity select options."""
        return [
            SelectOption(value=key, label=label)
            for key, label in TASK_COMPLEXITY_LABELS.items()
        ]

    def _get_impact_options(self) -> List[SelectOption]:
        """Get impact select options."""
        return [
            SelectOption(value=key, label=label)
            for key, label in TASK_IMPACT_LABELS.items()
        ]

    def on_mount(self) -> None:
        """Focus description input on mount."""
        self.call_after_refresh(self._focus_description)

    def _focus_description(self) -> None:
        """Focus the description input."""
        try:
            description_input = self.query_one("#description-input", TextArea)
            description_input.focus()
        except Exception:
            pass

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        button_id = event.button.id

        if button_id == "btn-cancel":
            self.dismiss(None)

        elif button_id == "btn-create":
            self._create_task()

        elif button_id == "toggle-classification":
            self._toggle_classification()

    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle input changes."""
        if event.input.id == "title-input":
            self.title = event.value

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        """Handle text area changes."""
        if event.text_area.id == "description-input":
            self.description = event.text_area.text

    def on_switch_changed(self, event: Switch.Changed) -> None:
        """Handle switch changes."""
        if event.switch.id == "review-switch":
            self.require_review = event.value

    def on_form_select_changed(self, event: FormSelect.Changed) -> None:
        """Handle form select changes."""
        widget_id = event.widget.id

        if widget_id == "category-select":
            self.category = event.value if event.value else None
        elif widget_id == "priority-select":
            self.priority = event.value if event.value else None
        elif widget_id == "complexity-select":
            self.complexity = event.value if event.value else None
        elif widget_id == "impact-select":
            self.impact = event.value if event.value else None

    def _toggle_classification(self) -> None:
        """Toggle classification section visibility."""
        self.show_classification = not self.show_classification
        self.refresh(recompose=True)

    def _validate(self) -> Optional[str]:
        """Validate the form.

        Returns:
            Error message if validation fails, None if valid.
        """
        # Get current description value
        try:
            description_input = self.query_one("#description-input", TextArea)
            self.description = description_input.text
        except Exception:
            pass

        if not self.description.strip():
            return "Please provide a description"

        return None

    def _create_task(self) -> None:
        """Create the task."""
        # Validate
        error = self._validate()
        if error:
            self.error = error
            self.refresh(recompose=True)
            return

        self.is_creating = True
        self.error = None
        self.refresh(recompose=True)

        try:
            # Build task data
            data = TaskCreationData(
                title=self.title.strip(),
                description=self.description.strip(),
                category=self.category,  # type: ignore
                priority=self.priority,  # type: ignore
                complexity=self.complexity,  # type: ignore
                impact=self.impact,  # type: ignore
                require_review=self.require_review,
            )

            # Emit message
            self.post_message(self.TaskCreated(data))

            # Call callback if provided
            if self._on_create:
                self._on_create(data)

            # Dismiss with data
            self.dismiss(data)

        except Exception as e:
            self.error = f"Failed to create task: {str(e)}"
            self.is_creating = False
            self.refresh(recompose=True)

    def action_cancel(self) -> None:
        """Cancel and close wizard."""
        self.dismiss(None)

    def action_submit(self) -> None:
        """Submit the form."""
        if not self.is_creating:
            self._create_task()


# Export for easy importing
__all__ = [
    "TaskCreationWizard",
    "TaskCreationData",
]
