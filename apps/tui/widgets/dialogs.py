"""
Dialog Widgets - Modal dialogs for user interactions.

This module contains dialog widgets including:
- AddProjectDialog: Modal for adding a new project (open existing or create new)
- DirectoryInput: Input widget for directory paths

Equivalent to: apps/frontend/src/renderer/components/AddProjectModal.tsx
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Optional, Literal

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.message import Message
from textual.reactive import reactive
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Static, Switch


# Type alias for dialog steps
DialogStep = Literal["choose", "create-form"]


class DirectoryInput(Static):
    """Input widget for directory paths with browse hint."""

    DEFAULT_CSS = """
    DirectoryInput {
        layout: horizontal;
        height: 3;
        width: 100%;
    }

    DirectoryInput Input {
        width: 1fr;
    }

    DirectoryInput Button {
        width: 10;
        min-width: 10;
        margin-left: 1;
    }
    """

    def __init__(
        self,
        value: str = "",
        placeholder: str = "Enter directory path...",
        id: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize directory input.

        Args:
            value: Initial value.
            placeholder: Placeholder text.
            id: Widget ID.
            **kwargs: Additional arguments.
        """
        super().__init__(id=id, **kwargs)
        self._value = value
        self._placeholder = placeholder

    def compose(self) -> ComposeResult:
        """Compose directory input."""
        yield Input(
            value=self._value,
            placeholder=self._placeholder,
            id=f"{self.id}-input" if self.id else "dir-input",
        )
        yield Button("Browse", id=f"{self.id}-browse" if self.id else "browse-btn")

    @property
    def value(self) -> str:
        """Get the current directory value."""
        try:
            input_widget = self.query_one(Input)
            return input_widget.value
        except Exception:
            return self._value

    @value.setter
    def value(self, new_value: str) -> None:
        """Set the directory value."""
        self._value = new_value
        try:
            input_widget = self.query_one(Input)
            input_widget.value = new_value
        except Exception:
            pass


class AddProjectDialog(ModalScreen[Optional[dict]]):
    """Dialog for adding a new project.

    Provides two options:
    1. Open an existing project directory
    2. Create a new project with name, location, and git init option

    Returns a dict with project info on success, None if cancelled.

    Messages:
        ProjectOpened: Emitted when an existing project is opened.
        ProjectCreated: Emitted when a new project is created.
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel"),
        Binding("enter", "confirm", "Confirm", show=False),
    ]

    DEFAULT_CSS = """
    AddProjectDialog {
        align: center middle;
        background: $background 60%;
    }

    AddProjectDialog #dialog-container {
        width: 60;
        height: auto;
        max-height: 30;
        background: $surface;
        border: solid $border;
        padding: 0;
    }

    AddProjectDialog #dialog-header {
        height: auto;
        padding: 1;
        background: $surface;
        border-bottom: solid $border;
    }

    AddProjectDialog #dialog-title {
        text-style: bold;
        color: $foreground;
    }

    AddProjectDialog #dialog-description {
        color: $text-muted;
        margin-top: 1;
    }

    AddProjectDialog #dialog-body {
        padding: 1;
        height: auto;
    }

    AddProjectDialog .option-button {
        width: 100%;
        height: auto;
        min-height: 5;
        padding: 1;
        margin-bottom: 1;
        background: $surface;
        border: solid $border;
    }

    AddProjectDialog .option-button:hover {
        background: $accent;
        border: solid $primary;
    }

    AddProjectDialog .option-button:focus {
        background: $accent;
        border: solid $primary;
    }

    AddProjectDialog .option-icon {
        width: 4;
        height: 3;
        content-align: center middle;
        color: $primary;
    }

    AddProjectDialog .option-content {
        width: 1fr;
    }

    AddProjectDialog .option-title {
        text-style: bold;
        color: $foreground;
    }

    AddProjectDialog .option-desc {
        color: $text-muted;
    }

    AddProjectDialog .option-arrow {
        width: 3;
        height: 3;
        content-align: center middle;
        color: $text-muted;
    }

    AddProjectDialog .form-group {
        height: auto;
        margin-bottom: 1;
    }

    AddProjectDialog .form-label {
        height: 2;
        color: $foreground;
    }

    AddProjectDialog .form-hint {
        color: $text-muted;
        height: 2;
    }

    AddProjectDialog .preview-path {
        color: $text-muted;
        background: $panel;
        padding: 0 1;
        height: 2;
        margin-top: 1;
    }

    AddProjectDialog .switch-row {
        height: 3;
        layout: horizontal;
        margin-top: 1;
    }

    AddProjectDialog .switch-row Switch {
        width: auto;
    }

    AddProjectDialog .switch-row .switch-label {
        width: 1fr;
        margin-left: 1;
        content-align: left middle;
    }

    AddProjectDialog .error-message {
        color: $error;
        background: $error 10%;
        padding: 1;
        margin-top: 1;
        border: solid $error;
    }

    AddProjectDialog #dialog-footer {
        height: auto;
        padding: 1;
        border-top: solid $border;
        layout: horizontal;
        align: right middle;
    }

    AddProjectDialog #dialog-footer Button {
        margin-left: 1;
    }
    """

    # Reactive state
    step: DialogStep = reactive("choose")
    project_name: str = reactive("")
    project_location: str = reactive("")
    init_git: bool = reactive(True)
    error: Optional[str] = reactive(None)
    is_creating: bool = reactive(False)

    # Messages for parent communication
    class ProjectOpened(Message):
        """Emitted when an existing project is opened."""

        def __init__(self, path: str, needs_init: bool = False) -> None:
            self.path = path
            self.needs_init = needs_init
            super().__init__()

    class ProjectCreated(Message):
        """Emitted when a new project is created."""

        def __init__(self, path: str, name: str, git_initialized: bool) -> None:
            self.path = path
            self.name = name
            self.git_initialized = git_initialized
            super().__init__()

    def __init__(self, default_location: Optional[str] = None, **kwargs) -> None:
        """Initialize the dialog.

        Args:
            default_location: Default location for new projects.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._default_location = default_location or str(Path.home())

    def compose(self) -> ComposeResult:
        """Compose dialog content."""
        with Vertical(id="dialog-container"):
            yield from self._compose_header()
            yield from self._compose_body()
            yield from self._compose_footer()

    def _compose_header(self) -> ComposeResult:
        """Compose dialog header."""
        with Container(id="dialog-header"):
            if self.step == "choose":
                yield Static("Add Project", id="dialog-title")
                yield Static(
                    "Choose how to add a project to Auto Claude",
                    id="dialog-description",
                )
            else:
                yield Static("Create New Project", id="dialog-title")
                yield Static(
                    "Set up a new project directory",
                    id="dialog-description",
                )

    def _compose_body(self) -> ComposeResult:
        """Compose dialog body."""
        with Container(id="dialog-body"):
            if self.step == "choose":
                yield from self._compose_choose_step()
            else:
                yield from self._compose_create_form()

    def _compose_choose_step(self) -> ComposeResult:
        """Compose the choose step with options."""
        # Open existing option
        with Horizontal(classes="option-button", id="btn-open-existing"):
            yield Static("[folder]", classes="option-icon")
            with Vertical(classes="option-content"):
                yield Static("Open Existing Project", classes="option-title")
                yield Static(
                    "Select a folder with existing code",
                    classes="option-desc",
                )
            yield Static(">", classes="option-arrow")

        # Create new option
        with Horizontal(classes="option-button", id="btn-create-new"):
            yield Static("[+]", classes="option-icon")
            with Vertical(classes="option-content"):
                yield Static("Create New Project", classes="option-title")
                yield Static(
                    "Start a fresh project in a new folder",
                    classes="option-desc",
                )
            yield Static(">", classes="option-arrow")

        # Error display
        if self.error:
            yield Static(self.error, classes="error-message")

    def _compose_create_form(self) -> ComposeResult:
        """Compose the create project form."""
        # Project name
        with Container(classes="form-group"):
            yield Static("Project Name", classes="form-label")
            yield Input(
                value=self.project_name,
                placeholder="my-project",
                id="input-name",
            )
            yield Static(
                "This will be the folder name",
                classes="form-hint",
            )

        # Project location
        with Container(classes="form-group"):
            yield Static("Location", classes="form-label")
            yield DirectoryInput(
                value=self.project_location or self._default_location,
                placeholder="Select parent directory...",
                id="input-location",
            )

            # Preview path
            if self.project_name and self.project_location:
                preview = f"{self.project_location}/{self.project_name}"
                yield Static(f"Will create: {preview}", classes="preview-path")

        # Git init switch
        with Horizontal(classes="switch-row"):
            yield Switch(value=self.init_git, id="switch-git")
            yield Static(
                "Initialize git repository",
                classes="switch-label",
            )

        # Error display
        if self.error:
            yield Static(self.error, classes="error-message")

    def _compose_footer(self) -> ComposeResult:
        """Compose dialog footer."""
        with Container(id="dialog-footer"):
            if self.step == "choose":
                yield Button("Cancel", id="btn-cancel", variant="default")
            else:
                yield Button("Back", id="btn-back", variant="default")
                yield Button(
                    "Creating..." if self.is_creating else "Create Project",
                    id="btn-create",
                    variant="primary",
                    disabled=self.is_creating,
                )

    def on_mount(self) -> None:
        """Handle mount - set initial location."""
        self.project_location = self._default_location

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        button_id = event.button.id

        if button_id == "btn-cancel":
            self.dismiss(None)

        elif button_id == "btn-back":
            self._go_back()

        elif button_id == "btn-create":
            self._create_project()

        elif button_id and button_id.endswith("-browse"):
            self._browse_directory()

    async def on_click(self, event) -> None:
        """Handle click events on option buttons."""
        # Check if clicked on option buttons
        try:
            widget = event.widget
            # Walk up to find option button
            while widget and not widget.has_class("option-button"):
                widget = widget.parent

            if widget and widget.id == "btn-open-existing":
                await self._open_existing()
            elif widget and widget.id == "btn-create-new":
                self._go_to_create_form()
        except Exception:
            pass

    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle input changes."""
        if event.input.id == "input-name":
            self.project_name = event.value
            self._refresh_preview()

    def on_switch_changed(self, event: Switch.Changed) -> None:
        """Handle switch changes."""
        if event.switch.id == "switch-git":
            self.init_git = event.value

    def _go_to_create_form(self) -> None:
        """Switch to create form step."""
        self.step = "create-form"
        self.error = None
        self.refresh(recompose=True)

        # Focus on name input
        self.call_after_refresh(self._focus_name_input)

    def _focus_name_input(self) -> None:
        """Focus the name input after refresh."""
        try:
            name_input = self.query_one("#input-name", Input)
            name_input.focus()
        except Exception:
            pass

    def _go_back(self) -> None:
        """Go back to choose step."""
        self.step = "choose"
        self.error = None
        self.refresh(recompose=True)

    def _refresh_preview(self) -> None:
        """Refresh the preview path."""
        # The preview is shown in compose, so we need to refresh
        try:
            location_input = self.query_one("#input-location", DirectoryInput)
            self.project_location = location_input.value
        except Exception:
            pass
        self.refresh(recompose=True)

    def _browse_directory(self) -> None:
        """Browse for a directory.

        Note: In terminal environment, we can't easily open a native file browser.
        Users should type the path directly or use tab completion in their shell.
        This provides feedback about the limitation.
        """
        self.app.notify(
            "Enter the directory path manually. "
            "Use ~ for home directory.",
            title="Directory Selection",
        )

    async def _open_existing(self) -> None:
        """Open an existing project directory.

        Prompts user to enter a path.
        """
        # For terminal apps, we'll prompt for the path
        # In a real implementation, this might use a file browser widget

        # Create a simple input dialog inline
        self.step = "create-form"
        self.error = None

        # We'll repurpose the create form but with different handling
        # For now, notify user to enter path
        self.app.notify(
            "Enter the path to your existing project",
            title="Open Project",
        )

        # Actually, let's show a simpler path input
        # Reset to choose and show path input
        self._show_path_input_dialog()

    def _show_path_input_dialog(self) -> None:
        """Show a simple path input for opening existing projects."""
        # We'll use a simple approach - show a notification and let user know
        # they can type the path

        # For simplicity, push a dedicated screen or use inline input
        # Here we'll just update state to show a path input

        # Set step to a temporary state
        self.error = None
        self.step = "choose"  # Stay on choose but handle path input

        # Create temp container with just path input
        self._show_open_mode = True
        self.refresh(recompose=True)

    def _expand_path(self, path: str) -> str:
        """Expand user path shortcuts.

        Args:
            path: Path that may contain ~ or environment variables.

        Returns:
            Expanded absolute path.
        """
        return os.path.expanduser(os.path.expandvars(path))

    def _validate_existing_project(self, path: str) -> Optional[str]:
        """Validate an existing project path.

        Args:
            path: Path to validate.

        Returns:
            Error message if invalid, None if valid.
        """
        expanded = self._expand_path(path)

        if not os.path.exists(expanded):
            return f"Directory does not exist: {expanded}"

        if not os.path.isdir(expanded):
            return f"Path is not a directory: {expanded}"

        return None

    def _validate_new_project(self) -> Optional[str]:
        """Validate new project settings.

        Returns:
            Error message if invalid, None if valid.
        """
        if not self.project_name.strip():
            return "Project name is required"

        if not self.project_location.strip():
            return "Location is required"

        # Check for invalid characters in name
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            if char in self.project_name:
                return f"Project name cannot contain: {invalid_chars}"

        # Check if location exists
        expanded_location = self._expand_path(self.project_location)
        if not os.path.exists(expanded_location):
            return f"Parent directory does not exist: {expanded_location}"

        # Check if project folder already exists
        project_path = os.path.join(expanded_location, self.project_name)
        if os.path.exists(project_path):
            return f"Folder already exists: {project_path}"

        return None

    def _create_project(self) -> None:
        """Create a new project."""
        # Update location from input
        try:
            location_input = self.query_one("#input-location", DirectoryInput)
            self.project_location = location_input.value
        except Exception:
            pass

        # Validate
        error = self._validate_new_project()
        if error:
            self.error = error
            self.refresh(recompose=True)
            return

        self.is_creating = True
        self.error = None
        self.refresh(recompose=True)

        try:
            # Create the project directory
            expanded_location = self._expand_path(self.project_location)
            project_path = os.path.join(expanded_location, self.project_name.strip())

            os.makedirs(project_path, exist_ok=False)

            # Initialize git if requested
            git_initialized = False
            if self.init_git:
                try:
                    subprocess.run(
                        ["git", "init"],
                        cwd=project_path,
                        capture_output=True,
                        check=True,
                    )
                    git_initialized = True
                except subprocess.CalledProcessError:
                    # Git init failed, but directory was created
                    self.app.notify(
                        "Directory created but git init failed",
                        severity="warning",
                    )
                except FileNotFoundError:
                    # Git not installed
                    self.app.notify(
                        "Git not found - directory created without git",
                        severity="warning",
                    )

            # Emit message and return result
            self.post_message(
                self.ProjectCreated(
                    path=project_path,
                    name=self.project_name.strip(),
                    git_initialized=git_initialized,
                )
            )

            self.dismiss({
                "path": project_path,
                "name": self.project_name.strip(),
                "created": True,
                "git_initialized": git_initialized,
            })

        except FileExistsError:
            self.error = f"Folder already exists"
            self.is_creating = False
            self.refresh(recompose=True)

        except PermissionError:
            self.error = "Permission denied - cannot create directory"
            self.is_creating = False
            self.refresh(recompose=True)

        except Exception as e:
            self.error = f"Failed to create project: {str(e)}"
            self.is_creating = False
            self.refresh(recompose=True)

    def action_cancel(self) -> None:
        """Cancel and close dialog."""
        self.dismiss(None)

    def action_confirm(self) -> None:
        """Confirm action based on current step."""
        if self.step == "create-form":
            self._create_project()


class OpenProjectDialog(ModalScreen[Optional[str]]):
    """Simple dialog for opening an existing project by path.

    Returns the project path on success, None if cancelled.
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel"),
        Binding("enter", "confirm", "Open"),
    ]

    DEFAULT_CSS = """
    OpenProjectDialog {
        align: center middle;
        background: $background 60%;
    }

    OpenProjectDialog #dialog-container {
        width: 60;
        height: auto;
        max-height: 20;
        background: $surface;
        border: solid $border;
        padding: 1;
    }

    OpenProjectDialog #dialog-title {
        text-style: bold;
        color: $foreground;
        margin-bottom: 1;
    }

    OpenProjectDialog #dialog-description {
        color: $text-muted;
        margin-bottom: 1;
    }

    OpenProjectDialog Input {
        width: 100%;
        margin-bottom: 1;
    }

    OpenProjectDialog .error-message {
        color: $error;
        background: $error 10%;
        padding: 1;
        margin-bottom: 1;
        border: solid $error;
    }

    OpenProjectDialog #dialog-buttons {
        layout: horizontal;
        height: auto;
        align: right middle;
        margin-top: 1;
    }

    OpenProjectDialog #dialog-buttons Button {
        margin-left: 1;
    }
    """

    error: Optional[str] = reactive(None)

    def __init__(self, initial_path: str = "", **kwargs) -> None:
        """Initialize dialog.

        Args:
            initial_path: Initial path to show.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._initial_path = initial_path

    def compose(self) -> ComposeResult:
        """Compose dialog content."""
        with Vertical(id="dialog-container"):
            yield Static("Open Existing Project", id="dialog-title")
            yield Static(
                "Enter the path to your project directory",
                id="dialog-description",
            )
            yield Input(
                value=self._initial_path,
                placeholder="~/projects/my-project",
                id="path-input",
            )

            if self.error:
                yield Static(self.error, classes="error-message")

            with Horizontal(id="dialog-buttons"):
                yield Button("Cancel", id="btn-cancel", variant="default")
                yield Button("Open", id="btn-open", variant="primary")

    def on_mount(self) -> None:
        """Focus input on mount."""
        try:
            self.query_one("#path-input", Input).focus()
        except Exception:
            pass

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-cancel":
            self.dismiss(None)
        elif event.button.id == "btn-open":
            self._open_project()

    def _open_project(self) -> None:
        """Validate and open the project."""
        try:
            path_input = self.query_one("#path-input", Input)
            path = path_input.value.strip()
        except Exception:
            self.error = "Unable to get path"
            self.refresh(recompose=True)
            return

        if not path:
            self.error = "Please enter a project path"
            self.refresh(recompose=True)
            return

        # Expand path
        expanded = os.path.expanduser(os.path.expandvars(path))

        # Validate
        if not os.path.exists(expanded):
            self.error = f"Path does not exist: {expanded}"
            self.refresh(recompose=True)
            return

        if not os.path.isdir(expanded):
            self.error = f"Path is not a directory: {expanded}"
            self.refresh(recompose=True)
            return

        # Success
        self.dismiss(expanded)

    def action_cancel(self) -> None:
        """Cancel dialog."""
        self.dismiss(None)

    def action_confirm(self) -> None:
        """Confirm and open project."""
        self._open_project()
