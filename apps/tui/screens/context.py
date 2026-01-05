"""
Context Screen - Project context and memory management.

This screen provides project context viewing and memory management with tabs:
- Project Index: AI-discovered project structure and configuration
- Memories: Graph memory browser with search and filtering

Equivalent to: apps/frontend/src/renderer/components/context/Context.tsx
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Literal, Optional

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
    Static,
    TabbedContent,
    TabPane,
)


# Type aliases
FilterCategory = Literal["all", "pr", "sessions", "codebase", "patterns", "gotchas"]
ServiceType = Literal[
    "backend", "frontend", "worker", "scraper", "library", "proxy", "mobile", "desktop", "unknown"
]

# Service type icons
SERVICE_TYPE_ICONS: Dict[str, str] = {
    "backend": "🖥️",
    "frontend": "🌐",
    "worker": "⚙️",
    "scraper": "📜",
    "library": "📦",
    "proxy": "🔀",
    "mobile": "📱",
    "desktop": "🖥️",
    "unknown": "📄",
}

# Memory type icons
MEMORY_TYPE_ICONS: Dict[str, str] = {
    "session_insight": "💡",
    "codebase_discovery": "📁",
    "codebase_map": "🗺️",
    "pattern": "⚡",
    "gotcha": "⚠️",
    "task_outcome": "🎯",
    "qa_result": "✅",
    "historical_context": "📚",
    "pr_review": "🔄",
    "pr_finding": "🐛",
    "pr_pattern": "✨",
    "pr_gotcha": "⚠️",
}

# Memory type labels
MEMORY_TYPE_LABELS: Dict[str, str] = {
    "session_insight": "Session Insight",
    "codebase_discovery": "Codebase Discovery",
    "codebase_map": "Codebase Map",
    "pattern": "Pattern",
    "gotcha": "Gotcha",
    "task_outcome": "Task Outcome",
    "qa_result": "QA Result",
    "historical_context": "Historical Context",
    "pr_review": "PR Review",
    "pr_finding": "PR Finding",
    "pr_pattern": "PR Pattern",
    "pr_gotcha": "PR Gotcha",
}

# Filter categories
MEMORY_FILTER_CATEGORIES: Dict[str, Dict[str, Any]] = {
    "all": {"label": "All", "icon": "📋", "types": []},
    "pr": {"label": "PR Reviews", "icon": "🔄", "types": ["pr_review", "pr_finding", "pr_pattern", "pr_gotcha"]},
    "sessions": {"label": "Sessions", "icon": "💡", "types": ["session_insight", "task_outcome", "qa_result", "historical_context"]},
    "codebase": {"label": "Codebase", "icon": "📁", "types": ["codebase_discovery", "codebase_map"]},
    "patterns": {"label": "Patterns", "icon": "✨", "types": ["pattern", "pr_pattern"]},
    "gotchas": {"label": "Gotchas", "icon": "⚠️", "types": ["gotcha", "pr_gotcha"]},
}


@dataclass
class ServiceInfo:
    """Information about a project service."""

    type: str = "unknown"
    path: Optional[str] = None
    language: Optional[str] = None
    framework: Optional[str] = None
    package_manager: Optional[str] = None
    build_tool: Optional[str] = None
    entry_point: Optional[str] = None
    testing: Optional[str] = None
    orm: Optional[str] = None
    default_port: Optional[int] = None
    styling: Optional[str] = None
    state_management: Optional[str] = None
    apple_frameworks: List[str] = field(default_factory=list)
    spm_dependencies: List[str] = field(default_factory=list)
    key_directories: Dict[str, Any] = field(default_factory=dict)
    environment: Dict[str, Any] = field(default_factory=dict)
    api: Dict[str, Any] = field(default_factory=dict)
    database: Dict[str, Any] = field(default_factory=dict)
    services: Dict[str, Any] = field(default_factory=dict)
    monitoring: Dict[str, Any] = field(default_factory=dict)
    dependencies: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Infrastructure:
    """Project infrastructure configuration."""

    docker_compose: Optional[str] = None
    ci: Optional[str] = None
    deployment: Optional[str] = None
    docker_services: List[str] = field(default_factory=list)


@dataclass
class Conventions:
    """Project conventions and tooling."""

    python_linting: Optional[str] = None
    js_linting: Optional[str] = None
    formatting: Optional[str] = None
    git_hooks: Optional[str] = None
    typescript: bool = False


@dataclass
class ProjectIndex:
    """Project structure index."""

    project_type: str = "unknown"
    project_root: str = ""
    services: Dict[str, ServiceInfo] = field(default_factory=dict)
    infrastructure: Infrastructure = field(default_factory=Infrastructure)
    conventions: Conventions = field(default_factory=Conventions)


@dataclass
class GraphitiMemoryStatus:
    """Memory system status."""

    available: bool = False
    database: Optional[str] = None
    db_path: Optional[str] = None
    reason: Optional[str] = None


@dataclass
class MemoryEpisode:
    """A memory episode from the graph database."""

    id: str
    type: str
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    session_number: Optional[int] = None


@dataclass
class SearchResult:
    """A search result from memory."""

    type: str
    content: str
    score: float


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


def get_memory_category(memory: MemoryEpisode) -> FilterCategory:
    """Get the filter category for a memory."""
    # Check for PR-related types
    if memory.type in ["pr_review", "pr_finding", "pr_pattern", "pr_gotcha"]:
        return "pr"
    if memory.type in ["session_insight", "task_outcome", "qa_result", "historical_context"]:
        return "sessions"
    if memory.type in ["codebase_discovery", "codebase_map"]:
        return "codebase"
    if memory.type in ["pattern", "pr_pattern"]:
        return "patterns"
    if memory.type in ["gotcha", "pr_gotcha"]:
        return "gotchas"
    return "sessions"  # default


class InfoItem(Static):
    """A label-value info item."""

    DEFAULT_CSS = """
    InfoItem {
        layout: horizontal;
        height: 1;
        width: 100%;
    }

    InfoItem .info-label {
        width: 15;
        color: $text-muted;
    }

    InfoItem .info-value {
        width: 1fr;
        text-style: bold;
    }
    """

    def __init__(self, label: str, value: str, **kwargs) -> None:
        """Initialize the info item."""
        super().__init__(**kwargs)
        self._label = label
        self._value = value

    def compose(self) -> ComposeResult:
        """Compose the info item."""
        yield Static(f"{self._label}:", classes="info-label")
        yield Static(truncate_text(self._value, 40), classes="info-value")


class ServiceCard(Widget):
    """Card showing service information."""

    DEFAULT_CSS = """
    ServiceCard {
        width: 100%;
        height: auto;
        min-height: 5;
        padding: 1;
        margin-bottom: 1;
        background: $surface;
        border: solid $border;
    }

    ServiceCard .service-header {
        layout: horizontal;
        height: 1;
        margin-bottom: 1;
    }

    ServiceCard .service-icon {
        width: 3;
    }

    ServiceCard .service-name {
        width: 1fr;
        text-style: bold;
    }

    ServiceCard .service-type {
        width: auto;
        padding: 0 1;
        background: $primary 20%;
        color: $primary;
    }

    ServiceCard .service-path {
        height: 1;
        color: $text-muted;
        margin-bottom: 1;
    }

    ServiceCard .service-badges {
        layout: horizontal;
        height: 1;
    }

    ServiceCard .badge {
        padding: 0 1;
        margin-right: 1;
        background: $muted;
    }

    ServiceCard .service-details {
        height: auto;
        margin-top: 1;
    }

    ServiceCard .detail-row {
        layout: horizontal;
        height: 1;
    }

    ServiceCard .detail-icon {
        width: 3;
    }

    ServiceCard .detail-text {
        width: 1fr;
        color: $text-muted;
    }
    """

    def __init__(self, name: str, service: ServiceInfo, **kwargs) -> None:
        """Initialize the service card."""
        super().__init__(**kwargs)
        self._name = name
        self._service = service

    def compose(self) -> ComposeResult:
        """Compose the service card."""
        icon = SERVICE_TYPE_ICONS.get(self._service.type, "📄")

        with Horizontal(classes="service-header"):
            yield Static(icon, classes="service-icon")
            yield Static(self._name, classes="service-name")
            yield Static(self._service.type.upper(), classes="service-type")

        if self._service.path:
            yield Static(self._service.path, classes="service-path")

        # Badges for language, framework, etc.
        with Horizontal(classes="service-badges"):
            if self._service.language:
                yield Static(self._service.language, classes="badge")
            if self._service.framework:
                yield Static(self._service.framework, classes="badge")
            if self._service.package_manager:
                yield Static(self._service.package_manager, classes="badge")

        # Additional details
        with Container(classes="service-details"):
            if self._service.entry_point:
                with Horizontal(classes="detail-row"):
                    yield Static("📄", classes="detail-icon")
                    yield Static(f"Entry: {self._service.entry_point}", classes="detail-text")
            if self._service.testing:
                with Horizontal(classes="detail-row"):
                    yield Static("✅", classes="detail-icon")
                    yield Static(f"Testing: {self._service.testing}", classes="detail-text")
            if self._service.default_port:
                with Horizontal(classes="detail-row"):
                    yield Static("🌐", classes="detail-icon")
                    yield Static(f"Port: {self._service.default_port}", classes="detail-text")


class MemoryCard(Widget):
    """Card showing a memory episode."""

    DEFAULT_CSS = """
    MemoryCard {
        width: 100%;
        height: auto;
        min-height: 4;
        padding: 1;
        margin-bottom: 1;
        background: $surface;
        border: solid $border;
    }

    MemoryCard:hover {
        border: solid $primary;
    }

    MemoryCard .memory-header {
        layout: horizontal;
        height: 1;
        margin-bottom: 1;
    }

    MemoryCard .memory-icon {
        width: 3;
    }

    MemoryCard .memory-type {
        width: auto;
        padding: 0 1;
        background: $primary 20%;
        color: $primary;
    }

    MemoryCard .memory-session {
        width: auto;
        margin-left: 1;
        color: $text;
        text-style: bold;
    }

    MemoryCard .memory-time {
        width: 1fr;
        text-align: right;
        color: $text-muted;
    }

    MemoryCard .memory-content {
        height: auto;
        max-height: 5;
        color: $text-muted;
    }

    MemoryCard .memory-expand {
        layout: horizontal;
        height: 1;
        margin-top: 1;
    }

    MemoryCard .memory-expand Button {
        width: auto;
        height: 1;
        min-width: 0;
        padding: 0;
        background: transparent;
        border: none;
        color: $primary;
    }
    """

    is_expanded: bool = reactive(False)

    class ExpandToggled(Message):
        """Message sent when expand is toggled."""

        def __init__(self, memory_id: str, expanded: bool) -> None:
            self.memory_id = memory_id
            self.expanded = expanded
            super().__init__()

    def __init__(self, memory: MemoryEpisode, **kwargs) -> None:
        """Initialize the memory card."""
        super().__init__(**kwargs)
        self._memory = memory

    def compose(self) -> ComposeResult:
        """Compose the memory card."""
        icon = MEMORY_TYPE_ICONS.get(self._memory.type, "📝")
        type_label = MEMORY_TYPE_LABELS.get(self._memory.type, self._memory.type.replace("_", " "))

        with Horizontal(classes="memory-header"):
            yield Static(icon, classes="memory-icon")
            yield Static(type_label, classes="memory-type")
            if self._memory.session_number:
                yield Static(f"Session #{self._memory.session_number}", classes="memory-session")
            yield Static(format_timestamp(self._memory.timestamp), classes="memory-time")

        # Content preview or full content
        content = self._memory.content
        if not self.is_expanded and len(content) > 200:
            content = truncate_text(content, 200)

        yield Static(content, classes="memory-content")

        # Expand button if content is long
        if len(self._memory.content) > 200:
            with Horizontal(classes="memory-expand"):
                label = "▼ Collapse" if self.is_expanded else "▶ Expand"
                yield Button(label, id="btn-expand", variant="default")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle expand button press."""
        if event.button.id == "btn-expand":
            self.is_expanded = not self.is_expanded
            self.post_message(self.ExpandToggled(self._memory.id, self.is_expanded))
            self.refresh(recompose=True)


class FilterPill(Button):
    """Filter pill button for memory categories."""

    DEFAULT_CSS = """
    FilterPill {
        width: auto;
        height: 1;
        min-width: 10;
        padding: 0 1;
        margin-right: 1;
        background: $muted;
        border: none;
    }

    FilterPill.-active {
        background: $primary;
        color: $background;
    }

    FilterPill.-disabled {
        opacity: 0.5;
    }
    """

    def __init__(
        self,
        category: str,
        label: str,
        icon: str,
        count: int,
        is_active: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the filter pill."""
        display_label = f"{icon} {label}"
        if count > 0:
            display_label += f" ({count})"
        super().__init__(display_label, **kwargs)
        self._category = category
        self._count = count
        if is_active:
            self.add_class("-active")
        if count == 0 and category != "all":
            self.add_class("-disabled")
            self.disabled = True

    @property
    def category(self) -> str:
        """Get the category."""
        return self._category


class MemoryStatusCard(Widget):
    """Card showing memory system status."""

    DEFAULT_CSS = """
    MemoryStatusCard {
        width: 100%;
        height: auto;
        padding: 1;
        background: $surface;
        border: solid $border;
        margin-bottom: 1;
    }

    MemoryStatusCard .status-header {
        layout: horizontal;
        height: 1;
        margin-bottom: 1;
    }

    MemoryStatusCard .status-icon {
        width: 3;
    }

    MemoryStatusCard .status-title {
        width: 1fr;
        text-style: bold;
    }

    MemoryStatusCard .status-badge {
        width: auto;
        padding: 0 1;
    }

    MemoryStatusCard .status-badge.-connected {
        background: $success 20%;
        color: $success;
    }

    MemoryStatusCard .status-badge.-disconnected {
        background: $error 20%;
        color: $error;
    }

    MemoryStatusCard .status-info {
        height: auto;
    }

    MemoryStatusCard .stats-grid {
        layout: grid;
        grid-size: 3;
        grid-gutter: 1;
        height: auto;
        margin-top: 1;
        padding-top: 1;
        border-top: solid $border;
    }

    MemoryStatusCard .stat-item {
        height: 3;
        padding: 1;
        background: $surface-darken-1;
        text-align: center;
    }

    MemoryStatusCard .stat-count {
        text-style: bold;
    }

    MemoryStatusCard .stat-label {
        color: $text-muted;
    }
    """

    def __init__(
        self,
        status: Optional[GraphitiMemoryStatus] = None,
        counts: Optional[Dict[str, int]] = None,
        **kwargs,
    ) -> None:
        """Initialize the memory status card."""
        super().__init__(**kwargs)
        self._status = status
        self._counts = counts or {}

    def compose(self) -> ComposeResult:
        """Compose the status card."""
        with Horizontal(classes="status-header"):
            yield Static("🗄️", classes="status-icon")
            yield Static("Graph Memory Status", classes="status-title")
            if self._status and self._status.available:
                yield Static("✓ Connected", classes="status-badge -connected")
            else:
                yield Static("✗ Not Available", classes="status-badge -disconnected")

        with Container(classes="status-info"):
            if self._status and self._status.available:
                if self._status.database:
                    yield InfoItem("Database", self._status.database)
                if self._status.db_path:
                    yield InfoItem("Path", self._status.db_path)
            else:
                reason = self._status.reason if self._status else "Graphiti memory is not configured"
                yield Static(reason, classes="status-reason")

        # Stats grid if we have counts
        if self._counts and self._counts.get("all", 0) > 0:
            with Container(classes="stats-grid"):
                yield Container(
                    Static(str(self._counts.get("all", 0)), classes="stat-count"),
                    Static("Total", classes="stat-label"),
                    classes="stat-item",
                )
                yield Container(
                    Static(str(self._counts.get("pr", 0)), classes="stat-count"),
                    Static("PR Reviews", classes="stat-label"),
                    classes="stat-item",
                )
                yield Container(
                    Static(str(self._counts.get("sessions", 0)), classes="stat-count"),
                    Static("Sessions", classes="stat-label"),
                    classes="stat-item",
                )


class EmptyProjectIndexState(Widget):
    """Empty state when no project index exists."""

    DEFAULT_CSS = """
    EmptyProjectIndexState {
        width: 100%;
        height: 100%;
        content-align: center middle;
        padding: 4;
    }

    EmptyProjectIndexState .empty-container {
        width: 50;
        height: auto;
        padding: 2;
        background: $surface;
        border: solid $border;
        content-align: center middle;
    }

    EmptyProjectIndexState .empty-icon {
        text-align: center;
        margin-bottom: 1;
    }

    EmptyProjectIndexState .empty-title {
        text-align: center;
        text-style: bold;
        margin-bottom: 1;
    }

    EmptyProjectIndexState .empty-description {
        text-align: center;
        color: $text-muted;
        margin-bottom: 2;
    }

    EmptyProjectIndexState Button {
        width: 100%;
    }
    """

    class RefreshRequested(Message):
        """Message sent when refresh is requested."""

        pass

    def compose(self) -> ComposeResult:
        """Compose the empty state."""
        with Container(classes="empty-container"):
            yield Static("📁", classes="empty-icon")
            yield Static("No Project Index Found", classes="empty-title")
            yield Static(
                "Click the Refresh button to analyze\nyour project structure and create an index.",
                classes="empty-description",
            )
            yield Button("🔄 Analyze Project", id="btn-analyze", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press."""
        if event.button.id == "btn-analyze":
            self.post_message(self.RefreshRequested())


class EmptyMemoriesState(Widget):
    """Empty state when no memories exist."""

    DEFAULT_CSS = """
    EmptyMemoriesState {
        width: 100%;
        height: auto;
        content-align: center middle;
        padding: 4;
    }

    EmptyMemoriesState .empty-container {
        width: 50;
        height: auto;
        padding: 2;
        background: $surface;
        border: solid $border;
        content-align: center middle;
    }

    EmptyMemoriesState .empty-icon {
        text-align: center;
        margin-bottom: 1;
    }

    EmptyMemoriesState .empty-title {
        text-align: center;
        text-style: bold;
        margin-bottom: 1;
    }

    EmptyMemoriesState .empty-description {
        text-align: center;
        color: $text-muted;
    }
    """

    def compose(self) -> ComposeResult:
        """Compose the empty state."""
        with Container(classes="empty-container"):
            yield Static("🧠", classes="empty-icon")
            yield Static("No Memories Found", classes="empty-title")
            yield Static(
                "Memories are created during AI agent\nsessions and PR reviews.",
                classes="empty-description",
            )


class ProjectIndexTab(Container):
    """Tab content for project index."""

    DEFAULT_CSS = """
    ProjectIndexTab {
        width: 100%;
        height: 100%;
        padding: 1;
    }

    ProjectIndexTab .tab-header {
        layout: horizontal;
        height: 3;
        padding: 1;
        margin-bottom: 1;
    }

    ProjectIndexTab .header-info {
        width: 1fr;
    }

    ProjectIndexTab .header-title {
        text-style: bold;
    }

    ProjectIndexTab .header-subtitle {
        color: $text-muted;
    }

    ProjectIndexTab .header-actions {
        width: auto;
    }

    ProjectIndexTab .section-title {
        height: 2;
        text-style: bold;
        color: $primary;
        border-bottom: solid $border;
        margin-top: 1;
        margin-bottom: 1;
    }

    ProjectIndexTab .overview-card {
        width: 100%;
        height: auto;
        padding: 1;
        background: $surface;
        border: solid $border;
        margin-bottom: 1;
    }

    ProjectIndexTab .overview-badges {
        layout: horizontal;
        height: 1;
        margin-bottom: 1;
    }

    ProjectIndexTab .badge {
        padding: 0 1;
        margin-right: 1;
        background: $muted;
    }

    ProjectIndexTab .project-path {
        color: $text-muted;
    }

    ProjectIndexTab .services-grid {
        height: auto;
    }

    ProjectIndexTab .error-message {
        padding: 1;
        background: $error 20%;
        border: solid $error;
        color: $error;
        margin-bottom: 1;
    }

    ProjectIndexTab .loading-indicator {
        width: 100%;
        height: 10;
        content-align: center middle;
        color: $text-muted;
    }
    """

    class RefreshRequested(Message):
        """Message sent when refresh is requested."""

        pass

    def __init__(
        self,
        project_index: Optional[ProjectIndex] = None,
        is_loading: bool = False,
        error: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize the project index tab."""
        super().__init__(**kwargs)
        self._project_index = project_index
        self._is_loading = is_loading
        self._error = error

    def compose(self) -> ComposeResult:
        """Compose the project index tab."""
        # Header
        with Container(classes="tab-header"):
            with Container(classes="header-info"):
                yield Static("Project Structure", classes="header-title")
                yield Static(
                    "AI-discovered knowledge about your codebase",
                    classes="header-subtitle",
                )
            with Container(classes="header-actions"):
                yield Button(
                    "🔄 Refresh",
                    id="btn-refresh",
                    variant="primary",
                    disabled=self._is_loading,
                )

        # Error state
        if self._error:
            yield Static(f"⚠️ {self._error}", classes="error-message")

        # Loading state
        if self._is_loading and not self._project_index:
            yield Static("🔄 Loading project index...", classes="loading-indicator")
            return

        # Empty state
        if not self._project_index:
            yield EmptyProjectIndexState()
            return

        # Project index content
        with VerticalScroll():
            # Overview card
            with Container(classes="overview-card"):
                with Horizontal(classes="overview-badges"):
                    yield Static(
                        self._project_index.project_type.upper(),
                        classes="badge",
                    )
                    service_count = len(self._project_index.services)
                    if service_count > 0:
                        yield Static(
                            f"{service_count} service{'s' if service_count != 1 else ''}",
                            classes="badge",
                        )
                yield Static(
                    self._project_index.project_root,
                    classes="project-path",
                )

            # Services section
            if self._project_index.services:
                yield Static("🔧 Services", classes="section-title")
                with Container(classes="services-grid"):
                    for name, service in self._project_index.services.items():
                        yield ServiceCard(name, service)

            # Infrastructure section
            infra = self._project_index.infrastructure
            if infra.docker_compose or infra.ci or infra.deployment or infra.docker_services:
                yield Static("🏗️ Infrastructure", classes="section-title")
                with Container(classes="overview-card"):
                    if infra.docker_compose:
                        yield InfoItem("Docker Compose", infra.docker_compose)
                    if infra.ci:
                        yield InfoItem("CI/CD", infra.ci)
                    if infra.deployment:
                        yield InfoItem("Deployment", infra.deployment)
                    if infra.docker_services:
                        yield InfoItem("Docker Services", ", ".join(infra.docker_services))

            # Conventions section
            conv = self._project_index.conventions
            if conv.python_linting or conv.js_linting or conv.formatting or conv.git_hooks or conv.typescript:
                yield Static("📏 Conventions", classes="section-title")
                with Container(classes="overview-card"):
                    if conv.python_linting:
                        yield InfoItem("Python Linting", conv.python_linting)
                    if conv.js_linting:
                        yield InfoItem("JS Linting", conv.js_linting)
                    if conv.formatting:
                        yield InfoItem("Formatting", conv.formatting)
                    if conv.git_hooks:
                        yield InfoItem("Git Hooks", conv.git_hooks)
                    if conv.typescript:
                        yield InfoItem("TypeScript", "Enabled")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press."""
        if event.button.id == "btn-refresh":
            self.post_message(self.RefreshRequested())

    def on_empty_project_index_state_refresh_requested(
        self, event: EmptyProjectIndexState.RefreshRequested
    ) -> None:
        """Handle refresh from empty state."""
        self.post_message(self.RefreshRequested())


class MemoriesTab(Container):
    """Tab content for memories."""

    DEFAULT_CSS = """
    MemoriesTab {
        width: 100%;
        height: 100%;
        padding: 1;
    }

    MemoriesTab .search-section {
        height: auto;
        margin-bottom: 1;
    }

    MemoriesTab .search-title {
        text-style: bold;
        color: $text-muted;
        margin-bottom: 1;
    }

    MemoriesTab .search-row {
        layout: horizontal;
        height: 3;
    }

    MemoriesTab .search-row Input {
        width: 1fr;
    }

    MemoriesTab .search-row Button {
        width: 10;
        margin-left: 1;
    }

    MemoriesTab .search-results {
        height: auto;
        margin-top: 1;
    }

    MemoriesTab .search-result {
        padding: 1;
        margin-bottom: 1;
        background: $surface;
        border: solid $border;
    }

    MemoriesTab .result-header {
        layout: horizontal;
        height: 1;
        margin-bottom: 1;
    }

    MemoriesTab .result-type {
        width: auto;
        padding: 0 1;
        background: $muted;
    }

    MemoriesTab .result-score {
        width: 1fr;
        text-align: right;
        color: $text-muted;
    }

    MemoriesTab .result-content {
        color: $text-muted;
    }

    MemoriesTab .browser-section {
        height: auto;
        margin-top: 1;
    }

    MemoriesTab .browser-header {
        layout: horizontal;
        height: 1;
        margin-bottom: 1;
    }

    MemoriesTab .browser-title {
        width: 1fr;
        text-style: bold;
        color: $text-muted;
    }

    MemoriesTab .browser-count {
        width: auto;
        color: $text-muted;
    }

    MemoriesTab .filter-pills {
        layout: horizontal;
        height: 2;
        margin-bottom: 1;
    }

    MemoriesTab .memory-list {
        height: auto;
    }

    MemoriesTab .loading-indicator {
        width: 100%;
        height: 10;
        content-align: center middle;
        color: $text-muted;
    }
    """

    active_filter: FilterCategory = reactive("all")

    class SearchRequested(Message):
        """Message sent when search is requested."""

        def __init__(self, query: str) -> None:
            self.query = query
            super().__init__()

    class FilterChanged(Message):
        """Message sent when filter changes."""

        def __init__(self, category: FilterCategory) -> None:
            self.category = category
            super().__init__()

    def __init__(
        self,
        memory_status: Optional[GraphitiMemoryStatus] = None,
        memories: Optional[List[MemoryEpisode]] = None,
        is_loading: bool = False,
        search_results: Optional[List[SearchResult]] = None,
        search_loading: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the memories tab."""
        super().__init__(**kwargs)
        self._memory_status = memory_status
        self._memories = memories or []
        self._is_loading = is_loading
        self._search_results = search_results or []
        self._search_loading = search_loading

    @property
    def memory_counts(self) -> Dict[str, int]:
        """Calculate memory counts by category."""
        counts: Dict[str, int] = {
            "all": len(self._memories),
            "pr": 0,
            "sessions": 0,
            "codebase": 0,
            "patterns": 0,
            "gotchas": 0,
        }
        for memory in self._memories:
            category = get_memory_category(memory)
            counts[category] += 1
        return counts

    @property
    def filtered_memories(self) -> List[MemoryEpisode]:
        """Get memories filtered by active category."""
        if self.active_filter == "all":
            return self._memories
        return [m for m in self._memories if get_memory_category(m) == self.active_filter]

    def compose(self) -> ComposeResult:
        """Compose the memories tab."""
        with VerticalScroll():
            # Memory status card
            yield MemoryStatusCard(
                status=self._memory_status,
                counts=self.memory_counts,
            )

            # Search section
            with Container(classes="search-section"):
                yield Static("SEARCH MEMORIES", classes="search-title")
                with Horizontal(classes="search-row"):
                    yield Input(
                        placeholder="Search for patterns, insights, gotchas...",
                        id="input-search",
                    )
                    yield Button(
                        "🔍" if not self._search_loading else "...",
                        id="btn-search",
                        variant="primary",
                        disabled=self._search_loading,
                    )

            # Search results
            if self._search_results:
                with Container(classes="search-results"):
                    yield Static(f"{len(self._search_results)} result(s) found")
                    for result in self._search_results:
                        with Container(classes="search-result"):
                            with Horizontal(classes="result-header"):
                                yield Static(
                                    result.type.replace("_", " ").title(),
                                    classes="result-type",
                                )
                                yield Static(
                                    f"Score: {result.score:.2f}",
                                    classes="result-score",
                                )
                            yield Static(
                                truncate_text(result.content, 200),
                                classes="result-content",
                            )

            # Memory browser section
            with Container(classes="browser-section"):
                with Horizontal(classes="browser-header"):
                    yield Static("MEMORY BROWSER", classes="browser-title")
                    filtered_count = len(self.filtered_memories)
                    total_count = len(self._memories)
                    yield Static(
                        f"{filtered_count} of {total_count} memories",
                        classes="browser-count",
                    )

                # Filter pills
                with Horizontal(classes="filter-pills"):
                    counts = self.memory_counts
                    for category, config in MEMORY_FILTER_CATEGORIES.items():
                        yield FilterPill(
                            category=category,
                            label=config["label"],
                            icon=config["icon"],
                            count=counts.get(category, 0),
                            is_active=self.active_filter == category,
                            id=f"filter-{category}",
                        )

                # Loading state
                if self._is_loading:
                    yield Static("🔄 Loading memories...", classes="loading-indicator")
                # Empty state
                elif not self._memories:
                    yield EmptyMemoriesState()
                # Empty filter state
                elif not self.filtered_memories:
                    yield Static(
                        "No memories match the selected filter.",
                        classes="loading-indicator",
                    )
                # Memory list
                else:
                    with Container(classes="memory-list"):
                        for memory in self.filtered_memories:
                            yield MemoryCard(memory)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press."""
        if event.button.id == "btn-search":
            self._do_search()
        elif event.button.id and event.button.id.startswith("filter-"):
            category = event.button.id.replace("filter-", "")
            if category in MEMORY_FILTER_CATEGORIES:
                self.active_filter = category  # type: ignore
                self.post_message(self.FilterChanged(self.active_filter))
                self.refresh(recompose=True)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle input submission."""
        if event.input.id == "input-search":
            self._do_search()

    def _do_search(self) -> None:
        """Perform search."""
        try:
            input_widget = self.query_one("#input-search", Input)
            query = input_widget.value.strip()
            if query:
                self.post_message(self.SearchRequested(query))
        except Exception:
            pass


class ContextScreen(Screen):
    """Context screen for viewing and managing project context.

    Provides two tabs:
    - Project Index: AI-discovered project structure
    - Memories: Graph memory browser with search and filtering

    Supports keyboard navigation:
    - Tab: Switch between fields
    - 1/2: Switch tabs
    - Escape: Close
    """

    BINDINGS = [
        Binding("escape", "close", "Close", show=True),
        Binding("1", "switch_tab('index')", "Index", show=False),
        Binding("2", "switch_tab('memories')", "Memories", show=False),
        Binding("ctrl+r", "refresh", "Refresh", show=True),
    ]

    DEFAULT_CSS = """
    ContextScreen {
        layout: vertical;
        background: $background;
    }

    ContextScreen #context-header {
        height: 4;
        padding: 1;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    ContextScreen .header-info {
        width: 1fr;
    }

    ContextScreen .header-icon {
        width: 4;
        height: 2;
        background: $primary 20%;
        content-align: center middle;
    }

    ContextScreen .header-text {
        margin-left: 1;
    }

    ContextScreen .header-title {
        text-style: bold;
    }

    ContextScreen .header-subtitle {
        color: $text-muted;
    }

    ContextScreen #context-content {
        height: 1fr;
    }

    ContextScreen TabbedContent {
        height: 100%;
    }

    ContextScreen TabPane {
        padding: 0;
    }
    """

    class Closed(Message):
        """Message sent when screen is closed."""

        pass

    class RefreshRequested(Message):
        """Message sent when refresh is requested."""

        pass

    class SearchRequested(Message):
        """Message sent when search is requested."""

        def __init__(self, query: str) -> None:
            self.query = query
            super().__init__()

    def __init__(
        self,
        project_id: Optional[str] = None,
        project_index: Optional[ProjectIndex] = None,
        index_loading: bool = False,
        index_error: Optional[str] = None,
        memory_status: Optional[GraphitiMemoryStatus] = None,
        memories: Optional[List[MemoryEpisode]] = None,
        memories_loading: bool = False,
        search_results: Optional[List[SearchResult]] = None,
        search_loading: bool = False,
        on_close: Optional[Callable[[], None]] = None,
        on_refresh: Optional[Callable[[], None]] = None,
        on_search: Optional[Callable[[str], None]] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the context screen.

        Args:
            project_id: Current project ID.
            project_index: Project structure index.
            index_loading: Whether index is loading.
            index_error: Index loading error.
            memory_status: Memory system status.
            memories: List of memory episodes.
            memories_loading: Whether memories are loading.
            search_results: Search results.
            search_loading: Whether search is loading.
            on_close: Callback when closed.
            on_refresh: Callback for refresh.
            on_search: Callback for search.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self._project_id = project_id
        self._project_index = project_index
        self._index_loading = index_loading
        self._index_error = index_error
        self._memory_status = memory_status
        self._memories = memories or []
        self._memories_loading = memories_loading
        self._search_results = search_results or []
        self._search_loading = search_loading
        self._on_close = on_close
        self._on_refresh = on_refresh
        self._on_search = on_search

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        # Header
        with Container(id="context-header"):
            with Horizontal(classes="header-info"):
                yield Static("📁", classes="header-icon")
                with Container(classes="header-text"):
                    yield Static("Context", classes="header-title")
                    yield Static(
                        "Project structure and memories",
                        classes="header-subtitle",
                    )

        # Tabbed content
        with Container(id="context-content"):
            with TabbedContent(id="context-tabs"):
                with TabPane("📁 Project Index", id="tab-index"):
                    yield ProjectIndexTab(
                        project_index=self._project_index,
                        is_loading=self._index_loading,
                        error=self._index_error,
                        id="project-index-tab",
                    )

                with TabPane("🧠 Memories", id="tab-memories"):
                    yield MemoriesTab(
                        memory_status=self._memory_status,
                        memories=self._memories,
                        is_loading=self._memories_loading,
                        search_results=self._search_results,
                        search_loading=self._search_loading,
                        id="memories-tab",
                    )

    # ========================================
    # Actions
    # ========================================

    def action_close(self) -> None:
        """Close the screen."""
        if self._on_close:
            self._on_close()
        self.post_message(self.Closed())
        self.app.pop_screen()

    def action_switch_tab(self, tab_id: str) -> None:
        """Switch to a specific tab."""
        try:
            tabs = self.query_one("#context-tabs", TabbedContent)
            tabs.active = f"tab-{tab_id}"
        except Exception:
            pass

    def action_refresh(self) -> None:
        """Trigger refresh."""
        if self._on_refresh:
            self._on_refresh()
        self.post_message(self.RefreshRequested())

    # ========================================
    # Event Handlers
    # ========================================

    def on_project_index_tab_refresh_requested(
        self, event: ProjectIndexTab.RefreshRequested
    ) -> None:
        """Handle refresh from project index tab."""
        self.action_refresh()

    def on_memories_tab_search_requested(
        self, event: MemoriesTab.SearchRequested
    ) -> None:
        """Handle search from memories tab."""
        if self._on_search:
            self._on_search(event.query)
        self.post_message(self.SearchRequested(event.query))

    # ========================================
    # Public API
    # ========================================

    def set_project_index(
        self,
        project_index: Optional[ProjectIndex],
        loading: bool = False,
        error: Optional[str] = None,
    ) -> None:
        """Set the project index.

        Args:
            project_index: The project index.
            loading: Whether loading.
            error: Error message if any.
        """
        self._project_index = project_index
        self._index_loading = loading
        self._index_error = error
        self.refresh(recompose=True)

    def set_memories(
        self,
        memories: List[MemoryEpisode],
        loading: bool = False,
    ) -> None:
        """Set the memories list.

        Args:
            memories: List of memories.
            loading: Whether loading.
        """
        self._memories = memories
        self._memories_loading = loading
        self.refresh(recompose=True)

    def set_memory_status(self, status: GraphitiMemoryStatus) -> None:
        """Set the memory status.

        Args:
            status: Memory system status.
        """
        self._memory_status = status
        self.refresh(recompose=True)

    def set_search_results(
        self,
        results: List[SearchResult],
        loading: bool = False,
    ) -> None:
        """Set search results.

        Args:
            results: Search results.
            loading: Whether loading.
        """
        self._search_results = results
        self._search_loading = loading
        self.refresh(recompose=True)
