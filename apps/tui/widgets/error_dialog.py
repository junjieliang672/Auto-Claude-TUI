"""
Error Dialog Widget - Modal dialog for displaying errors with recovery options.

This module contains error handling widgets including:
- ErrorDialog: Modal for displaying error messages with recovery actions
- ErrorSeverity: Enum for error severity levels
- ErrorInfo: Dataclass for structured error information
- ErrorRecoveryOption: Dataclass for recovery action options

Provides user-friendly error messages with contextual recovery options.
"""

from __future__ import annotations

import traceback
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Callable, List, Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.message import Message
from textual.reactive import reactive
from textual.screen import ModalScreen
from textual.widgets import Button, Collapsible, Label, Static


class ErrorSeverity(Enum):
    """Error severity levels for styling and behavior."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class ErrorRecoveryOption:
    """A recovery action that can be taken for an error.

    Attributes:
        id: Unique identifier for the option.
        label: Display label for the button.
        description: Longer description of what this option does.
        action: Callback function to execute.
        is_primary: Whether this is the primary/recommended action.
        closes_dialog: Whether selecting this closes the dialog.
    """

    id: str
    label: str
    description: str = ""
    action: Optional[Callable[[], None]] = None
    is_primary: bool = False
    closes_dialog: bool = True


@dataclass
class ErrorInfo:
    """Structured error information for display.

    Attributes:
        title: Short error title.
        message: User-friendly error description.
        severity: Error severity level.
        details: Technical details (optional, for advanced users).
        error_code: Optional error code for reference.
        source: Where the error originated (e.g., "Backend", "Network").
        recovery_options: Available recovery actions.
        timestamp: When the error occurred.
        original_exception: The original exception object (for logging).
    """

    title: str
    message: str
    severity: ErrorSeverity = ErrorSeverity.ERROR
    details: Optional[str] = None
    error_code: Optional[str] = None
    source: Optional[str] = None
    recovery_options: List[ErrorRecoveryOption] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
    original_exception: Optional[Exception] = None

    @classmethod
    def from_exception(
        cls,
        exc: Exception,
        title: Optional[str] = None,
        message: Optional[str] = None,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        source: Optional[str] = None,
        recovery_options: Optional[List[ErrorRecoveryOption]] = None,
    ) -> "ErrorInfo":
        """Create ErrorInfo from an exception.

        Args:
            exc: The exception to convert.
            title: Custom title (defaults to exception type name).
            message: Custom message (defaults to exception message).
            severity: Error severity level.
            source: Error source identifier.
            recovery_options: Available recovery actions.

        Returns:
            ErrorInfo instance with exception details.
        """
        exc_name = type(exc).__name__
        exc_message = str(exc)

        # Generate readable title from exception name
        readable_title = "".join(
            " " + c if c.isupper() and i > 0 else c
            for i, c in enumerate(exc_name.replace("Error", "").replace("Exception", ""))
        ).strip()

        if not readable_title:
            readable_title = "An Error Occurred"

        return cls(
            title=title or f"{readable_title} Error",
            message=message or exc_message or "An unexpected error occurred.",
            severity=severity,
            details=traceback.format_exc(),
            source=source,
            recovery_options=recovery_options or [],
            original_exception=exc,
        )


# ============================================
# Error Severity Badge
# ============================================


class SeverityBadge(Static):
    """Badge displaying error severity with appropriate styling."""

    DEFAULT_CSS = """
    SeverityBadge {
        padding: 0 1;
        text-style: bold;
        min-width: 10;
        text-align: center;
    }

    SeverityBadge.info {
        background: $primary 30%;
        color: $primary;
    }

    SeverityBadge.warning {
        background: $warning 30%;
        color: $warning;
    }

    SeverityBadge.error {
        background: $error 30%;
        color: $error;
    }

    SeverityBadge.critical {
        background: $error;
        color: $background;
        text-style: bold;
    }
    """

    def __init__(self, severity: ErrorSeverity, **kwargs) -> None:
        """Initialize severity badge.

        Args:
            severity: The severity level to display.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._severity = severity

    def compose(self) -> ComposeResult:
        """Compose the badge content."""
        labels = {
            ErrorSeverity.INFO: "INFO",
            ErrorSeverity.WARNING: "WARNING",
            ErrorSeverity.ERROR: "ERROR",
            ErrorSeverity.CRITICAL: "CRITICAL",
        }
        yield Static(labels.get(self._severity, "ERROR"))

    def on_mount(self) -> None:
        """Apply severity class on mount."""
        self.add_class(self._severity.value)


# ============================================
# Error Dialog
# ============================================


class ErrorDialog(ModalScreen[Optional[str]]):
    """Modal dialog for displaying errors with recovery options.

    Displays user-friendly error messages with:
    - Clear error title and description
    - Severity indicator
    - Collapsible technical details
    - Recovery action buttons
    - Keyboard navigation support

    Returns the ID of the selected recovery option, or None if dismissed.

    Messages:
        RecoverySelected: Emitted when a recovery option is selected.
        ErrorDismissed: Emitted when the error dialog is dismissed.
    """

    BINDINGS = [
        Binding("escape", "dismiss_error", "Close"),
        Binding("enter", "primary_action", "Primary Action", show=False),
        Binding("r", "retry", "Retry", show=False),
    ]

    DEFAULT_CSS = """
    ErrorDialog {
        align: center middle;
        background: $background 60%;
    }

    ErrorDialog #dialog-container {
        width: 70;
        height: auto;
        max-height: 35;
        background: $surface;
        border: solid $error;
        padding: 0;
    }

    ErrorDialog #dialog-header {
        height: auto;
        padding: 1;
        background: $error 20%;
        border-bottom: solid $error;
    }

    ErrorDialog #header-row {
        layout: horizontal;
        height: auto;
    }

    ErrorDialog #error-icon {
        width: 4;
        height: 3;
        content-align: center middle;
        color: $error;
        text-style: bold;
    }

    ErrorDialog #header-content {
        width: 1fr;
    }

    ErrorDialog #dialog-title {
        text-style: bold;
        color: $error;
    }

    ErrorDialog #error-source {
        color: $text-muted;
        margin-top: 0;
    }

    ErrorDialog #dialog-body {
        padding: 1 2;
        height: auto;
        max-height: 20;
    }

    ErrorDialog #error-message {
        color: $foreground;
        margin-bottom: 1;
    }

    ErrorDialog #error-code {
        color: $text-muted;
        background: $panel;
        padding: 0 1;
        margin-bottom: 1;
    }

    ErrorDialog Collapsible {
        margin-top: 1;
        border: solid $border;
        background: $panel;
    }

    ErrorDialog Collapsible CollapsibleTitle {
        color: $text-muted;
    }

    ErrorDialog #error-details {
        padding: 1;
        background: $panel;
        color: $text-muted;
        max-height: 10;
        overflow: auto;
    }

    ErrorDialog #dialog-footer {
        height: auto;
        padding: 1;
        border-top: solid $border;
        layout: horizontal;
        align: right middle;
    }

    ErrorDialog #dialog-footer Button {
        margin-left: 1;
    }

    ErrorDialog #recovery-hint {
        color: $text-muted;
        width: 1fr;
        content-align: left middle;
    }

    ErrorDialog .btn-primary {
        background: $primary;
        color: $background;
    }

    ErrorDialog .btn-danger {
        background: $error;
        color: $background;
    }
    """

    # Reactive state
    show_details: bool = reactive(False)

    # Messages
    class RecoverySelected(Message):
        """Emitted when a recovery option is selected."""

        def __init__(self, option_id: str, error_info: ErrorInfo) -> None:
            self.option_id = option_id
            self.error_info = error_info
            super().__init__()

    class ErrorDismissed(Message):
        """Emitted when the error dialog is dismissed without action."""

        def __init__(self, error_info: ErrorInfo) -> None:
            self.error_info = error_info
            super().__init__()

    def __init__(
        self,
        error_info: ErrorInfo,
        show_details_initially: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the error dialog.

        Args:
            error_info: Structured error information to display.
            show_details_initially: Whether to show technical details initially.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.error_info = error_info
        self.show_details = show_details_initially

    def compose(self) -> ComposeResult:
        """Compose dialog content."""
        with Vertical(id="dialog-container"):
            yield from self._compose_header()
            yield from self._compose_body()
            yield from self._compose_footer()

    def _compose_header(self) -> ComposeResult:
        """Compose dialog header with icon and title."""
        with Container(id="dialog-header"):
            with Horizontal(id="header-row"):
                # Error icon based on severity
                icon = self._get_severity_icon()
                yield Static(icon, id="error-icon")

                with Vertical(id="header-content"):
                    yield Static(self.error_info.title, id="dialog-title")
                    if self.error_info.source:
                        yield Static(
                            f"Source: {self.error_info.source}",
                            id="error-source",
                        )

    def _compose_body(self) -> ComposeResult:
        """Compose dialog body with error details."""
        with Container(id="dialog-body"):
            # Main error message
            yield Static(self.error_info.message, id="error-message")

            # Error code if available
            if self.error_info.error_code:
                yield Static(
                    f"Error Code: {self.error_info.error_code}",
                    id="error-code",
                )

            # Collapsible technical details
            if self.error_info.details:
                with Collapsible(
                    title="Technical Details",
                    collapsed=not self.show_details,
                    id="details-collapsible",
                ):
                    yield Static(
                        self.error_info.details,
                        id="error-details",
                    )

    def _compose_footer(self) -> ComposeResult:
        """Compose dialog footer with action buttons."""
        with Container(id="dialog-footer"):
            # Recovery hint
            if self.error_info.recovery_options:
                primary = next(
                    (o for o in self.error_info.recovery_options if o.is_primary),
                    None,
                )
                if primary and primary.description:
                    yield Static(primary.description, id="recovery-hint")

            # Default close button if no recovery options
            if not self.error_info.recovery_options:
                yield Button("Close", id="btn-close", variant="primary")
            else:
                # Recovery option buttons
                for option in self.error_info.recovery_options:
                    variant = "primary" if option.is_primary else "default"
                    yield Button(
                        option.label,
                        id=f"btn-{option.id}",
                        variant=variant,
                        classes="btn-primary" if option.is_primary else "",
                    )

    def _get_severity_icon(self) -> str:
        """Get icon based on error severity."""
        icons = {
            ErrorSeverity.INFO: "i",
            ErrorSeverity.WARNING: "!",
            ErrorSeverity.ERROR: "X",
            ErrorSeverity.CRITICAL: "!!",
        }
        return icons.get(self.error_info.severity, "X")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        button_id = event.button.id

        if button_id == "btn-close":
            self._dismiss_error()
            return

        # Check for recovery option buttons
        if button_id and button_id.startswith("btn-"):
            option_id = button_id[4:]  # Remove "btn-" prefix
            option = next(
                (o for o in self.error_info.recovery_options if o.id == option_id),
                None,
            )

            if option:
                # Execute the action if provided
                if option.action:
                    try:
                        option.action()
                    except Exception as e:
                        self.app.notify(
                            f"Recovery action failed: {e}",
                            severity="error",
                        )

                # Emit message
                self.post_message(self.RecoverySelected(option_id, self.error_info))

                # Dismiss if option closes dialog
                if option.closes_dialog:
                    self.dismiss(option_id)

    def action_dismiss_error(self) -> None:
        """Dismiss the error dialog."""
        self._dismiss_error()

    def action_primary_action(self) -> None:
        """Execute the primary recovery action."""
        primary = next(
            (o for o in self.error_info.recovery_options if o.is_primary),
            None,
        )
        if primary:
            if primary.action:
                try:
                    primary.action()
                except Exception:
                    pass
            self.post_message(self.RecoverySelected(primary.id, self.error_info))
            if primary.closes_dialog:
                self.dismiss(primary.id)
        else:
            self._dismiss_error()

    def action_retry(self) -> None:
        """Execute retry action if available."""
        retry_option = next(
            (o for o in self.error_info.recovery_options if o.id == "retry"),
            None,
        )
        if retry_option:
            if retry_option.action:
                try:
                    retry_option.action()
                except Exception:
                    pass
            self.post_message(self.RecoverySelected("retry", self.error_info))
            if retry_option.closes_dialog:
                self.dismiss("retry")

    def _dismiss_error(self) -> None:
        """Dismiss the error dialog and emit message."""
        self.post_message(self.ErrorDismissed(self.error_info))
        self.dismiss(None)


# ============================================
# Common Error Types with Pre-configured Options
# ============================================


def create_network_error(
    message: str,
    retry_action: Optional[Callable[[], None]] = None,
    source: Optional[str] = None,
) -> ErrorInfo:
    """Create a network error with retry option.

    Args:
        message: Error message to display.
        retry_action: Callback to retry the operation.
        source: Error source identifier.

    Returns:
        Configured ErrorInfo for network errors.
    """
    options = [
        ErrorRecoveryOption(
            id="retry",
            label="Retry",
            description="Try the operation again",
            action=retry_action,
            is_primary=True,
        ),
        ErrorRecoveryOption(
            id="close",
            label="Close",
            description="Dismiss this error",
        ),
    ]

    return ErrorInfo(
        title="Network Error",
        message=message,
        severity=ErrorSeverity.ERROR,
        source=source or "Network",
        recovery_options=options,
    )


def create_file_error(
    message: str,
    file_path: Optional[str] = None,
    retry_action: Optional[Callable[[], None]] = None,
) -> ErrorInfo:
    """Create a file system error.

    Args:
        message: Error message to display.
        file_path: Path to the problematic file.
        retry_action: Callback to retry the operation.

    Returns:
        Configured ErrorInfo for file errors.
    """
    options = []
    if retry_action:
        options.append(
            ErrorRecoveryOption(
                id="retry",
                label="Retry",
                description="Try the operation again",
                action=retry_action,
                is_primary=True,
            )
        )
    options.append(
        ErrorRecoveryOption(
            id="close",
            label="Close",
            description="Dismiss this error",
            is_primary=not bool(retry_action),
        )
    )

    details = None
    if file_path:
        details = f"File: {file_path}"

    return ErrorInfo(
        title="File Error",
        message=message,
        severity=ErrorSeverity.ERROR,
        details=details,
        source="File System",
        recovery_options=options,
    )


def create_backend_error(
    message: str,
    details: Optional[str] = None,
    retry_action: Optional[Callable[[], None]] = None,
    ignore_action: Optional[Callable[[], None]] = None,
) -> ErrorInfo:
    """Create a backend/API error.

    Args:
        message: Error message to display.
        details: Technical details.
        retry_action: Callback to retry the operation.
        ignore_action: Callback to ignore and continue.

    Returns:
        Configured ErrorInfo for backend errors.
    """
    options = []
    if retry_action:
        options.append(
            ErrorRecoveryOption(
                id="retry",
                label="Retry",
                description="Try the operation again",
                action=retry_action,
                is_primary=True,
            )
        )
    if ignore_action:
        options.append(
            ErrorRecoveryOption(
                id="ignore",
                label="Ignore",
                description="Continue without completing this operation",
                action=ignore_action,
            )
        )
    options.append(
        ErrorRecoveryOption(
            id="close",
            label="Close",
            description="Dismiss this error",
            is_primary=not bool(retry_action),
        )
    )

    return ErrorInfo(
        title="Backend Error",
        message=message,
        severity=ErrorSeverity.ERROR,
        details=details,
        source="Backend",
        recovery_options=options,
    )


def create_validation_error(
    message: str,
    field_name: Optional[str] = None,
    suggestion: Optional[str] = None,
) -> ErrorInfo:
    """Create a validation error.

    Args:
        message: Error message to display.
        field_name: Name of the field with validation error.
        suggestion: Suggestion for fixing the error.

    Returns:
        Configured ErrorInfo for validation errors.
    """
    full_message = message
    if suggestion:
        full_message = f"{message}\n\nSuggestion: {suggestion}"

    return ErrorInfo(
        title="Validation Error" + (f": {field_name}" if field_name else ""),
        message=full_message,
        severity=ErrorSeverity.WARNING,
        source="Validation",
        recovery_options=[
            ErrorRecoveryOption(
                id="close",
                label="OK",
                description="Fix the issue and try again",
                is_primary=True,
            )
        ],
    )


def create_critical_error(
    message: str,
    details: Optional[str] = None,
    restart_action: Optional[Callable[[], None]] = None,
) -> ErrorInfo:
    """Create a critical/fatal error.

    Args:
        message: Error message to display.
        details: Technical details.
        restart_action: Callback to restart the application.

    Returns:
        Configured ErrorInfo for critical errors.
    """
    options = []
    if restart_action:
        options.append(
            ErrorRecoveryOption(
                id="restart",
                label="Restart App",
                description="Restart the application",
                action=restart_action,
                is_primary=True,
            )
        )
    options.append(
        ErrorRecoveryOption(
            id="close",
            label="Exit",
            description="Close the application",
            is_primary=not bool(restart_action),
        )
    )

    return ErrorInfo(
        title="Critical Error",
        message=message,
        severity=ErrorSeverity.CRITICAL,
        details=details,
        source="Application",
        recovery_options=options,
    )


# Export all public symbols
__all__ = [
    # Main classes
    "ErrorDialog",
    "ErrorInfo",
    "ErrorRecoveryOption",
    "ErrorSeverity",
    "SeverityBadge",
    # Helper functions
    "create_network_error",
    "create_file_error",
    "create_backend_error",
    "create_validation_error",
    "create_critical_error",
]
