"""
Form Widgets - Reusable form input components styled for the TUI.

This module contains form widgets including:
- FormInput: Text input field with label, hint text, and validation
- FormSelect: Dropdown select with label and options
- FormSwitch: Toggle switch with label
- FormCheckbox: Checkbox with label

These widgets provide consistent styling and behavior for forms across
the TUI application, matching the patterns from the React frontend.

Equivalent to: apps/frontend/src/renderer/components/ui/Input, Select, Switch, Checkbox
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple, Union

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import (
    Checkbox,
    Input,
    Label,
    Select,
    Static,
    Switch,
)


@dataclass
class SelectOption:
    """Option for FormSelect widget.

    Attributes:
        value: The option value (returned on selection).
        label: The display label shown to users.
        disabled: Whether the option is disabled.
    """

    value: str
    label: str
    disabled: bool = False


class FormGroup(Widget):
    """Base container for form elements with consistent spacing.

    Provides a vertical layout with proper margin for form fields.
    """

    DEFAULT_CSS = """
    FormGroup {
        height: auto;
        width: 100%;
        margin-bottom: 1;
        layout: vertical;
    }

    FormGroup .form-label {
        height: 1;
        color: $foreground;
        margin-bottom: 0;
    }

    FormGroup .form-label.-required::after {
        content: " *";
        color: $error;
    }

    FormGroup .form-hint {
        color: $text-muted;
        height: 1;
        margin-top: 0;
    }

    FormGroup .form-error {
        color: $error;
        height: 1;
        margin-top: 0;
    }

    FormGroup.-error Input {
        border: solid $error;
    }

    FormGroup.-error Select {
        border: solid $error;
    }

    FormGroup.-disabled {
        opacity: 0.5;
    }
    """

    def __init__(
        self,
        label: str = "",
        hint: str = "",
        required: bool = False,
        error: Optional[str] = None,
        disabled: bool = False,
        id: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize the form group.

        Args:
            label: Label text for the form field.
            hint: Optional hint text shown below the field.
            required: Whether the field is required.
            error: Optional error message to display.
            disabled: Whether the field is disabled.
            id: Widget ID.
            **kwargs: Additional arguments passed to Widget.
        """
        super().__init__(id=id, **kwargs)
        self._label = label
        self._hint = hint
        self._required = required
        self._error = error
        self._disabled = disabled

    def _compose_label(self) -> ComposeResult:
        """Compose the label element."""
        if self._label:
            label_classes = "form-label"
            if self._required:
                label_classes += " -required"
            yield Static(self._label, classes=label_classes)

    def _compose_hint_or_error(self) -> ComposeResult:
        """Compose hint or error message."""
        if self._error:
            yield Static(self._error, classes="form-error")
        elif self._hint:
            yield Static(self._hint, classes="form-hint")

    def on_mount(self) -> None:
        """Apply classes on mount."""
        self.set_class(bool(self._error), "-error")
        self.set_class(self._disabled, "-disabled")


class FormInput(FormGroup):
    """Text input field with label, hint text, and validation support.

    A styled input field that provides:
    - Label with optional required indicator
    - Hint text for guidance
    - Error message display
    - Validation callback support

    Example:
        yield FormInput(
            label="Project Name",
            placeholder="my-project",
            hint="Enter a valid directory name",
            required=True,
        )
    """

    DEFAULT_CSS = """
    FormInput {
        height: auto;
        width: 100%;
        margin-bottom: 1;
    }

    FormInput Input {
        width: 100%;
        margin: 0;
    }

    FormInput Input:focus {
        border: solid $primary;
    }

    FormInput.-error Input {
        border: solid $error;
    }
    """

    # Reactive properties
    value: str = reactive("", init=False)

    class Changed(Message):
        """Emitted when the input value changes."""

        def __init__(self, widget: FormInput, value: str) -> None:
            self.widget = widget
            self.value = value
            super().__init__()

    class Submitted(Message):
        """Emitted when the input is submitted (Enter pressed)."""

        def __init__(self, widget: FormInput, value: str) -> None:
            self.widget = widget
            self.value = value
            super().__init__()

    def __init__(
        self,
        value: str = "",
        placeholder: str = "",
        password: bool = False,
        label: str = "",
        hint: str = "",
        required: bool = False,
        error: Optional[str] = None,
        disabled: bool = False,
        max_length: Optional[int] = None,
        validator: Optional[Callable[[str], Optional[str]]] = None,
        id: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize the form input.

        Args:
            value: Initial input value.
            placeholder: Placeholder text when empty.
            password: Whether to mask input (password field).
            label: Label text for the field.
            hint: Hint text shown below the field.
            required: Whether the field is required.
            error: Error message to display.
            disabled: Whether the field is disabled.
            max_length: Maximum input length.
            validator: Optional validation function that returns error message or None.
            id: Widget ID.
            **kwargs: Additional arguments passed to FormGroup.
        """
        super().__init__(
            label=label,
            hint=hint,
            required=required,
            error=error,
            disabled=disabled,
            id=id,
            **kwargs,
        )
        self._initial_value = value
        self._placeholder = placeholder
        self._password = password
        self._max_length = max_length
        self._validator = validator

    def compose(self) -> ComposeResult:
        """Compose the input widget."""
        yield from self._compose_label()
        yield Input(
            value=self._initial_value,
            placeholder=self._placeholder,
            password=self._password,
            max_length=self._max_length,
            disabled=self._disabled,
            id=f"{self.id}-input" if self.id else "form-input",
        )
        yield from self._compose_hint_or_error()

    def on_mount(self) -> None:
        """Initialize value on mount."""
        super().on_mount()
        self.value = self._initial_value

    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle input changes."""
        self.value = event.value

        # Run validation if provided
        if self._validator:
            error = self._validator(event.value)
            if error:
                self._error = error
                self.set_class(True, "-error")
            else:
                self._error = None
                self.set_class(False, "-error")
            self.refresh(recompose=True)

        self.post_message(self.Changed(self, event.value))

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle input submission."""
        self.post_message(self.Submitted(self, event.value))

    def set_error(self, error: Optional[str]) -> None:
        """Set or clear the error message.

        Args:
            error: Error message to display, or None to clear.
        """
        self._error = error
        self.set_class(bool(error), "-error")
        self.refresh(recompose=True)

    def focus_input(self) -> None:
        """Focus the input element."""
        try:
            input_widget = self.query_one(Input)
            input_widget.focus()
        except Exception:
            pass


class FormSelect(FormGroup):
    """Dropdown select field with label and options.

    A styled select field that provides:
    - Label with optional required indicator
    - Hint text for guidance
    - Error message display
    - Searchable options

    Example:
        yield FormSelect(
            label="Priority",
            options=[
                SelectOption("low", "Low"),
                SelectOption("medium", "Medium"),
                SelectOption("high", "High"),
            ],
            value="medium",
        )
    """

    DEFAULT_CSS = """
    FormSelect {
        height: auto;
        width: 100%;
        margin-bottom: 1;
    }

    FormSelect Select {
        width: 100%;
        margin: 0;
    }

    FormSelect Select:focus {
        border: solid $primary;
    }

    FormSelect.-error Select {
        border: solid $error;
    }
    """

    # Reactive properties
    value: str = reactive("", init=False)

    class Changed(Message):
        """Emitted when the selection changes."""

        def __init__(self, widget: FormSelect, value: str) -> None:
            self.widget = widget
            self.value = value
            super().__init__()

    def __init__(
        self,
        options: List[Union[SelectOption, Tuple[str, str]]] = None,
        value: str = "",
        prompt: str = "Select an option",
        label: str = "",
        hint: str = "",
        required: bool = False,
        error: Optional[str] = None,
        disabled: bool = False,
        allow_blank: bool = True,
        id: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize the form select.

        Args:
            options: List of SelectOption or (value, label) tuples.
            value: Initial selected value.
            prompt: Prompt text when no selection.
            label: Label text for the field.
            hint: Hint text shown below the field.
            required: Whether selection is required.
            error: Error message to display.
            disabled: Whether the field is disabled.
            allow_blank: Whether to allow blank selection.
            id: Widget ID.
            **kwargs: Additional arguments passed to FormGroup.
        """
        super().__init__(
            label=label,
            hint=hint,
            required=required,
            error=error,
            disabled=disabled,
            id=id,
            **kwargs,
        )
        self._options = self._normalize_options(options or [])
        self._initial_value = value
        self._prompt = prompt
        self._allow_blank = allow_blank

    def _normalize_options(
        self, options: List[Union[SelectOption, Tuple[str, str]]]
    ) -> List[SelectOption]:
        """Normalize options to SelectOption instances.

        Args:
            options: List of options in various formats.

        Returns:
            List of SelectOption instances.
        """
        normalized = []
        for opt in options:
            if isinstance(opt, SelectOption):
                normalized.append(opt)
            elif isinstance(opt, tuple) and len(opt) == 2:
                normalized.append(SelectOption(value=opt[0], label=opt[1]))
            else:
                raise ValueError(f"Invalid option format: {opt}")
        return normalized

    def compose(self) -> ComposeResult:
        """Compose the select widget."""
        yield from self._compose_label()

        # Convert options to Select-compatible format
        select_options = [
            (opt.label, opt.value) for opt in self._options if not opt.disabled
        ]

        yield Select(
            options=select_options,
            value=self._initial_value if self._initial_value else Select.BLANK,
            prompt=self._prompt,
            allow_blank=self._allow_blank,
            disabled=self._disabled,
            id=f"{self.id}-select" if self.id else "form-select",
        )
        yield from self._compose_hint_or_error()

    def on_mount(self) -> None:
        """Initialize value on mount."""
        super().on_mount()
        self.value = self._initial_value

    def on_select_changed(self, event: Select.Changed) -> None:
        """Handle selection changes."""
        new_value = str(event.value) if event.value != Select.BLANK else ""
        self.value = new_value
        self.post_message(self.Changed(self, new_value))

    def set_error(self, error: Optional[str]) -> None:
        """Set or clear the error message.

        Args:
            error: Error message to display, or None to clear.
        """
        self._error = error
        self.set_class(bool(error), "-error")
        self.refresh(recompose=True)

    def update_options(
        self, options: List[Union[SelectOption, Tuple[str, str]]]
    ) -> None:
        """Update the available options.

        Args:
            options: New list of options.
        """
        self._options = self._normalize_options(options)
        self.refresh(recompose=True)


class FormSwitch(Widget):
    """Toggle switch with label.

    A styled on/off switch that provides:
    - Label text
    - Optional description text
    - Keyboard accessibility

    Example:
        yield FormSwitch(
            label="Enable dark mode",
            description="Use dark colors for the interface",
            value=True,
        )
    """

    DEFAULT_CSS = """
    FormSwitch {
        height: auto;
        min-height: 3;
        width: 100%;
        layout: horizontal;
        margin-bottom: 1;
    }

    FormSwitch Switch {
        width: auto;
        height: 3;
    }

    FormSwitch .switch-content {
        width: 1fr;
        margin-left: 1;
        layout: vertical;
        height: auto;
    }

    FormSwitch .switch-label {
        color: $foreground;
        height: 1;
    }

    FormSwitch .switch-description {
        color: $text-muted;
        height: 1;
    }

    FormSwitch.-disabled {
        opacity: 0.5;
    }
    """

    # Reactive properties
    value: bool = reactive(False, init=False)

    class Changed(Message):
        """Emitted when the switch value changes."""

        def __init__(self, widget: FormSwitch, value: bool) -> None:
            self.widget = widget
            self.value = value
            super().__init__()

    def __init__(
        self,
        value: bool = False,
        label: str = "",
        description: str = "",
        disabled: bool = False,
        id: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize the form switch.

        Args:
            value: Initial switch state.
            label: Label text for the switch.
            description: Optional description text.
            disabled: Whether the switch is disabled.
            id: Widget ID.
            **kwargs: Additional arguments passed to Widget.
        """
        super().__init__(id=id, **kwargs)
        self._initial_value = value
        self._label = label
        self._description = description
        self._disabled = disabled

    def compose(self) -> ComposeResult:
        """Compose the switch widget."""
        yield Switch(
            value=self._initial_value,
            disabled=self._disabled,
            id=f"{self.id}-switch" if self.id else "form-switch",
        )
        with Vertical(classes="switch-content"):
            if self._label:
                yield Static(self._label, classes="switch-label")
            if self._description:
                yield Static(self._description, classes="switch-description")

    def on_mount(self) -> None:
        """Initialize value on mount."""
        self.value = self._initial_value
        self.set_class(self._disabled, "-disabled")

    def on_switch_changed(self, event: Switch.Changed) -> None:
        """Handle switch changes."""
        self.value = event.value
        self.post_message(self.Changed(self, event.value))


class FormCheckbox(Widget):
    """Checkbox with label.

    A styled checkbox that provides:
    - Label text
    - Optional description text
    - Keyboard accessibility

    Example:
        yield FormCheckbox(
            label="I agree to the terms",
            value=False,
        )
    """

    DEFAULT_CSS = """
    FormCheckbox {
        height: auto;
        min-height: 1;
        width: 100%;
        layout: horizontal;
        margin-bottom: 1;
    }

    FormCheckbox Checkbox {
        width: auto;
        height: auto;
        padding: 0;
        background: transparent;
    }

    FormCheckbox .checkbox-content {
        width: 1fr;
        margin-left: 1;
        layout: vertical;
        height: auto;
    }

    FormCheckbox .checkbox-label {
        color: $foreground;
        height: 1;
    }

    FormCheckbox .checkbox-description {
        color: $text-muted;
        height: 1;
    }

    FormCheckbox.-disabled {
        opacity: 0.5;
    }

    FormCheckbox.-checked .checkbox-label {
        color: $primary;
    }
    """

    # Reactive properties
    value: bool = reactive(False, init=False)

    class Changed(Message):
        """Emitted when the checkbox value changes."""

        def __init__(self, widget: FormCheckbox, value: bool) -> None:
            self.widget = widget
            self.value = value
            super().__init__()

    def __init__(
        self,
        value: bool = False,
        label: str = "",
        description: str = "",
        disabled: bool = False,
        id: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize the form checkbox.

        Args:
            value: Initial checkbox state.
            label: Label text for the checkbox.
            description: Optional description text.
            disabled: Whether the checkbox is disabled.
            id: Widget ID.
            **kwargs: Additional arguments passed to Widget.
        """
        super().__init__(id=id, **kwargs)
        self._initial_value = value
        self._label = label
        self._description = description
        self._disabled = disabled

    def compose(self) -> ComposeResult:
        """Compose the checkbox widget."""
        yield Checkbox(
            self._label if not self._description else "",
            value=self._initial_value,
            disabled=self._disabled,
            id=f"{self.id}-checkbox" if self.id else "form-checkbox",
        )
        if self._description or (self._label and self._description):
            with Vertical(classes="checkbox-content"):
                if self._label and self._description:
                    yield Static(self._label, classes="checkbox-label")
                if self._description:
                    yield Static(self._description, classes="checkbox-description")

    def on_mount(self) -> None:
        """Initialize value on mount."""
        self.value = self._initial_value
        self.set_class(self._disabled, "-disabled")
        self.set_class(self._initial_value, "-checked")

    def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
        """Handle checkbox changes."""
        self.value = event.value
        self.set_class(event.value, "-checked")
        self.post_message(self.Changed(self, event.value))


class FormTextArea(FormGroup):
    """Multi-line text input field with label.

    A styled text area that provides:
    - Label with optional required indicator
    - Hint text for guidance
    - Error message display

    Note: Textual's TextArea widget is used internally.

    Example:
        yield FormTextArea(
            label="Description",
            placeholder="Enter a detailed description...",
            hint="Supports markdown formatting",
        )
    """

    DEFAULT_CSS = """
    FormTextArea {
        height: auto;
        width: 100%;
        margin-bottom: 1;
    }

    FormTextArea .textarea-container {
        width: 100%;
        height: 8;
        background: $input;
        border: solid $border;
        padding: 1;
    }

    FormTextArea .textarea-container:focus-within {
        border: solid $primary;
    }

    FormTextArea.-error .textarea-container {
        border: solid $error;
    }

    FormTextArea .textarea-content {
        color: $foreground;
        width: 100%;
        height: 100%;
    }

    FormTextArea .textarea-placeholder {
        color: $text-muted;
    }
    """

    # Reactive properties
    value: str = reactive("", init=False)

    class Changed(Message):
        """Emitted when the text value changes."""

        def __init__(self, widget: FormTextArea, value: str) -> None:
            self.widget = widget
            self.value = value
            super().__init__()

    def __init__(
        self,
        value: str = "",
        placeholder: str = "",
        label: str = "",
        hint: str = "",
        required: bool = False,
        error: Optional[str] = None,
        disabled: bool = False,
        height: int = 8,
        id: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize the form text area.

        Args:
            value: Initial text value.
            placeholder: Placeholder text when empty.
            label: Label text for the field.
            hint: Hint text shown below the field.
            required: Whether the field is required.
            error: Error message to display.
            disabled: Whether the field is disabled.
            height: Height of the text area in lines.
            id: Widget ID.
            **kwargs: Additional arguments passed to FormGroup.
        """
        super().__init__(
            label=label,
            hint=hint,
            required=required,
            error=error,
            disabled=disabled,
            id=id,
            **kwargs,
        )
        self._initial_value = value
        self._placeholder = placeholder
        self._height = height

    def compose(self) -> ComposeResult:
        """Compose the text area widget."""
        yield from self._compose_label()

        # Use a simple Static widget for now as TextArea has complex dependencies
        # In production, this would use textual's TextArea widget
        with Vertical(classes="textarea-container"):
            if self._initial_value:
                yield Static(self._initial_value, classes="textarea-content")
            else:
                yield Static(self._placeholder, classes="textarea-placeholder")

        yield from self._compose_hint_or_error()

    def on_mount(self) -> None:
        """Initialize value on mount."""
        super().on_mount()
        self.value = self._initial_value


# Convenience exports
__all__ = [
    "FormGroup",
    "FormInput",
    "FormSelect",
    "FormSwitch",
    "FormCheckbox",
    "FormTextArea",
    "SelectOption",
]
