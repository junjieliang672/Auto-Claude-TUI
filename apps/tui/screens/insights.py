"""
Insights Screen - AI-powered codebase Q&A and analytics.

This screen provides an AI chat interface matching the React Insights.tsx component:
- Chat interface for asking questions about the codebase
- Chat history sidebar with session management
- Message bubbles for user and assistant messages
- Tool usage indicators (Read, Glob, Grep)
- Suggested task cards with conversion to tasks
- Model selection for AI responses
- Streaming content support

Equivalent to: apps/frontend/src/renderer/components/Insights.tsx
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
    Input,
    Label,
    OptionList,
    Select,
    Static,
)
from textual.widgets.option_list import Option


# Type aliases matching React frontend types
ChatRole = Literal["user", "assistant"]
StatusPhase = Literal["idle", "thinking", "streaming", "error"]
ModelType = Literal["sonnet", "opus", "haiku"]

# Tool types for display
TOOL_ICONS: Dict[str, str] = {
    "Read": "📄",
    "Glob": "📁",
    "Grep": "🔍",
}

TOOL_LABELS: Dict[str, str] = {
    "Read": "Reading file",
    "Glob": "Searching files",
    "Grep": "Searching code",
}

TOOL_COLORS: Dict[str, str] = {
    "Read": "info",
    "Glob": "warning",
    "Grep": "success",
}

# Model options
AVAILABLE_MODELS: List[tuple[str, str]] = [
    ("sonnet", "Claude Sonnet"),
    ("opus", "Claude Opus"),
    ("haiku", "Claude Haiku"),
]

# Starter suggestions for empty state
STARTER_SUGGESTIONS: List[str] = [
    "What is the architecture of this project?",
    "Suggest improvements for code quality",
    "What features could I add next?",
    "Are there any security concerns?",
]


@dataclass
class ToolUsage:
    """Record of a tool being used during a response."""

    name: str
    input: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class SuggestedTask:
    """A task suggestion from the AI."""

    title: str
    description: str
    metadata: Optional[Dict[str, str]] = None


@dataclass
class InsightsChatMessage:
    """A single message in the chat."""

    id: str
    role: ChatRole
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    tools_used: List[ToolUsage] = field(default_factory=list)
    suggested_task: Optional[SuggestedTask] = None


@dataclass
class InsightsModelConfig:
    """Model configuration for insights chat."""

    model: ModelType = "sonnet"
    max_tokens: int = 4096


@dataclass
class InsightsSession:
    """A chat session with history."""

    id: str
    title: str
    messages: List[InsightsChatMessage] = field(default_factory=list)
    model_config: InsightsModelConfig = field(default_factory=InsightsModelConfig)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class InsightsStatus:
    """Current status of the insights chat."""

    phase: StatusPhase = "idle"
    error: Optional[str] = None


def truncate_text(text: str, max_length: int = 60) -> str:
    """Truncate text with ellipsis if too long."""
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


def format_timestamp(dt: datetime) -> str:
    """Format a timestamp for display."""
    now = datetime.now()
    diff = now - dt

    if diff.days > 7:
        return dt.strftime("%b %d")
    elif diff.days > 0:
        return f"{diff.days}d ago"
    elif diff.seconds >= 3600:
        hours = diff.seconds // 3600
        return f"{hours}h ago"
    elif diff.seconds >= 60:
        mins = diff.seconds // 60
        return f"{mins}m ago"
    else:
        return "Just now"


class ChatHistorySidebar(Widget):
    """Sidebar showing chat session history."""

    DEFAULT_CSS = """
    ChatHistorySidebar {
        width: 30;
        height: 100%;
        background: $surface;
        border-right: solid $border;
    }

    ChatHistorySidebar .sidebar-header {
        height: 4;
        padding: 1;
        background: $surface-darken-1;
        border-bottom: solid $border;
    }

    ChatHistorySidebar .sidebar-header .header-title {
        text-style: bold;
    }

    ChatHistorySidebar .sidebar-header Button {
        width: 100%;
        margin-top: 1;
    }

    ChatHistorySidebar .session-list {
        height: 1fr;
    }

    ChatHistorySidebar .loading-indicator {
        padding: 2;
        text-align: center;
        color: $text-muted;
    }
    """

    class SessionSelected(Message):
        """Message sent when a session is selected."""

        def __init__(self, session_id: str) -> None:
            self.session_id = session_id
            super().__init__()

    class NewSessionRequested(Message):
        """Message sent when new session is requested."""

        pass

    class DeleteSessionRequested(Message):
        """Message sent when session deletion is requested."""

        def __init__(self, session_id: str) -> None:
            self.session_id = session_id
            super().__init__()

    def __init__(
        self,
        sessions: List[InsightsSession],
        current_session_id: Optional[str] = None,
        is_loading: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the chat history sidebar.

        Args:
            sessions: List of chat sessions.
            current_session_id: Currently selected session ID.
            is_loading: Whether sessions are loading.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._sessions = sessions
        self._current_session_id = current_session_id
        self._is_loading = is_loading

    def compose(self) -> ComposeResult:
        """Create the sidebar content."""
        with Container(classes="sidebar-header"):
            yield Static("💬 Chat History", classes="header-title")
            yield Button("+ New Chat", id="btn-new-session", variant="primary")

        if self._is_loading:
            yield Static("Loading sessions...", classes="loading-indicator")
        elif self._sessions:
            options = []
            for session in self._sessions:
                title = truncate_text(session.title, 25)
                time_str = format_timestamp(session.updated_at)
                options.append(
                    Option(f"{title}\n  {time_str}", id=session.id)
                )
            yield OptionList(*options, id="session-list", classes="session-list")
        else:
            yield Static("No chat history", classes="loading-indicator")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-new-session":
            self.post_message(self.NewSessionRequested())

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        """Handle session selection."""
        session_id = str(event.option.id) if event.option.id else ""
        if session_id:
            self.post_message(self.SessionSelected(session_id))


class ToolIndicator(Static):
    """Indicator showing a tool being used."""

    DEFAULT_CSS = """
    ToolIndicator {
        padding: 0 1;
        height: 1;
        margin-top: 1;
    }

    ToolIndicator.-read {
        background: $info 20%;
        color: $info;
    }

    ToolIndicator.-glob {
        background: $warning 20%;
        color: $warning;
    }

    ToolIndicator.-grep {
        background: $success 20%;
        color: $success;
    }
    """

    def __init__(self, name: str, input_text: Optional[str] = None, **kwargs) -> None:
        """Initialize the tool indicator.

        Args:
            name: The tool name.
            input_text: Optional input text to display.
            **kwargs: Additional arguments.
        """
        icon = TOOL_ICONS.get(name, "⚙️")
        label = TOOL_LABELS.get(name, name)
        display_text = f"{icon} {label}"
        if input_text:
            display_text += f" - {truncate_text(input_text, 30)}"
        super().__init__(display_text, **kwargs)
        css_class = name.lower()
        self.add_class(f"-{css_class}")


class ToolUsageHistory(Widget):
    """Expandable history of tools used in a message."""

    DEFAULT_CSS = """
    ToolUsageHistory {
        height: auto;
        margin-top: 1;
    }

    ToolUsageHistory .toggle-button {
        width: auto;
        height: 1;
        min-width: 0;
        padding: 0;
        background: transparent;
        border: none;
    }

    ToolUsageHistory .tool-summary {
        layout: horizontal;
        height: 1;
    }

    ToolUsageHistory .tool-count {
        margin-right: 1;
    }

    ToolUsageHistory .tool-details {
        padding: 1;
        margin-top: 1;
        background: $surface-darken-1;
        border: solid $border;
    }

    ToolUsageHistory .tool-row {
        height: 1;
        layout: horizontal;
    }

    ToolUsageHistory .tool-icon {
        width: 3;
    }

    ToolUsageHistory .tool-name {
        width: 8;
        text-style: bold;
    }

    ToolUsageHistory .tool-input {
        width: 1fr;
        color: $text-muted;
    }
    """

    is_expanded: bool = reactive(False)

    def __init__(self, tools: List[ToolUsage], **kwargs) -> None:
        """Initialize the tool usage history.

        Args:
            tools: List of tools used.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._tools = tools

    def compose(self) -> ComposeResult:
        """Create the tool history content."""
        if not self._tools:
            return

        # Count tools by type
        tool_counts: Dict[str, int] = {}
        for tool in self._tools:
            tool_counts[tool.name] = tool_counts.get(tool.name, 0) + 1

        # Summary line
        with Horizontal(classes="tool-summary"):
            for name, count in tool_counts.items():
                icon = TOOL_ICONS.get(name, "⚙️")
                yield Static(f"{icon}{count}", classes="tool-count")
            total = len(self._tools)
            arrow = "▼" if self.is_expanded else "▶"
            yield Button(
                f"{total} tool{'s' if total != 1 else ''} used {arrow}",
                id="btn-toggle",
                classes="toggle-button",
            )

        # Details (if expanded)
        if self.is_expanded:
            with Container(classes="tool-details"):
                for tool in self._tools:
                    icon = TOOL_ICONS.get(tool.name, "⚙️")
                    with Horizontal(classes="tool-row"):
                        yield Static(icon, classes="tool-icon")
                        yield Static(tool.name, classes="tool-name")
                        if tool.input:
                            yield Static(
                                truncate_text(tool.input, 40),
                                classes="tool-input",
                            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle toggle button press."""
        if event.button.id == "btn-toggle":
            self.is_expanded = not self.is_expanded
            self.refresh(recompose=True)


class SuggestedTaskCard(Widget):
    """Card showing a suggested task from the AI."""

    DEFAULT_CSS = """
    SuggestedTaskCard {
        width: 100%;
        height: auto;
        padding: 1;
        margin-top: 1;
        background: $primary 10%;
        border: solid $primary 50%;
    }

    SuggestedTaskCard .card-header {
        height: 1;
        layout: horizontal;
        margin-bottom: 1;
    }

    SuggestedTaskCard .card-icon {
        width: 3;
        color: $primary;
    }

    SuggestedTaskCard .card-label {
        width: 1fr;
        color: $primary;
        text-style: bold;
    }

    SuggestedTaskCard .task-title {
        text-style: bold;
        margin-bottom: 1;
    }

    SuggestedTaskCard .task-description {
        color: $text-muted;
        margin-bottom: 1;
    }

    SuggestedTaskCard .task-badges {
        layout: horizontal;
        height: 1;
        margin-bottom: 1;
    }

    SuggestedTaskCard .badge {
        padding: 0 1;
        margin-right: 1;
        background: $muted;
    }

    SuggestedTaskCard Button {
        width: auto;
    }
    """

    class CreateTaskRequested(Message):
        """Message sent when create task is requested."""

        def __init__(self, message_id: str) -> None:
            self.message_id = message_id
            super().__init__()

    def __init__(
        self,
        message_id: str,
        task: SuggestedTask,
        is_creating: bool = False,
        task_created: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the suggested task card.

        Args:
            message_id: The message ID containing this suggestion.
            task: The suggested task.
            is_creating: Whether task is being created.
            task_created: Whether task was already created.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._message_id = message_id
        self._task = task
        self._is_creating = is_creating
        self._task_created = task_created

    def compose(self) -> ComposeResult:
        """Create the card content."""
        with Horizontal(classes="card-header"):
            yield Static("✨", classes="card-icon")
            yield Static("Suggested Task", classes="card-label")

        yield Static(self._task.title, classes="task-title")
        yield Static(
            truncate_text(self._task.description, 100),
            classes="task-description",
        )

        if self._task.metadata:
            with Horizontal(classes="task-badges"):
                if "category" in self._task.metadata:
                    yield Static(self._task.metadata["category"], classes="badge")
                if "complexity" in self._task.metadata:
                    yield Static(self._task.metadata["complexity"], classes="badge")

        if self._task_created:
            yield Button("✓ Task Created", id="btn-create", variant="success", disabled=True)
        elif self._is_creating:
            yield Button("Creating...", id="btn-create", variant="primary", disabled=True)
        else:
            yield Button("+ Create Task", id="btn-create", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press."""
        if event.button.id == "btn-create" and not self._task_created:
            self.post_message(self.CreateTaskRequested(self._message_id))


class MessageBubble(Widget):
    """Chat message bubble for user or assistant."""

    DEFAULT_CSS = """
    MessageBubble {
        width: 100%;
        height: auto;
        padding: 1;
        margin-bottom: 1;
    }

    MessageBubble .message-header {
        height: 1;
        layout: horizontal;
        margin-bottom: 1;
    }

    MessageBubble .avatar {
        width: 3;
        height: 1;
        text-align: center;
    }

    MessageBubble .avatar.-user {
        background: $muted;
        color: $text-muted;
    }

    MessageBubble .avatar.-assistant {
        background: $primary 20%;
        color: $primary;
    }

    MessageBubble .sender-name {
        width: 1fr;
        margin-left: 1;
        text-style: bold;
    }

    MessageBubble .message-content {
        padding-left: 4;
        color: $text;
    }
    """

    class CreateTaskRequested(Message):
        """Message sent when create task is requested from a message."""

        def __init__(self, message_id: str) -> None:
            self.message_id = message_id
            super().__init__()

    def __init__(
        self,
        message: InsightsChatMessage,
        is_creating_task: bool = False,
        task_created: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the message bubble.

        Args:
            message: The chat message.
            is_creating_task: Whether task is being created.
            task_created: Whether task was created.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._message = message
        self._is_creating_task = is_creating_task
        self._task_created = task_created

    def compose(self) -> ComposeResult:
        """Create the bubble content."""
        is_user = self._message.role == "user"

        with Horizontal(classes="message-header"):
            avatar_class = "-user" if is_user else "-assistant"
            avatar_icon = "👤" if is_user else "🤖"
            yield Static(avatar_icon, classes=f"avatar {avatar_class}")
            sender = "You" if is_user else "Assistant"
            yield Static(sender, classes="sender-name")

        yield Static(self._message.content, classes="message-content")

        # Tool usage history for assistant messages
        if not is_user and self._message.tools_used:
            yield ToolUsageHistory(self._message.tools_used)

        # Suggested task card
        if self._message.suggested_task:
            yield SuggestedTaskCard(
                message_id=self._message.id,
                task=self._message.suggested_task,
                is_creating=self._is_creating_task,
                task_created=self._task_created,
            )

    def on_suggested_task_card_create_task_requested(
        self, event: SuggestedTaskCard.CreateTaskRequested
    ) -> None:
        """Handle create task request from card."""
        self.post_message(self.CreateTaskRequested(event.message_id))


class EmptyInsightsState(Widget):
    """Empty state shown when no messages exist."""

    DEFAULT_CSS = """
    EmptyInsightsState {
        width: 100%;
        height: 100%;
        content-align: center middle;
        padding: 4;
    }

    EmptyInsightsState .empty-container {
        width: 60;
        height: auto;
        padding: 2;
        background: $surface;
        border: solid $border;
        content-align: center middle;
    }

    EmptyInsightsState .empty-icon {
        text-align: center;
        margin-bottom: 1;
    }

    EmptyInsightsState .empty-title {
        text-align: center;
        text-style: bold;
        margin-bottom: 1;
    }

    EmptyInsightsState .empty-description {
        text-align: center;
        color: $text-muted;
        margin-bottom: 2;
    }

    EmptyInsightsState .suggestions {
        width: 100%;
        height: auto;
    }

    EmptyInsightsState .suggestions Button {
        width: 100%;
        margin-bottom: 1;
    }
    """

    class SuggestionSelected(Message):
        """Message sent when a suggestion is selected."""

        def __init__(self, suggestion: str) -> None:
            self.suggestion = suggestion
            super().__init__()

    def compose(self) -> ComposeResult:
        """Create the empty state content."""
        with Container(classes="empty-container"):
            yield Static("💬", classes="empty-icon")
            yield Static("Start a Conversation", classes="empty-title")
            yield Static(
                "Ask questions about your codebase, get suggestions\nfor improvements, or discuss features.",
                classes="empty-description",
            )

            with Container(classes="suggestions"):
                for suggestion in STARTER_SUGGESTIONS:
                    yield Button(
                        truncate_text(suggestion, 50),
                        id=f"btn-{hash(suggestion)}",
                        variant="default",
                        name=suggestion,
                    )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle suggestion button press."""
        if event.button.name:
            self.post_message(self.SuggestionSelected(event.button.name))


class ModelSelector(Widget):
    """Dropdown for selecting AI model."""

    DEFAULT_CSS = """
    ModelSelector {
        width: auto;
        height: auto;
        layout: horizontal;
    }

    ModelSelector .model-label {
        width: auto;
        padding-right: 1;
        content-align: right middle;
        color: $text-muted;
    }

    ModelSelector Select {
        width: 20;
    }
    """

    class ModelChanged(Message):
        """Message sent when model is changed."""

        def __init__(self, model: ModelType) -> None:
            self.model = model
            super().__init__()

    def __init__(
        self,
        current_config: Optional[InsightsModelConfig] = None,
        disabled: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the model selector.

        Args:
            current_config: Current model configuration.
            disabled: Whether selector is disabled.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._config = current_config or InsightsModelConfig()
        self._disabled = disabled

    def compose(self) -> ComposeResult:
        """Create the selector content."""
        yield Static("Model:", classes="model-label")
        yield Select(
            AVAILABLE_MODELS,
            value=self._config.model,
            id="select-model",
            disabled=self._disabled,
        )

    def on_select_changed(self, event: Select.Changed) -> None:
        """Handle model change."""
        if event.select.id == "select-model" and event.value:
            self.post_message(self.ModelChanged(str(event.value)))  # type: ignore


class InsightsScreen(Container):
    """AI Insights screen for codebase Q&A.

    NOTE: Changed from Screen to Container so it can be mounted in the main
    content area without capturing keyboard events. Screen classes are designed
    for modal overlays (push_screen), not for embedded view switching.

    Provides an AI chat interface for:
    - Asking questions about the codebase
    - Getting suggestions and improvements
    - Creating tasks from AI suggestions
    - Viewing chat history

    Supports keyboard navigation:
    - Enter: Send message
    - Ctrl+N: New chat
    - Ctrl+L: Clear input
    - Escape: Close detail/sidebar
    """

    # TEMPORARILY DISABLED: These bindings were preventing app-level navigation
    # shortcuts from working. Need to investigate proper binding priority.
    # BINDINGS = [
    #     Binding("ctrl+n", "new_session", "New Chat", show=True),
    #     Binding("ctrl+l", "clear_input", "Clear Input", show=False),
    #     Binding("escape", "toggle_sidebar", "Toggle Sidebar", show=True),
    #     Binding("ctrl+m", "toggle_model", "Switch Model", show=False),
    # ]

    DEFAULT_CSS = """
    InsightsScreen {
        layout: horizontal;
        background: $background;
    }

    InsightsScreen #insights-main {
        width: 1fr;
        height: 100%;
        layout: vertical;
    }

    InsightsScreen #insights-header {
        height: 4;
        padding: 1;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    InsightsScreen #insights-header .header-info {
        width: 1fr;
        layout: horizontal;
    }

    InsightsScreen #insights-header .header-icon {
        width: 4;
        height: 2;
        background: $primary 20%;
        content-align: center middle;
        margin-right: 1;
    }

    InsightsScreen #insights-header .header-text {
        width: 1fr;
    }

    InsightsScreen #insights-header .header-title {
        text-style: bold;
    }

    InsightsScreen #insights-header .header-subtitle {
        color: $text-muted;
    }

    InsightsScreen #insights-header .header-actions {
        width: auto;
        layout: horizontal;
    }

    InsightsScreen #insights-header Button {
        margin-left: 1;
    }

    InsightsScreen #messages-area {
        height: 1fr;
        padding: 1;
    }

    InsightsScreen #input-area {
        height: auto;
        min-height: 5;
        padding: 1;
        background: $surface;
        border-top: solid $border;
    }

    InsightsScreen #input-area .input-row {
        layout: horizontal;
        height: 3;
    }

    InsightsScreen #input-area Input {
        width: 1fr;
    }

    InsightsScreen #input-area #btn-send {
        width: 10;
        margin-left: 1;
    }

    InsightsScreen #input-area .input-hint {
        height: 1;
        color: $text-muted;
        margin-top: 1;
    }

    InsightsScreen .thinking-indicator {
        padding: 1;
        layout: horizontal;
    }

    InsightsScreen .thinking-icon {
        width: 4;
    }

    InsightsScreen .thinking-text {
        color: $text-muted;
    }

    InsightsScreen .error-message {
        padding: 1;
        background: $error 20%;
        border: solid $error;
        color: $error;
    }

    InsightsScreen .streaming-bubble {
        padding: 1;
        margin-bottom: 1;
    }

    InsightsScreen .streaming-bubble .message-header {
        height: 1;
        layout: horizontal;
        margin-bottom: 1;
    }

    InsightsScreen .streaming-bubble .avatar {
        width: 3;
        background: $primary 20%;
        color: $primary;
        text-align: center;
    }

    InsightsScreen .streaming-bubble .sender-name {
        margin-left: 1;
        text-style: bold;
    }

    InsightsScreen .streaming-bubble .streaming-content {
        padding-left: 4;
    }
    """

    # Reactive state
    show_sidebar: bool = reactive(True)
    input_value: str = reactive("")

    class MessageSent(Message):
        """Message sent when user sends a chat message."""

        def __init__(self, content: str) -> None:
            self.content = content
            super().__init__()

    class SessionChanged(Message):
        """Message sent when session changes."""

        def __init__(self, session_id: str) -> None:
            self.session_id = session_id
            super().__init__()

    class TaskCreated(Message):
        """Message sent when a task is created from suggestion."""

        def __init__(self, message_id: str) -> None:
            self.message_id = message_id
            super().__init__()

    class ModelConfigChanged(Message):
        """Message sent when model config changes."""

        def __init__(self, config: InsightsModelConfig) -> None:
            self.config = config
            super().__init__()

    def __init__(
        self,
        session: Optional[InsightsSession] = None,
        sessions: Optional[List[InsightsSession]] = None,
        status: Optional[InsightsStatus] = None,
        streaming_content: Optional[str] = None,
        current_tool: Optional[ToolUsage] = None,
        on_send: Optional[Callable[[str], None]] = None,
        on_new_session: Optional[Callable[[], None]] = None,
        on_switch_session: Optional[Callable[[str], None]] = None,
        on_delete_session: Optional[Callable[[str], None]] = None,
        on_create_task: Optional[Callable[[InsightsChatMessage], None]] = None,
        on_model_change: Optional[Callable[[InsightsModelConfig], None]] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the insights screen.

        Args:
            session: Current chat session.
            sessions: All available sessions.
            status: Current status.
            streaming_content: Content being streamed.
            current_tool: Tool currently being used.
            on_send: Callback when message is sent.
            on_new_session: Callback for new session.
            on_switch_session: Callback for session switch.
            on_delete_session: Callback for session deletion.
            on_create_task: Callback for task creation.
            on_model_change: Callback for model change.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self._session = session
        self._sessions = sessions or []
        self._status = status or InsightsStatus()
        self._streaming_content = streaming_content
        self._current_tool = current_tool
        self._on_send = on_send
        self._on_new_session = on_new_session
        self._on_switch_session = on_switch_session
        self._on_delete_session = on_delete_session
        self._on_create_task = on_create_task
        self._on_model_change = on_model_change
        self._creating_task_id: Optional[str] = None
        self._created_task_ids: set[str] = set()

    @property
    def messages(self) -> List[InsightsChatMessage]:
        """Get messages from current session."""
        return self._session.messages if self._session else []

    @property
    def is_loading(self) -> bool:
        """Check if AI is processing."""
        return self._status.phase in ("thinking", "streaming")

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        # Sidebar
        if self.show_sidebar:
            yield ChatHistorySidebar(
                sessions=self._sessions,
                current_session_id=self._session.id if self._session else None,
                id="sidebar",
            )

        # Main content
        with Container(id="insights-main"):
            # Header
            with Container(id="insights-header"):
                with Container(classes="header-info"):
                    yield Static("✨", classes="header-icon")
                    with Container(classes="header-text"):
                        yield Static("Insights", classes="header-title")
                        yield Static(
                            "Ask questions about your codebase",
                            classes="header-subtitle",
                        )

                with Horizontal(classes="header-actions"):
                    yield ModelSelector(
                        current_config=self._session.model_config if self._session else None,
                        disabled=self.is_loading,
                        id="model-selector",
                    )
                    yield Button(
                        "Toggle Sidebar",
                        id="btn-toggle-sidebar",
                        variant="default",
                    )
                    yield Button("+ New Chat", id="btn-new-chat", variant="primary")

            # Messages area
            with VerticalScroll(id="messages-area"):
                if not self.messages and not self._streaming_content:
                    yield EmptyInsightsState(id="empty-state")
                else:
                    for message in self.messages:
                        yield MessageBubble(
                            message=message,
                            is_creating_task=self._creating_task_id == message.id,
                            task_created=message.id in self._created_task_ids,
                            id=f"msg-{message.id}",
                        )

                    # Streaming content
                    if self._streaming_content or self._current_tool:
                        with Container(classes="streaming-bubble"):
                            with Horizontal(classes="message-header"):
                                yield Static("🤖", classes="avatar")
                                yield Static("Assistant", classes="sender-name")
                            if self._streaming_content:
                                yield Static(
                                    self._streaming_content,
                                    classes="streaming-content",
                                )
                            if self._current_tool:
                                yield ToolIndicator(
                                    self._current_tool.name,
                                    self._current_tool.input,
                                )

                    # Thinking indicator
                    if (
                        self._status.phase == "thinking"
                        and not self._streaming_content
                        and not self._current_tool
                    ):
                        with Container(classes="thinking-indicator"):
                            yield Static("🤖", classes="thinking-icon")
                            yield Static("Thinking...", classes="thinking-text")

                    # Error message
                    if self._status.phase == "error" and self._status.error:
                        yield Static(
                            f"⚠️ {self._status.error}",
                            classes="error-message",
                        )

            # Input area
            with Container(id="input-area"):
                with Horizontal(classes="input-row"):
                    yield Input(
                        placeholder="Ask about your codebase...",
                        id="input-message",
                        disabled=self.is_loading,
                    )
                    yield Button(
                        "Send" if not self.is_loading else "...",
                        id="btn-send",
                        variant="primary",
                        disabled=self.is_loading,
                    )
                yield Static(
                    "Press Enter to send",
                    classes="input-hint",
                )

    def on_mount(self) -> None:
        """Handle mount event."""
        # NOTE: Don't auto-focus input - it captures keyboard events
        # and prevents app-level navigation shortcuts from working!
        # Users can click on the input if they want to use it.
        pass

    def on_key(self, event) -> None:
        """Handle key events - pass through navigation keys to app."""
        # App-level navigation shortcuts that should NOT be consumed
        navigation_keys = ['k', 'a', 'n', 'd', 'i', 'l', 'c', 'w', 'g', 'm', 's', 'q']

        if event.key in navigation_keys:
            # Don't consume the event - let it bubble up to the app
            event.prevent_default = False
            event.stop = False
            # Don't call event.prevent() or event.stop()
            return

        # All other keys are handled normally by child widgets

    # ========================================
    # Actions
    # ========================================

    def action_new_session(self) -> None:
        """Create a new chat session."""
        if self._on_new_session:
            self._on_new_session()
        self._created_task_ids.clear()
        self.notify("Starting new chat...")

    def action_clear_input(self) -> None:
        """Clear the input field."""
        try:
            input_widget = self.query_one("#input-message", Input)
            input_widget.value = ""
        except Exception:
            pass

    def action_toggle_sidebar(self) -> None:
        """Toggle the sidebar visibility."""
        self.show_sidebar = not self.show_sidebar
        self.refresh(recompose=True)

    def action_toggle_model(self) -> None:
        """Cycle through available models."""
        if not self._session:
            return

        models: List[ModelType] = ["sonnet", "opus", "haiku"]
        current = self._session.model_config.model
        try:
            idx = models.index(current)
            next_model = models[(idx + 1) % len(models)]
        except ValueError:
            next_model = "sonnet"

        self._session.model_config.model = next_model
        if self._on_model_change:
            self._on_model_change(self._session.model_config)
        self.notify(f"Model: {next_model}")

    def _send_message(self) -> None:
        """Send the current input message."""
        try:
            input_widget = self.query_one("#input-message", Input)
            message = input_widget.value.strip()
            if not message or self.is_loading:
                return

            input_widget.value = ""
            if self._on_send:
                self._on_send(message)
            self.post_message(self.MessageSent(message))
        except Exception:
            pass

    # ========================================
    # Event Handlers
    # ========================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-send":
            self._send_message()
        elif event.button.id == "btn-new-chat":
            self.action_new_session()
        elif event.button.id == "btn-toggle-sidebar":
            self.action_toggle_sidebar()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle input submission (Enter key)."""
        if event.input.id == "input-message":
            self._send_message()

    def on_chat_history_sidebar_session_selected(
        self, event: ChatHistorySidebar.SessionSelected
    ) -> None:
        """Handle session selection from sidebar."""
        if self._on_switch_session:
            self._on_switch_session(event.session_id)
        self._created_task_ids.clear()
        self.post_message(self.SessionChanged(event.session_id))

    def on_chat_history_sidebar_new_session_requested(
        self, event: ChatHistorySidebar.NewSessionRequested
    ) -> None:
        """Handle new session request from sidebar."""
        self.action_new_session()

    def on_empty_insights_state_suggestion_selected(
        self, event: EmptyInsightsState.SuggestionSelected
    ) -> None:
        """Handle suggestion selection from empty state."""
        try:
            input_widget = self.query_one("#input-message", Input)
            input_widget.value = event.suggestion
            input_widget.focus()
        except Exception:
            pass

    def on_message_bubble_create_task_requested(
        self, event: MessageBubble.CreateTaskRequested
    ) -> None:
        """Handle task creation request from message."""
        message = next(
            (m for m in self.messages if m.id == event.message_id),
            None,
        )
        if message and message.suggested_task:
            self._creating_task_id = event.message_id
            if self._on_create_task:
                self._on_create_task(message)
            self._creating_task_id = None
            self._created_task_ids.add(event.message_id)
            self.post_message(self.TaskCreated(event.message_id))
            self.notify(f"Task created: {truncate_text(message.suggested_task.title, 30)}")

    def on_model_selector_model_changed(
        self, event: ModelSelector.ModelChanged
    ) -> None:
        """Handle model change from selector."""
        if self._session:
            self._session.model_config.model = event.model  # type: ignore
            if self._on_model_change:
                self._on_model_change(self._session.model_config)
            self.post_message(self.ModelConfigChanged(self._session.model_config))
            self.notify(f"Model changed to: {event.model}")

    # ========================================
    # Public API
    # ========================================

    def set_session(self, session: InsightsSession) -> None:
        """Set the current session.

        Args:
            session: The session to set.
        """
        self._session = session
        self._created_task_ids.clear()
        self.refresh(recompose=True)

    def set_sessions(self, sessions: List[InsightsSession]) -> None:
        """Set the list of sessions.

        Args:
            sessions: List of sessions.
        """
        self._sessions = sessions
        self.refresh(recompose=True)

    def set_status(self, status: InsightsStatus) -> None:
        """Set the current status.

        Args:
            status: The status to set.
        """
        self._status = status
        self.refresh(recompose=True)

    def set_streaming_content(self, content: Optional[str]) -> None:
        """Set streaming content.

        Args:
            content: The streaming content or None.
        """
        self._streaming_content = content
        self.refresh(recompose=True)

    def set_current_tool(self, tool: Optional[ToolUsage]) -> None:
        """Set the current tool being used.

        Args:
            tool: The tool being used or None.
        """
        self._current_tool = tool
        self.refresh(recompose=True)

    def add_message(self, message: InsightsChatMessage) -> None:
        """Add a message to the current session.

        Args:
            message: The message to add.
        """
        if self._session:
            self._session.messages.append(message)
            self.refresh(recompose=True)
