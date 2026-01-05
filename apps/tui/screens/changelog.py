"""
Changelog Screen - View and generate changelogs.

This screen provides a changelog generation wizard matching the React Changelog component:
- 3-step wizard (Select → Generate → Release)
- Multiple source modes: tasks, git history, branch diff
- Task and commit selection
- Configuration options for format, audience, emoji level
- Preview and edit generated changelog
- Save and copy functionality

Equivalent to: apps/frontend/src/renderer/components/Changelog.tsx
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Dict, List, Literal, Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, VerticalScroll
from textual.message import Message
from textual.reactive import reactive
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import (
    Button,
    Checkbox,
    Input,
    Label,
    Select,
    Static,
    TextArea,
)


# Type aliases matching React frontend types
ChangelogSourceMode = Literal["tasks", "git-history", "branch-diff"]
ChangelogFormat = Literal["markdown", "conventional", "keep-a-changelog"]
ChangelogAudience = Literal["technical", "non-technical", "mixed"]
ChangelogEmojiLevel = Literal["none", "minimal", "moderate", "expressive"]
WizardStep = Literal[1, 2, 3]
GitHistoryType = Literal["recent", "since-date", "tag-range", "since-version"]


# Labels matching React frontend constants
SOURCE_MODE_LABELS: Dict[str, str] = {
    "tasks": "Completed Tasks",
    "git-history": "Git History",
    "branch-diff": "Branch Comparison",
}

SOURCE_MODE_DESCRIPTIONS: Dict[str, str] = {
    "tasks": "Generate changelog from completed tasks in the Kanban board",
    "git-history": "Generate changelog from commit history",
    "branch-diff": "Generate changelog from commits between two branches",
}

SOURCE_MODE_ICONS: Dict[str, str] = {
    "tasks": "📋",
    "git-history": "📜",
    "branch-diff": "🔀",
}

FORMAT_LABELS: Dict[str, str] = {
    "markdown": "Markdown",
    "conventional": "Conventional Commits",
    "keep-a-changelog": "Keep a Changelog",
}

AUDIENCE_LABELS: Dict[str, str] = {
    "technical": "Technical",
    "non-technical": "Non-Technical",
    "mixed": "Mixed",
}

EMOJI_LEVEL_LABELS: Dict[str, str] = {
    "none": "None",
    "minimal": "Minimal",
    "moderate": "Moderate",
    "expressive": "Expressive",
}

GIT_HISTORY_TYPE_LABELS: Dict[str, str] = {
    "recent": "Recent Commits",
    "since-date": "Since Date",
    "tag-range": "Tag Range",
    "since-version": "Since Version",
}

STEP_LABELS: Dict[int, str] = {
    1: "Select",
    2: "Generate",
    3: "Release",
}

STEP_DESCRIPTIONS: Dict[int, str] = {
    1: "Select completed tasks to include",
    2: "Configure and generate changelog",
    3: "Release and archive tasks",
}


@dataclass
class ChangelogTask:
    """A task to include in the changelog."""

    id: str
    title: str
    description: str
    completed_at: Optional[datetime] = None
    spec_id: Optional[str] = None
    labels: List[str] = field(default_factory=list)


@dataclass
class GitCommit:
    """A git commit for changelog generation."""

    short_hash: str
    full_hash: str
    message: str
    author: str
    date: datetime
    is_merge: bool = False


@dataclass
class GitBranchInfo:
    """Information about a git branch."""

    name: str
    is_current: bool = False
    is_remote: bool = False


@dataclass
class GitTagInfo:
    """Information about a git tag."""

    name: str
    date: Optional[datetime] = None


@dataclass
class ChangelogConfig:
    """Configuration for changelog generation."""

    version: str = ""
    date: str = ""
    format: ChangelogFormat = "markdown"
    audience: ChangelogAudience = "mixed"
    emoji_level: ChangelogEmojiLevel = "minimal"
    custom_instructions: str = ""


@dataclass
class GenerationProgress:
    """Progress of changelog generation."""

    stage: str = ""
    progress: int = 0
    message: str = ""
    error: str = ""


def truncate_text(text: str, max_length: int = 50) -> str:
    """Truncate text with ellipsis if too long."""
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


def format_date(dt: datetime) -> str:
    """Format a datetime for display."""
    return dt.strftime("%Y-%m-%d")


class StepIndicator(Widget):
    """Step indicator for the wizard progress."""

    DEFAULT_CSS = """
    StepIndicator {
        layout: horizontal;
        height: 3;
        padding: 0 1;
    }

    StepIndicator .step-item {
        layout: horizontal;
        height: 1;
        padding: 0 1;
    }

    StepIndicator .step-circle {
        width: 3;
        height: 1;
        text-align: center;
        background: $muted;
        color: $text-muted;
    }

    StepIndicator .step-circle.-active {
        background: $primary;
        color: $primary-foreground;
    }

    StepIndicator .step-circle.-complete {
        background: $success;
        color: $success-foreground;
    }

    StepIndicator .step-label {
        margin-left: 1;
        color: $text-muted;
    }

    StepIndicator .step-label.-active {
        color: $foreground;
        text-style: bold;
    }

    StepIndicator .step-connector {
        width: 4;
        height: 1;
        content-align: center middle;
        color: $border;
    }
    """

    def __init__(self, current_step: WizardStep = 1, **kwargs) -> None:
        """Initialize the step indicator.

        Args:
            current_step: The current wizard step.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._current_step = current_step

    def compose(self) -> ComposeResult:
        """Create the indicator content."""
        for step in [1, 2, 3]:
            is_active = step == self._current_step
            is_complete = step < self._current_step

            circle_class = "-active" if is_active else "-complete" if is_complete else ""
            label_class = "-active" if is_active else ""

            with Horizontal(classes="step-item"):
                circle_text = "✓" if is_complete else str(step)
                yield Static(circle_text, classes=f"step-circle {circle_class}")
                yield Static(STEP_LABELS[step], classes=f"step-label {label_class}")

            if step < 3:
                yield Static("───", classes="step-connector")


class SourceModeCard(Widget):
    """Card for selecting changelog source mode."""

    DEFAULT_CSS = """
    SourceModeCard {
        width: 100%;
        height: auto;
        padding: 1;
        margin-bottom: 1;
        background: $surface;
        border: solid $border;
    }

    SourceModeCard:hover {
        background: $surface-lighten-1;
    }

    SourceModeCard.-selected {
        border: solid $primary;
        background: $primary 10%;
    }

    SourceModeCard .card-header {
        layout: horizontal;
        height: 1;
        margin-bottom: 1;
    }

    SourceModeCard .card-icon {
        width: 3;
    }

    SourceModeCard .card-title {
        width: 1fr;
        text-style: bold;
    }

    SourceModeCard .card-badge {
        width: auto;
        padding: 0 1;
        background: $muted;
        color: $text-muted;
    }

    SourceModeCard .card-description {
        color: $text-muted;
    }
    """

    class Selected(Message):
        """Message sent when mode is selected."""

        def __init__(self, mode: ChangelogSourceMode) -> None:
            self.mode = mode
            super().__init__()

    def __init__(
        self,
        mode: ChangelogSourceMode,
        is_selected: bool = False,
        count: int = 0,
        **kwargs,
    ) -> None:
        """Initialize the source mode card.

        Args:
            mode: The source mode.
            is_selected: Whether this card is selected.
            count: Count to show in badge (e.g., task count).
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._mode = mode
        self._is_selected = is_selected
        self._count = count
        self.can_focus = True

    def compose(self) -> ComposeResult:
        """Create the card content."""
        icon = SOURCE_MODE_ICONS.get(self._mode, "📄")
        title = SOURCE_MODE_LABELS.get(self._mode, self._mode)
        desc = SOURCE_MODE_DESCRIPTIONS.get(self._mode, "")

        with Horizontal(classes="card-header"):
            yield Static(icon, classes="card-icon")
            yield Static(title, classes="card-title")
            if self._mode == "tasks" and self._count > 0:
                yield Static(str(self._count), classes="card-badge")

        yield Static(desc, classes="card-description")

    def on_mount(self) -> None:
        """Update classes on mount."""
        self.set_class(self._is_selected, "-selected")

    def on_click(self) -> None:
        """Handle click."""
        self.post_message(self.Selected(self._mode))


class TaskCard(Widget):
    """Card for displaying a changelog task."""

    DEFAULT_CSS = """
    TaskCard {
        width: 100%;
        height: auto;
        min-height: 4;
        padding: 1;
        margin-bottom: 1;
        background: $surface;
        border: solid $border;
    }

    TaskCard:hover {
        background: $surface-lighten-1;
    }

    TaskCard.-selected {
        border: solid $primary;
        background: $primary 10%;
    }

    TaskCard .task-header {
        layout: horizontal;
        height: 1;
        margin-bottom: 1;
    }

    TaskCard .task-checkbox {
        width: 3;
    }

    TaskCard .task-title {
        width: 1fr;
        text-style: bold;
    }

    TaskCard .task-description {
        color: $text-muted;
        margin-left: 3;
    }

    TaskCard .task-labels {
        layout: horizontal;
        height: 1;
        margin-top: 1;
        margin-left: 3;
    }

    TaskCard .label-badge {
        padding: 0 1;
        margin-right: 1;
        background: $muted;
        color: $text-muted;
    }
    """

    class Toggled(Message):
        """Message sent when task is toggled."""

        def __init__(self, task_id: str, selected: bool) -> None:
            self.task_id = task_id
            self.selected = selected
            super().__init__()

    def __init__(
        self,
        task: ChangelogTask,
        is_selected: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the task card.

        Args:
            task: The task data.
            is_selected: Whether this task is selected.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._task = task
        self._is_selected = is_selected
        self.can_focus = True

    def compose(self) -> ComposeResult:
        """Create the card content."""
        with Horizontal(classes="task-header"):
            yield Checkbox(
                "",
                value=self._is_selected,
                id=f"cb-{self._task.id}",
                classes="task-checkbox",
            )
            yield Static(
                truncate_text(self._task.title, 40),
                classes="task-title",
            )

        if self._task.description:
            yield Static(
                truncate_text(self._task.description, 60),
                classes="task-description",
            )

        if self._task.labels:
            with Horizontal(classes="task-labels"):
                for label in self._task.labels[:3]:
                    yield Static(label, classes="label-badge")

    def on_mount(self) -> None:
        """Update classes on mount."""
        self.set_class(self._is_selected, "-selected")

    def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
        """Handle checkbox change."""
        self._is_selected = event.value
        self.set_class(self._is_selected, "-selected")
        self.post_message(self.Toggled(self._task.id, event.value))


class CommitCard(Widget):
    """Card for displaying a git commit."""

    DEFAULT_CSS = """
    CommitCard {
        width: 100%;
        height: auto;
        min-height: 3;
        padding: 1;
        margin-bottom: 1;
        background: $surface;
        border: solid $border;
    }

    CommitCard .commit-header {
        layout: horizontal;
        height: 1;
    }

    CommitCard .commit-hash {
        width: 10;
        color: $primary;
    }

    CommitCard .commit-message {
        width: 1fr;
    }

    CommitCard .commit-meta {
        layout: horizontal;
        height: 1;
        margin-top: 1;
        color: $text-muted;
    }

    CommitCard .commit-author {
        width: 1fr;
    }

    CommitCard .commit-date {
        width: auto;
    }

    CommitCard.-merge {
        border-left: tall $warning;
    }
    """

    def __init__(self, commit: GitCommit, **kwargs) -> None:
        """Initialize the commit card.

        Args:
            commit: The commit data.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._commit = commit

    def compose(self) -> ComposeResult:
        """Create the card content."""
        with Horizontal(classes="commit-header"):
            yield Static(self._commit.short_hash, classes="commit-hash")
            yield Static(
                truncate_text(self._commit.message, 50),
                classes="commit-message",
            )

        with Horizontal(classes="commit-meta"):
            yield Static(self._commit.author, classes="commit-author")
            yield Static(format_date(self._commit.date), classes="commit-date")

    def on_mount(self) -> None:
        """Update classes on mount."""
        self.set_class(self._commit.is_merge, "-merge")


class ConfigPanel(Widget):
    """Configuration panel for changelog generation."""

    DEFAULT_CSS = """
    ConfigPanel {
        width: 40;
        height: 100%;
        background: $surface;
        border-right: solid $border;
        padding: 1;
    }

    ConfigPanel .config-section {
        margin-bottom: 2;
    }

    ConfigPanel .section-title {
        text-style: bold;
        margin-bottom: 1;
    }

    ConfigPanel .config-row {
        margin-bottom: 1;
    }

    ConfigPanel .config-label {
        margin-bottom: 0;
        color: $text-muted;
    }

    ConfigPanel Input {
        width: 100%;
    }

    ConfigPanel Select {
        width: 100%;
    }

    ConfigPanel .summary-box {
        padding: 1;
        background: $muted 50%;
        border: solid $border;
        margin-bottom: 2;
    }

    ConfigPanel .summary-count {
        text-style: bold;
    }

    ConfigPanel .action-buttons {
        layout: horizontal;
        height: 3;
        margin-top: 2;
    }

    ConfigPanel .action-buttons Button {
        width: 1fr;
        margin-right: 1;
    }

    ConfigPanel .action-buttons Button:last-of-type {
        margin-right: 0;
    }
    """

    class ConfigChanged(Message):
        """Message sent when config changes."""

        def __init__(self, config: ChangelogConfig) -> None:
            self.config = config
            super().__init__()

    class GenerateRequested(Message):
        """Message sent when generate is requested."""

        pass

    class BackRequested(Message):
        """Message sent when back is requested."""

        pass

    def __init__(
        self,
        config: ChangelogConfig,
        source_mode: ChangelogSourceMode = "tasks",
        selected_count: int = 0,
        is_generating: bool = False,
        can_generate: bool = True,
        **kwargs,
    ) -> None:
        """Initialize the config panel.

        Args:
            config: Current configuration.
            source_mode: Current source mode.
            selected_count: Number of selected items.
            is_generating: Whether generation is in progress.
            can_generate: Whether generate button is enabled.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._config = config
        self._source_mode = source_mode
        self._selected_count = selected_count
        self._is_generating = is_generating
        self._can_generate = can_generate

    def compose(self) -> ComposeResult:
        """Create the panel content."""
        # Summary
        item_type = "tasks" if self._source_mode == "tasks" else "commits"
        with Container(classes="summary-box"):
            yield Static(
                f"{self._selected_count} {item_type} selected",
                classes="summary-count",
            )

        # Version & Date
        with Container(classes="config-section"):
            yield Static("Version & Date", classes="section-title")

            with Container(classes="config-row"):
                yield Static("Version", classes="config-label")
                yield Input(
                    value=self._config.version,
                    placeholder="e.g., 1.0.0",
                    id="input-version",
                )

            with Container(classes="config-row"):
                yield Static("Date", classes="config-label")
                yield Input(
                    value=self._config.date or datetime.now().strftime("%Y-%m-%d"),
                    placeholder="YYYY-MM-DD",
                    id="input-date",
                )

        # Format Options
        with Container(classes="config-section"):
            yield Static("Format Options", classes="section-title")

            with Container(classes="config-row"):
                yield Static("Format", classes="config-label")
                yield Select(
                    [(v, k) for k, v in FORMAT_LABELS.items()],
                    value=self._config.format,
                    id="select-format",
                )

            with Container(classes="config-row"):
                yield Static("Audience", classes="config-label")
                yield Select(
                    [(v, k) for k, v in AUDIENCE_LABELS.items()],
                    value=self._config.audience,
                    id="select-audience",
                )

            with Container(classes="config-row"):
                yield Static("Emoji Level", classes="config-label")
                yield Select(
                    [(v, k) for k, v in EMOJI_LEVEL_LABELS.items()],
                    value=self._config.emoji_level,
                    id="select-emoji",
                )

        # Action buttons
        with Horizontal(classes="action-buttons"):
            yield Button("← Back", id="btn-back", variant="default")
            yield Button(
                "Generating..." if self._is_generating else "✨ Generate",
                id="btn-generate",
                variant="primary",
                disabled=not self._can_generate or self._is_generating,
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-back":
            self.post_message(self.BackRequested())
        elif event.button.id == "btn-generate":
            self.post_message(self.GenerateRequested())

    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle input changes."""
        if event.input.id == "input-version":
            self._config.version = event.value
            self.post_message(self.ConfigChanged(self._config))
        elif event.input.id == "input-date":
            self._config.date = event.value
            self.post_message(self.ConfigChanged(self._config))

    def on_select_changed(self, event: Select.Changed) -> None:
        """Handle select changes."""
        if event.select.id == "select-format" and event.value:
            self._config.format = str(event.value)  # type: ignore
            self.post_message(self.ConfigChanged(self._config))
        elif event.select.id == "select-audience" and event.value:
            self._config.audience = str(event.value)  # type: ignore
            self.post_message(self.ConfigChanged(self._config))
        elif event.select.id == "select-emoji" and event.value:
            self._config.emoji_level = str(event.value)  # type: ignore
            self.post_message(self.ConfigChanged(self._config))


class PreviewPanel(Widget):
    """Preview panel for generated changelog."""

    DEFAULT_CSS = """
    PreviewPanel {
        width: 1fr;
        height: 100%;
        padding: 1;
    }

    PreviewPanel .preview-header {
        layout: horizontal;
        height: 3;
        margin-bottom: 1;
    }

    PreviewPanel .preview-title {
        width: 1fr;
        text-style: bold;
        content-align: left middle;
    }

    PreviewPanel .preview-actions {
        layout: horizontal;
        width: auto;
    }

    PreviewPanel .preview-actions Button {
        margin-left: 1;
    }

    PreviewPanel TextArea {
        height: 1fr;
    }

    PreviewPanel .empty-preview {
        height: 1fr;
        content-align: center middle;
        color: $text-muted;
    }

    PreviewPanel .success-message {
        height: 1;
        background: $success 20%;
        color: $success;
        padding: 0 1;
        margin-top: 1;
    }
    """

    class SaveRequested(Message):
        """Message sent when save is requested."""

        pass

    class CopyRequested(Message):
        """Message sent when copy is requested."""

        pass

    class ContentChanged(Message):
        """Message sent when content is edited."""

        def __init__(self, content: str) -> None:
            self.content = content
            super().__init__()

    def __init__(
        self,
        content: str = "",
        save_success: bool = False,
        copy_success: bool = False,
        can_save: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the preview panel.

        Args:
            content: Generated changelog content.
            save_success: Whether save was successful.
            copy_success: Whether copy was successful.
            can_save: Whether save button is enabled.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._content = content
        self._save_success = save_success
        self._copy_success = copy_success
        self._can_save = can_save

    def compose(self) -> ComposeResult:
        """Create the panel content."""
        with Horizontal(classes="preview-header"):
            yield Static("📝 Preview", classes="preview-title")

            with Horizontal(classes="preview-actions"):
                yield Button(
                    "📋 Copy" if not self._copy_success else "✓ Copied!",
                    id="btn-copy",
                    variant="default",
                    disabled=not self._content,
                )
                yield Button(
                    "💾 Save" if not self._save_success else "✓ Saved!",
                    id="btn-save",
                    variant="primary",
                    disabled=not self._can_save,
                )

        if self._content:
            yield TextArea(
                self._content,
                id="textarea-preview",
                language="markdown",
            )
        else:
            yield Static(
                "Generate a changelog to see preview here",
                classes="empty-preview",
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-save":
            self.post_message(self.SaveRequested())
        elif event.button.id == "btn-copy":
            self.post_message(self.CopyRequested())

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        """Handle textarea changes."""
        if event.text_area.id == "textarea-preview":
            self.post_message(self.ContentChanged(event.text_area.text))


class SuccessPanel(Widget):
    """Success panel shown after changelog generation."""

    DEFAULT_CSS = """
    SuccessPanel {
        width: 100%;
        height: 100%;
        content-align: center middle;
        padding: 4;
    }

    SuccessPanel .success-container {
        width: 60;
        height: auto;
        padding: 3;
        background: $surface;
        border: solid $border;
        content-align: center middle;
    }

    SuccessPanel .success-icon {
        text-align: center;
        margin-bottom: 1;
    }

    SuccessPanel .success-title {
        text-align: center;
        text-style: bold;
        margin-bottom: 1;
    }

    SuccessPanel .success-description {
        text-align: center;
        color: $text-muted;
        margin-bottom: 2;
    }

    SuccessPanel .version-badge {
        text-align: center;
        padding: 1;
        background: $success 20%;
        color: $success;
        margin-bottom: 2;
    }

    SuccessPanel .action-buttons {
        layout: horizontal;
        height: 3;
        width: auto;
    }

    SuccessPanel .action-buttons Button {
        margin-right: 1;
    }
    """

    class DoneRequested(Message):
        """Message sent when done is requested."""

        pass

    class CreateReleaseRequested(Message):
        """Message sent when create release is requested."""

        pass

    class ArchiveTasksRequested(Message):
        """Message sent when archive tasks is requested."""

        pass

    def __init__(
        self,
        version: str = "",
        task_count: int = 0,
        **kwargs,
    ) -> None:
        """Initialize the success panel.

        Args:
            version: The generated version.
            task_count: Number of tasks included.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._version = version
        self._task_count = task_count

    def compose(self) -> ComposeResult:
        """Create the panel content."""
        with Container(classes="success-container"):
            yield Static("🎉", classes="success-icon")
            yield Static("Changelog Generated!", classes="success-title")
            yield Static(
                f"Successfully created changelog for version {self._version}\n"
                f"with {self._task_count} tasks included.",
                classes="success-description",
            )

            if self._version:
                yield Static(f"v{self._version}", classes="version-badge")

            with Horizontal(classes="action-buttons"):
                yield Button(
                    "📦 Create Release",
                    id="btn-release",
                    variant="default",
                )
                yield Button(
                    "📁 Archive Tasks",
                    id="btn-archive",
                    variant="default",
                )
                yield Button(
                    "✓ Done",
                    id="btn-done",
                    variant="primary",
                )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-done":
            self.post_message(self.DoneRequested())
        elif event.button.id == "btn-release":
            self.post_message(self.CreateReleaseRequested())
        elif event.button.id == "btn-archive":
            self.post_message(self.ArchiveTasksRequested())


class EmptyChangelogState(Widget):
    """Empty state shown when no project is selected."""

    DEFAULT_CSS = """
    EmptyChangelogState {
        width: 100%;
        height: 100%;
        content-align: center middle;
    }

    EmptyChangelogState .empty-container {
        width: 50;
        height: auto;
        padding: 3;
        background: $surface;
        border: solid $border;
        content-align: center middle;
    }

    EmptyChangelogState .empty-icon {
        text-align: center;
        color: $text-muted;
        margin-bottom: 1;
    }

    EmptyChangelogState .empty-title {
        text-align: center;
        text-style: bold;
        margin-bottom: 1;
    }

    EmptyChangelogState .empty-description {
        text-align: center;
        color: $text-muted;
    }
    """

    def compose(self) -> ComposeResult:
        """Create the empty state content."""
        with Container(classes="empty-container"):
            yield Static("📝", classes="empty-icon")
            yield Static("No Project Selected", classes="empty-title")
            yield Static(
                "Select a project from the sidebar\nto generate changelogs.",
                classes="empty-description",
            )


class ChangelogScreen(Screen):
    """Changelog generation screen.

    Provides a 3-step wizard for:
    - Selecting tasks or commits to include
    - Configuring changelog format and options
    - Generating and releasing the changelog

    Supports keyboard navigation:
    - Escape: Go back or exit
    - Enter: Continue/Generate
    - Tab: Navigate fields
    """

    BINDINGS = [
        Binding("escape", "back_or_exit", "Back/Exit", show=True),
        Binding("r", "refresh", "Refresh", show=True),
        Binding("a", "select_all", "Select All", show=False),
        Binding("d", "deselect_all", "Deselect All", show=False),
        Binding("enter", "continue_or_generate", "Continue", show=False),
    ]

    DEFAULT_CSS = """
    ChangelogScreen {
        layout: vertical;
        background: $background;
    }

    ChangelogScreen #changelog-header {
        height: 6;
        padding: 1;
        background: $surface;
        border-bottom: solid $border;
    }

    ChangelogScreen #changelog-header .header-top {
        layout: horizontal;
        height: 2;
    }

    ChangelogScreen #changelog-header .header-info {
        width: 1fr;
    }

    ChangelogScreen #changelog-header .header-title {
        text-style: bold;
    }

    ChangelogScreen #changelog-header .header-subtitle {
        color: $text-muted;
    }

    ChangelogScreen #changelog-header .header-actions {
        width: auto;
    }

    ChangelogScreen #changelog-content {
        height: 1fr;
    }

    ChangelogScreen #step1-content {
        layout: horizontal;
        height: 100%;
    }

    ChangelogScreen #source-panel {
        width: 35;
        height: 100%;
        background: $surface;
        border-right: solid $border;
        padding: 1;
    }

    ChangelogScreen #source-panel .panel-title {
        text-style: bold;
        margin-bottom: 1;
    }

    ChangelogScreen #items-panel {
        width: 1fr;
        height: 100%;
    }

    ChangelogScreen #items-panel .items-header {
        layout: horizontal;
        height: 3;
        padding: 1;
        background: $surface-darken-1;
        border-bottom: solid $border;
    }

    ChangelogScreen #items-panel .items-count {
        width: 1fr;
        content-align: left middle;
    }

    ChangelogScreen #items-panel .items-actions {
        layout: horizontal;
    }

    ChangelogScreen #items-panel .items-actions Button {
        margin-left: 1;
    }

    ChangelogScreen #items-panel .items-list {
        height: 1fr;
        padding: 1;
    }

    ChangelogScreen #items-panel .items-footer {
        layout: horizontal;
        height: 4;
        padding: 1;
        background: $surface;
        border-top: solid $border;
    }

    ChangelogScreen #items-panel .items-footer .spacer {
        width: 1fr;
    }

    ChangelogScreen #items-panel .items-footer .summary-badge {
        padding: 0 1;
        margin-right: 1;
        background: $primary 20%;
        color: $primary;
        content-align: center middle;
    }

    ChangelogScreen #step2-content {
        layout: horizontal;
        height: 100%;
    }

    ChangelogScreen .no-items {
        height: 100%;
        content-align: center middle;
        color: $text-muted;
    }

    ChangelogScreen .no-items .no-items-icon {
        text-align: center;
        margin-bottom: 1;
    }

    ChangelogScreen .no-items .no-items-text {
        text-align: center;
    }

    ChangelogScreen .status-hint {
        height: 1;
        padding: 0 1;
        background: $surface;
        color: $text-muted;
        text-align: center;
    }
    """

    # Reactive state
    step: WizardStep = reactive(1)
    source_mode: ChangelogSourceMode = reactive("tasks")
    selected_task_ids: List[str] = reactive([])
    is_generating: bool = reactive(False)
    generated_changelog: str = reactive("")
    save_success: bool = reactive(False)
    copy_success: bool = reactive(False)

    class RefreshRequested(Message):
        """Message sent when refresh is requested."""

        pass

    class GenerateRequested(Message):
        """Message sent when generate is requested."""

        def __init__(
            self,
            config: ChangelogConfig,
            source_mode: ChangelogSourceMode,
            selected_ids: List[str],
        ) -> None:
            self.config = config
            self.source_mode = source_mode
            self.selected_ids = selected_ids
            super().__init__()

    class SaveRequested(Message):
        """Message sent when save is requested."""

        def __init__(self, content: str) -> None:
            self.content = content
            super().__init__()

    class CopyRequested(Message):
        """Message sent when copy is requested."""

        def __init__(self, content: str) -> None:
            self.content = content
            super().__init__()

    class DoneRequested(Message):
        """Message sent when done is requested."""

        pass

    def __init__(
        self,
        project_id: Optional[str] = None,
        tasks: Optional[List[ChangelogTask]] = None,
        commits: Optional[List[GitCommit]] = None,
        branches: Optional[List[GitBranchInfo]] = None,
        tags: Optional[List[GitTagInfo]] = None,
        on_generate: Optional[Callable[[ChangelogConfig, ChangelogSourceMode, List[str]], None]] = None,
        on_save: Optional[Callable[[str], None]] = None,
        on_copy: Optional[Callable[[str], None]] = None,
        on_done: Optional[Callable[[], None]] = None,
        on_refresh: Optional[Callable[[], None]] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the changelog screen.

        Args:
            project_id: Current project ID.
            tasks: List of completed tasks.
            commits: List of git commits.
            branches: List of git branches.
            tags: List of git tags.
            on_generate: Callback for changelog generation.
            on_save: Callback for saving changelog.
            on_copy: Callback for copying changelog.
            on_done: Callback when done.
            on_refresh: Callback for refresh.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self._project_id = project_id
        self._tasks = tasks or []
        self._commits = commits or []
        self._branches = branches or []
        self._tags = tags or []
        self._on_generate = on_generate
        self._on_save = on_save
        self._on_copy = on_copy
        self._on_done = on_done
        self._on_refresh = on_refresh
        self._config = ChangelogConfig()
        self.selected_task_ids = []

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        if not self._project_id:
            yield EmptyChangelogState(id="empty-state")
            return

        # Header
        with Container(id="changelog-header"):
            with Horizontal(classes="header-top"):
                with Container(classes="header-info"):
                    yield Static("📝 Changelog Generator", classes="header-title")
                    yield Static(
                        STEP_DESCRIPTIONS.get(self.step, ""),
                        classes="header-subtitle",
                    )

                with Container(classes="header-actions"):
                    yield Button("🔄 Refresh", id="btn-refresh", variant="default")

            yield StepIndicator(current_step=self.step, id="step-indicator")

        # Content based on step
        with Container(id="changelog-content"):
            if self.step == 1:
                yield self._compose_step1()
            elif self.step == 2:
                yield self._compose_step2()
            else:
                yield SuccessPanel(
                    version=self._config.version,
                    task_count=len(self.selected_task_ids),
                    id="success-panel",
                )

        # Status hint
        hints = {
            1: "Tab Navigate | Space Toggle | a Select All | d Deselect | Enter Continue",
            2: "Tab Navigate | Enter Generate | Escape Back",
            3: "Enter Done | Escape Exit",
        }
        yield Static(hints.get(self.step, ""), classes="status-hint")

    def _compose_step1(self) -> Widget:
        """Compose step 1 content."""
        container = Container(id="step1-content")

        # Source selection panel
        source_panel = Container(id="source-panel")
        source_panel.compose_add_child(Static("Changelog Source", classes="panel-title"))

        for mode in ["tasks", "git-history", "branch-diff"]:
            count = len(self._tasks) if mode == "tasks" else 0
            source_panel.compose_add_child(
                SourceModeCard(
                    mode=mode,  # type: ignore
                    is_selected=(mode == self.source_mode),
                    count=count,
                    id=f"source-{mode}",
                )
            )
        container.compose_add_child(source_panel)

        # Items panel
        items_panel = Container(id="items-panel")

        # Items header
        items_header = Container(classes="items-header")
        if self.source_mode == "tasks":
            selected = len(self.selected_task_ids)
            total = len(self._tasks)
            items_header.compose_add_child(
                Static(f"{selected} of {total} tasks selected", classes="items-count")
            )
        else:
            items_header.compose_add_child(
                Static(f"{len(self._commits)} commits", classes="items-count")
            )

        actions = Horizontal(classes="items-actions")
        actions.compose_add_child(
            Button("Select All", id="btn-select-all", variant="default")
        )
        actions.compose_add_child(
            Button("Clear", id="btn-deselect-all", variant="default")
        )
        items_header.compose_add_child(actions)
        items_panel.compose_add_child(items_header)

        # Items list
        items_list = VerticalScroll(classes="items-list")
        if self.source_mode == "tasks":
            if self._tasks:
                for task in self._tasks:
                    items_list.compose_add_child(
                        TaskCard(
                            task=task,
                            is_selected=task.id in self.selected_task_ids,
                            id=f"task-{task.id}",
                        )
                    )
            else:
                no_items = Container(classes="no-items")
                no_items.compose_add_child(Static("📋", classes="no-items-icon"))
                no_items.compose_add_child(
                    Static(
                        "No completed tasks.\nMark tasks as Done in the\nKanban board to include them.",
                        classes="no-items-text",
                    )
                )
                items_list.compose_add_child(no_items)
        else:
            if self._commits:
                for commit in self._commits:
                    items_list.compose_add_child(
                        CommitCard(commit=commit, id=f"commit-{commit.short_hash}")
                    )
            else:
                no_items = Container(classes="no-items")
                no_items.compose_add_child(Static("📜", classes="no-items-icon"))
                no_items.compose_add_child(
                    Static(
                        "No commits found.\nConfigure git history options\nand click Load Commits.",
                        classes="no-items-text",
                    )
                )
                items_list.compose_add_child(no_items)

        items_panel.compose_add_child(items_list)

        # Items footer
        items_footer = Horizontal(classes="items-footer")
        items_footer.compose_add_child(Static("", classes="spacer"))

        can_continue = (
            len(self.selected_task_ids) > 0
            if self.source_mode == "tasks"
            else len(self._commits) > 0
        )

        if can_continue:
            count = (
                len(self.selected_task_ids)
                if self.source_mode == "tasks"
                else len(self._commits)
            )
            item_type = "task" if self.source_mode == "tasks" else "commit"
            plural = "s" if count != 1 else ""
            items_footer.compose_add_child(
                Static(f"{count} {item_type}{plural}", classes="summary-badge")
            )

        items_footer.compose_add_child(
            Button(
                "Continue →",
                id="btn-continue",
                variant="primary",
                disabled=not can_continue,
            )
        )
        items_panel.compose_add_child(items_footer)

        container.compose_add_child(items_panel)
        return container

    def _compose_step2(self) -> Widget:
        """Compose step 2 content."""
        container = Container(id="step2-content")

        selected_count = (
            len(self.selected_task_ids)
            if self.source_mode == "tasks"
            else len(self._commits)
        )

        container.compose_add_child(
            ConfigPanel(
                config=self._config,
                source_mode=self.source_mode,
                selected_count=selected_count,
                is_generating=self.is_generating,
                can_generate=not self.is_generating and selected_count > 0,
                id="config-panel",
            )
        )

        container.compose_add_child(
            PreviewPanel(
                content=self.generated_changelog,
                save_success=self.save_success,
                copy_success=self.copy_success,
                can_save=bool(self.generated_changelog),
                id="preview-panel",
            )
        )

        return container

    # ========================================
    # Actions
    # ========================================

    def action_back_or_exit(self) -> None:
        """Go back or exit."""
        if self.step > 1:
            self.step -= 1  # type: ignore
            self.refresh(recompose=True)
        else:
            self.app.pop_screen()

    def action_refresh(self) -> None:
        """Refresh data."""
        if self._on_refresh:
            self._on_refresh()
        self.post_message(self.RefreshRequested())
        self.notify("Refreshing...")

    def action_select_all(self) -> None:
        """Select all tasks."""
        if self.source_mode == "tasks":
            self.selected_task_ids = [t.id for t in self._tasks]
            self.refresh(recompose=True)

    def action_deselect_all(self) -> None:
        """Deselect all tasks."""
        self.selected_task_ids = []
        self.refresh(recompose=True)

    def action_continue_or_generate(self) -> None:
        """Continue to next step or generate."""
        if self.step == 1:
            can_continue = (
                len(self.selected_task_ids) > 0
                if self.source_mode == "tasks"
                else len(self._commits) > 0
            )
            if can_continue:
                self.step = 2
                self.refresh(recompose=True)
        elif self.step == 2:
            self._handle_generate()

    # ========================================
    # Event Handlers
    # ========================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-refresh":
            self.action_refresh()
        elif event.button.id == "btn-select-all":
            self.action_select_all()
        elif event.button.id == "btn-deselect-all":
            self.action_deselect_all()
        elif event.button.id == "btn-continue":
            self.step = 2
            self.refresh(recompose=True)

    def on_source_mode_card_selected(self, event: SourceModeCard.Selected) -> None:
        """Handle source mode selection."""
        self.source_mode = event.mode
        self.selected_task_ids = []
        self.refresh(recompose=True)

    def on_task_card_toggled(self, event: TaskCard.Toggled) -> None:
        """Handle task toggle."""
        if event.selected:
            if event.task_id not in self.selected_task_ids:
                self.selected_task_ids = [*self.selected_task_ids, event.task_id]
        else:
            self.selected_task_ids = [
                tid for tid in self.selected_task_ids if tid != event.task_id
            ]
        self.refresh(recompose=True)

    def on_config_panel_config_changed(self, event: ConfigPanel.ConfigChanged) -> None:
        """Handle config change."""
        self._config = event.config

    def on_config_panel_generate_requested(
        self, event: ConfigPanel.GenerateRequested
    ) -> None:
        """Handle generate request."""
        self._handle_generate()

    def on_config_panel_back_requested(self, event: ConfigPanel.BackRequested) -> None:
        """Handle back request."""
        self.step = 1
        self.refresh(recompose=True)

    def on_preview_panel_save_requested(self, event: PreviewPanel.SaveRequested) -> None:
        """Handle save request."""
        if self._on_save:
            self._on_save(self.generated_changelog)
        self.save_success = True
        self.post_message(self.SaveRequested(self.generated_changelog))
        self.notify("Changelog saved!")

    def on_preview_panel_copy_requested(self, event: PreviewPanel.CopyRequested) -> None:
        """Handle copy request."""
        if self._on_copy:
            self._on_copy(self.generated_changelog)
        self.copy_success = True
        self.post_message(self.CopyRequested(self.generated_changelog))
        self.notify("Changelog copied to clipboard!")

    def on_preview_panel_content_changed(
        self, event: PreviewPanel.ContentChanged
    ) -> None:
        """Handle content edit."""
        self.generated_changelog = event.content

    def on_success_panel_done_requested(
        self, event: SuccessPanel.DoneRequested
    ) -> None:
        """Handle done request."""
        if self._on_done:
            self._on_done()
        self.post_message(self.DoneRequested())
        self.app.pop_screen()

    def on_success_panel_create_release_requested(
        self, event: SuccessPanel.CreateReleaseRequested
    ) -> None:
        """Handle create release request."""
        self.notify("Creating GitHub release...")

    def on_success_panel_archive_tasks_requested(
        self, event: SuccessPanel.ArchiveTasksRequested
    ) -> None:
        """Handle archive tasks request."""
        self.notify("Archiving tasks...")

    # ========================================
    # Internal Methods
    # ========================================

    def _handle_generate(self) -> None:
        """Handle changelog generation."""
        if self.is_generating:
            return

        self.is_generating = True
        self.refresh(recompose=True)

        if self._on_generate:
            self._on_generate(
                self._config,
                self.source_mode,
                self.selected_task_ids,
            )
        self.post_message(
            self.GenerateRequested(
                self._config,
                self.source_mode,
                self.selected_task_ids,
            )
        )

        # Simulate generation completion (in real usage, this would be async)
        self.is_generating = False
        self.generated_changelog = f"""# Changelog

## [{self._config.version or '0.0.0'}] - {self._config.date or datetime.now().strftime('%Y-%m-%d')}

### Added
- New feature implementation
- Enhanced user experience

### Changed
- Updated dependencies
- Improved performance

### Fixed
- Bug fixes and stability improvements

---
Generated with Auto Claude
"""
        self.refresh(recompose=True)

    # ========================================
    # Public API
    # ========================================

    def set_tasks(self, tasks: List[ChangelogTask]) -> None:
        """Set the available tasks.

        Args:
            tasks: List of completed tasks.
        """
        self._tasks = tasks
        self.refresh(recompose=True)

    def set_commits(self, commits: List[GitCommit]) -> None:
        """Set the available commits.

        Args:
            commits: List of git commits.
        """
        self._commits = commits
        self.refresh(recompose=True)

    def set_branches(self, branches: List[GitBranchInfo]) -> None:
        """Set available branches.

        Args:
            branches: List of git branches.
        """
        self._branches = branches

    def set_tags(self, tags: List[GitTagInfo]) -> None:
        """Set available tags.

        Args:
            tags: List of git tags.
        """
        self._tags = tags

    def set_generated_changelog(self, content: str) -> None:
        """Set the generated changelog content.

        Args:
            content: Generated changelog markdown.
        """
        self.generated_changelog = content
        self.is_generating = False
        self.refresh(recompose=True)

    def set_generating(self, is_generating: bool) -> None:
        """Set generation state.

        Args:
            is_generating: Whether generation is in progress.
        """
        self.is_generating = is_generating
        self.refresh(recompose=True)

    def go_to_step(self, step: WizardStep) -> None:
        """Navigate to a specific step.

        Args:
            step: The step to navigate to.
        """
        self.step = step
        self.refresh(recompose=True)

    def complete_generation(self) -> None:
        """Mark generation as complete and go to step 3."""
        self.is_generating = False
        self.step = 3
        self.refresh(recompose=True)
