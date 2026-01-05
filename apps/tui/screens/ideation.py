"""
Ideation Screen - AI-powered feature idea generation and management.

This screen provides an ideation view matching the React Ideation.tsx component:
- Multiple tabs: All Ideas, and per-type views
- Idea cards with type badges, status, and actions
- Empty state for first-time generation
- Idea selection and detail panel
- Generate, convert to task, and dismiss actions

Equivalent to: apps/frontend/src/renderer/components/ideation/Ideation.tsx
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Dict, List, Literal, Optional, Union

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
    Label,
    Static,
    TabbedContent,
    TabPane,
)


# Type aliases matching React frontend types/insights.ts
IdeationType = Literal[
    "code_improvements",
    "ui_ux_improvements",
    "documentation_gaps",
    "security_hardening",
    "performance_optimizations",
    "code_quality",
]
IdeationStatus = Literal["draft", "selected", "converted", "dismissed", "archived"]
IdeationEffort = Literal["trivial", "small", "medium", "large", "complex"]
IdeationImpact = Literal["low", "medium", "high", "critical"]
SecuritySeverity = Literal["low", "medium", "high", "critical"]
CodeQualitySeverity = Literal["suggestion", "minor", "major", "critical"]


# All ideation types for iteration
ALL_IDEATION_TYPES: List[IdeationType] = [
    "code_improvements",
    "ui_ux_improvements",
    "documentation_gaps",
    "security_hardening",
    "performance_optimizations",
    "code_quality",
]


# Constants matching React frontend constants/ideation.ts
IDEATION_TYPE_LABELS: Dict[str, str] = {
    "code_improvements": "Code Improvements",
    "ui_ux_improvements": "UI/UX Improvements",
    "documentation_gaps": "Documentation",
    "security_hardening": "Security",
    "performance_optimizations": "Performance",
    "code_quality": "Code Quality",
}

IDEATION_TYPE_DESCRIPTIONS: Dict[str, str] = {
    "code_improvements": "Code-revealed opportunities from patterns and architecture analysis",
    "ui_ux_improvements": "Visual and interaction improvements identified through app analysis",
    "documentation_gaps": "Missing or outdated documentation that needs attention",
    "security_hardening": "Security vulnerabilities and hardening opportunities",
    "performance_optimizations": "Performance bottlenecks and optimization opportunities",
    "code_quality": "Refactoring opportunities, large files, code smells, and best practice violations",
}

IDEATION_TYPE_ICONS: Dict[str, str] = {
    "code_improvements": "⚡",
    "ui_ux_improvements": "🎨",
    "documentation_gaps": "📚",
    "security_hardening": "🛡️",
    "performance_optimizations": "📊",
    "code_quality": "🔧",
}

IDEATION_STATUS_LABELS: Dict[str, str] = {
    "draft": "Draft",
    "selected": "Selected",
    "converted": "Converted",
    "dismissed": "Dismissed",
    "archived": "Archived",
}

IDEATION_EFFORT_LABELS: Dict[str, str] = {
    "trivial": "Trivial",
    "small": "Small",
    "medium": "Medium",
    "large": "Large",
    "complex": "Complex",
}


@dataclass
class IdeaBase:
    """Base class for all idea types."""

    id: str
    title: str
    description: str
    rationale: str
    status: IdeationStatus = "draft"
    created_at: datetime = field(default_factory=datetime.now)
    task_id: Optional[str] = None


@dataclass
class CodeImprovementIdea(IdeaBase):
    """Code improvement idea."""

    type: Literal["code_improvements"] = "code_improvements"
    builds_upon: List[str] = field(default_factory=list)
    estimated_effort: IdeationEffort = "medium"
    affected_files: List[str] = field(default_factory=list)
    existing_patterns: List[str] = field(default_factory=list)
    implementation_approach: Optional[str] = None


@dataclass
class UIUXImprovementIdea(IdeaBase):
    """UI/UX improvement idea."""

    type: Literal["ui_ux_improvements"] = "ui_ux_improvements"
    category: Literal["usability", "accessibility", "performance", "visual", "interaction"] = "usability"
    affected_components: List[str] = field(default_factory=list)
    current_state: str = ""
    proposed_change: str = ""
    user_benefit: str = ""


@dataclass
class DocumentationGapIdea(IdeaBase):
    """Documentation gap idea."""

    type: Literal["documentation_gaps"] = "documentation_gaps"
    category: Literal["readme", "api_docs", "inline_comments", "examples", "architecture", "troubleshooting"] = "readme"
    target_audience: Literal["developers", "users", "contributors", "maintainers"] = "developers"
    affected_areas: List[str] = field(default_factory=list)
    current_documentation: Optional[str] = None
    proposed_content: str = ""
    priority: Literal["low", "medium", "high"] = "medium"
    estimated_effort: IdeationEffort = "small"


@dataclass
class SecurityHardeningIdea(IdeaBase):
    """Security hardening idea."""

    type: Literal["security_hardening"] = "security_hardening"
    category: Literal["authentication", "authorization", "input_validation", "data_protection", "dependencies", "configuration", "secrets_management"] = "input_validation"
    severity: SecuritySeverity = "medium"
    affected_files: List[str] = field(default_factory=list)
    vulnerability: Optional[str] = None
    current_risk: str = ""
    remediation: str = ""
    references: List[str] = field(default_factory=list)


@dataclass
class PerformanceOptimizationIdea(IdeaBase):
    """Performance optimization idea."""

    type: Literal["performance_optimizations"] = "performance_optimizations"
    category: Literal["bundle_size", "runtime", "memory", "database", "network", "rendering", "caching"] = "runtime"
    impact: IdeationImpact = "medium"
    affected_areas: List[str] = field(default_factory=list)
    current_metric: Optional[str] = None
    expected_improvement: str = ""
    implementation: str = ""
    tradeoffs: Optional[str] = None
    estimated_effort: IdeationEffort = "medium"


@dataclass
class CodeQualityIdea(IdeaBase):
    """Code quality idea."""

    type: Literal["code_quality"] = "code_quality"
    category: Literal["large_files", "code_smells", "complexity", "duplication", "naming", "structure", "linting", "testing", "types", "dependencies", "dead_code", "git_hygiene"] = "code_smells"
    severity: CodeQualitySeverity = "minor"
    affected_files: List[str] = field(default_factory=list)
    current_state: str = ""
    proposed_change: str = ""
    code_example: Optional[str] = None
    best_practice: Optional[str] = None
    estimated_effort: IdeationEffort = "small"
    breaking_change: bool = False


# Union type for all ideas
Idea = Union[
    CodeImprovementIdea,
    UIUXImprovementIdea,
    DocumentationGapIdea,
    SecurityHardeningIdea,
    PerformanceOptimizationIdea,
    CodeQualityIdea,
]


@dataclass
class IdeationConfig:
    """Configuration for idea generation."""

    enabled_types: List[IdeationType] = field(default_factory=lambda: ["code_improvements", "ui_ux_improvements", "security_hardening"])
    include_roadmap_context: bool = True
    include_kanban_context: bool = True
    max_ideas_per_type: int = 5


@dataclass
class IdeationSession:
    """Session containing generated ideas."""

    id: str
    project_id: str
    config: IdeationConfig
    ideas: List[Idea] = field(default_factory=list)
    generated_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


def truncate_text(text: str, max_length: int = 60) -> str:
    """Truncate text with ellipsis if too long."""
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


class TypeBadge(Static):
    """Badge for displaying ideation type."""

    DEFAULT_CSS = """
    TypeBadge {
        padding: 0 1;
        height: 1;
        min-width: 8;
        text-align: center;
    }

    TypeBadge.-code-improvements {
        background: $success 20%;
        color: $success;
    }

    TypeBadge.-ui-ux-improvements {
        background: $info 20%;
        color: $info;
    }

    TypeBadge.-documentation-gaps {
        background: $warning 20%;
        color: $warning;
    }

    TypeBadge.-security-hardening {
        background: $error 20%;
        color: $error;
    }

    TypeBadge.-performance-optimizations {
        background: $purple 20%;
        color: $purple;
    }

    TypeBadge.-code-quality {
        background: $accent 20%;
        color: $accent;
    }
    """

    def __init__(self, idea_type: str, **kwargs) -> None:
        """Initialize the type badge.

        Args:
            idea_type: The ideation type.
            **kwargs: Additional arguments.
        """
        icon = IDEATION_TYPE_ICONS.get(idea_type, "💡")
        label = IDEATION_TYPE_LABELS.get(idea_type, idea_type.replace("_", " ").title())
        super().__init__(f"{icon} {label}", **kwargs)
        css_class = idea_type.replace("_", "-")
        self.add_class(f"-{css_class}")


class StatusBadge(Static):
    """Badge for displaying idea status."""

    DEFAULT_CSS = """
    StatusBadge {
        padding: 0 1;
        height: 1;
        min-width: 6;
        text-align: center;
    }

    StatusBadge.-draft {
        background: $muted;
        color: $text-muted;
    }

    StatusBadge.-selected {
        background: $primary 20%;
        color: $primary;
    }

    StatusBadge.-converted {
        background: $success 20%;
        color: $success;
    }

    StatusBadge.-dismissed {
        background: $error 20%;
        color: $error;
        text-style: strike;
    }

    StatusBadge.-archived {
        background: $purple 20%;
        color: $purple;
    }
    """

    def __init__(self, status: str, **kwargs) -> None:
        """Initialize the status badge.

        Args:
            status: The idea status.
            **kwargs: Additional arguments.
        """
        label = IDEATION_STATUS_LABELS.get(status, status.title())
        super().__init__(label, **kwargs)
        self.add_class(f"-{status}")


class EffortBadge(Static):
    """Badge for displaying effort estimation."""

    DEFAULT_CSS = """
    EffortBadge {
        padding: 0 1;
        height: 1;
        min-width: 6;
        text-align: center;
    }

    EffortBadge.-trivial {
        background: $success 20%;
        color: $success;
    }

    EffortBadge.-small {
        background: $info 20%;
        color: $info;
    }

    EffortBadge.-medium {
        background: $warning 20%;
        color: $warning;
    }

    EffortBadge.-large {
        background: $accent 20%;
        color: $accent;
    }

    EffortBadge.-complex {
        background: $error 20%;
        color: $error;
    }
    """

    def __init__(self, effort: str, **kwargs) -> None:
        """Initialize the effort badge.

        Args:
            effort: The effort level.
            **kwargs: Additional arguments.
        """
        label = IDEATION_EFFORT_LABELS.get(effort, effort.title())
        super().__init__(label, **kwargs)
        self.add_class(f"-{effort}")


class IdeaCard(Widget):
    """Card widget for displaying an idea."""

    DEFAULT_CSS = """
    IdeaCard {
        width: 100%;
        height: auto;
        min-height: 5;
        padding: 1;
        margin-bottom: 1;
        background: $surface;
        border: solid $border;
    }

    IdeaCard:hover {
        background: $surface-hover;
    }

    IdeaCard:focus {
        border: solid $primary;
    }

    IdeaCard.-selected {
        border: solid $primary;
        background: $primary 10%;
    }

    IdeaCard.-inactive {
        opacity: 0.6;
    }

    IdeaCard.-dismissed .idea-title {
        text-style: strike;
    }

    IdeaCard .idea-header {
        height: 1;
        layout: horizontal;
        margin-bottom: 1;
    }

    IdeaCard .idea-badges {
        width: 1fr;
        layout: horizontal;
    }

    IdeaCard .idea-badges > * {
        margin-right: 1;
    }

    IdeaCard .idea-actions {
        width: auto;
        layout: horizontal;
    }

    IdeaCard .idea-actions Button {
        min-width: 3;
        height: 1;
        padding: 0;
        margin-left: 1;
    }

    IdeaCard .idea-title {
        text-style: bold;
        margin-bottom: 1;
    }

    IdeaCard .idea-description {
        color: $text-muted;
    }

    IdeaCard .idea-checkbox {
        margin-right: 1;
    }
    """

    is_selected: bool = reactive(False)
    is_checked: bool = reactive(False)

    class Selected(Message):
        """Message sent when card is selected."""

        def __init__(self, idea_id: str) -> None:
            self.idea_id = idea_id
            super().__init__()

    class ConvertRequested(Message):
        """Message sent when convert to task is requested."""

        def __init__(self, idea_id: str) -> None:
            self.idea_id = idea_id
            super().__init__()

    class DismissRequested(Message):
        """Message sent when dismiss is requested."""

        def __init__(self, idea_id: str) -> None:
            self.idea_id = idea_id
            super().__init__()

    class CheckedChanged(Message):
        """Message sent when checkbox state changes."""

        def __init__(self, idea_id: str, checked: bool) -> None:
            self.idea_id = idea_id
            self.checked = checked
            super().__init__()

    def __init__(
        self,
        idea: Idea,
        is_selected: bool = False,
        is_checked: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the idea card.

        Args:
            idea: The idea to display.
            is_selected: Whether the card is selected.
            is_checked: Whether the checkbox is checked.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.idea = idea
        self.is_selected = is_selected
        self.is_checked = is_checked
        self.can_focus = True

        # Add status classes
        is_inactive = idea.status in ("dismissed", "archived")
        self.set_class(is_inactive, "-inactive")
        self.set_class(idea.status == "dismissed", "-dismissed")

    def compose(self) -> ComposeResult:
        """Create the card content."""
        idea = self.idea
        is_inactive = idea.status in ("dismissed", "archived", "converted")

        # Header with badges and actions
        with Container(classes="idea-header"):
            with Horizontal(classes="idea-badges"):
                yield TypeBadge(idea.type)
                if idea.status != "draft":
                    yield StatusBadge(idea.status)
                # Type-specific badges
                if hasattr(idea, "estimated_effort"):
                    yield EffortBadge(idea.estimated_effort)

            # Actions (only for active ideas)
            if not is_inactive:
                with Horizontal(classes="idea-actions"):
                    yield Button("▶", id=f"convert-{idea.id}", variant="success")
                    yield Button("✕", id=f"dismiss-{idea.id}", variant="error")

        # Title
        yield Static(truncate_text(idea.title, 70), classes="idea-title")

        # Description
        yield Static(truncate_text(idea.description, 100), classes="idea-description")

    def on_mount(self) -> None:
        """Handle mount event."""
        self._update_selection_classes()

    def _update_selection_classes(self) -> None:
        """Update CSS classes based on selection state."""
        self.set_class(self.is_selected, "-selected")

    def watch_is_selected(self, value: bool) -> None:
        """React to selection changes."""
        self._update_selection_classes()

    def on_click(self) -> None:
        """Handle click event."""
        self.post_message(self.Selected(self.idea.id))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        event.stop()
        button_id = event.button.id or ""
        if button_id.startswith("convert-"):
            self.post_message(self.ConvertRequested(self.idea.id))
        elif button_id.startswith("dismiss-"):
            self.post_message(self.DismissRequested(self.idea.id))


class EmptyIdeationState(Widget):
    """Empty state shown when no ideas exist."""

    DEFAULT_CSS = """
    EmptyIdeationState {
        width: 100%;
        height: 100%;
        content-align: center middle;
        padding: 4;
    }

    EmptyIdeationState .empty-container {
        width: 60;
        height: auto;
        padding: 2;
        background: $surface;
        border: solid $border;
        content-align: center middle;
    }

    EmptyIdeationState .empty-icon {
        text-align: center;
        margin-bottom: 1;
    }

    EmptyIdeationState .empty-title {
        text-align: center;
        text-style: bold;
        margin-bottom: 1;
    }

    EmptyIdeationState .empty-description {
        text-align: center;
        color: $text-muted;
        margin-bottom: 2;
    }

    EmptyIdeationState .type-toggles {
        width: 100%;
        padding: 1;
        background: $muted 30%;
        margin-bottom: 2;
    }

    EmptyIdeationState .type-row {
        height: 2;
        layout: horizontal;
        padding: 0 1;
    }

    EmptyIdeationState .type-label {
        width: 1fr;
        content-align: left middle;
    }

    EmptyIdeationState Button {
        width: 100%;
    }
    """

    class GenerateRequested(Message):
        """Message sent when generate is requested."""

        def __init__(self, enabled_types: List[IdeationType]) -> None:
            self.enabled_types = enabled_types
            super().__init__()

    def __init__(self, config: IdeationConfig, **kwargs) -> None:
        """Initialize the empty state.

        Args:
            config: The ideation configuration.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.config = config

    def compose(self) -> ComposeResult:
        """Create the empty state content."""
        with Container(classes="empty-container"):
            yield Static("💡", classes="empty-icon")
            yield Static("No Ideas Yet", classes="empty-title")
            yield Static(
                "Generate AI-powered feature ideas based on your project's context.",
                classes="empty-description",
            )

            # Type toggles
            with Container(classes="type-toggles"):
                for idea_type in ALL_IDEATION_TYPES:
                    icon = IDEATION_TYPE_ICONS.get(idea_type, "💡")
                    label = IDEATION_TYPE_LABELS.get(idea_type, idea_type)
                    checked = idea_type in self.config.enabled_types
                    with Horizontal(classes="type-row"):
                        yield Static(f"{icon} {label}", classes="type-label")
                        yield Checkbox(
                            "",
                            value=checked,
                            id=f"toggle-{idea_type}",
                        )

            yield Button("✨ Generate Ideas", id="btn-generate", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-generate":
            # Collect enabled types from checkboxes
            enabled_types: List[IdeationType] = []
            for idea_type in ALL_IDEATION_TYPES:
                try:
                    checkbox = self.query_one(f"#toggle-{idea_type}", Checkbox)
                    if checkbox.value:
                        enabled_types.append(idea_type)
                except Exception:
                    pass
            self.post_message(self.GenerateRequested(enabled_types))


class IdeaDetailPanel(Widget):
    """Side panel for displaying idea details."""

    DEFAULT_CSS = """
    IdeaDetailPanel {
        width: 40;
        height: 100%;
        background: $surface;
        border-left: solid $border;
        padding: 1;
    }

    IdeaDetailPanel .detail-header {
        height: 3;
        border-bottom: solid $border;
        layout: horizontal;
        margin-bottom: 1;
    }

    IdeaDetailPanel .detail-header .header-content {
        width: 1fr;
    }

    IdeaDetailPanel .detail-header Button {
        width: 3;
        height: 1;
    }

    IdeaDetailPanel .detail-section {
        margin-bottom: 2;
    }

    IdeaDetailPanel .section-title {
        text-style: bold;
        margin-bottom: 1;
    }

    IdeaDetailPanel .section-content {
        color: $text-muted;
    }

    IdeaDetailPanel .detail-actions {
        height: auto;
        padding-top: 1;
        border-top: solid $border;
    }

    IdeaDetailPanel .detail-actions Button {
        width: 100%;
        margin-bottom: 1;
    }
    """

    class CloseRequested(Message):
        """Message sent when close is requested."""

        pass

    class ConvertRequested(Message):
        """Message sent when convert to task is requested."""

        def __init__(self, idea_id: str) -> None:
            self.idea_id = idea_id
            super().__init__()

    class DismissRequested(Message):
        """Message sent when dismiss is requested."""

        def __init__(self, idea_id: str) -> None:
            self.idea_id = idea_id
            super().__init__()

    def __init__(self, idea: Idea, **kwargs) -> None:
        """Initialize the detail panel.

        Args:
            idea: The idea to display.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.idea = idea

    def compose(self) -> ComposeResult:
        """Create the panel content."""
        idea = self.idea
        is_inactive = idea.status in ("dismissed", "archived", "converted")

        # Header
        with Container(classes="detail-header"):
            with Container(classes="header-content"):
                yield TypeBadge(idea.type)
            yield Button("→", id="btn-close")

        # Title
        yield Static(idea.title, classes="section-title")

        # Scrollable content
        with VerticalScroll():
            # Description
            with Container(classes="detail-section"):
                yield Static("Description", classes="section-title")
                yield Static(idea.description, classes="section-content")

            # Rationale
            with Container(classes="detail-section"):
                yield Static("💡 Rationale", classes="section-title")
                yield Static(idea.rationale, classes="section-content")

            # Type-specific details
            if hasattr(idea, "affected_files") and idea.affected_files:
                with Container(classes="detail-section"):
                    yield Static("📁 Affected Files", classes="section-title")
                    for f in idea.affected_files[:5]:
                        yield Static(f"  • {f}", classes="section-content")

            if hasattr(idea, "implementation_approach") and idea.implementation_approach:
                with Container(classes="detail-section"):
                    yield Static("🔧 Implementation", classes="section-title")
                    yield Static(idea.implementation_approach, classes="section-content")

            if hasattr(idea, "current_risk") and idea.current_risk:
                with Container(classes="detail-section"):
                    yield Static("⚠️ Current Risk", classes="section-title")
                    yield Static(idea.current_risk, classes="section-content")

            if hasattr(idea, "remediation") and idea.remediation:
                with Container(classes="detail-section"):
                    yield Static("✅ Remediation", classes="section-title")
                    yield Static(idea.remediation, classes="section-content")

        # Actions
        if not is_inactive:
            with Container(classes="detail-actions"):
                yield Button("▶ Convert to Task", id="btn-convert", variant="primary")
                yield Button("✕ Dismiss Idea", id="btn-dismiss", variant="warning")
        elif idea.status == "converted" and idea.task_id:
            with Container(classes="detail-actions"):
                yield Button("↗ Go to Task", id="btn-goto-task", variant="default")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-close":
            self.post_message(self.CloseRequested())
        elif event.button.id == "btn-convert":
            self.post_message(self.ConvertRequested(self.idea.id))
        elif event.button.id == "btn-dismiss":
            self.post_message(self.DismissRequested(self.idea.id))


class IdeationScreen(Screen):
    """Ideation screen for generating and managing feature ideas.

    Provides AI-powered idea generation and management:
    - Generate ideas based on project context
    - Filter by ideation type
    - Convert ideas to tasks
    - Dismiss or archive ideas

    Supports keyboard navigation:
    - Up/Down: Navigate ideas
    - Enter: Select/view idea details
    - c: Convert selected idea to task
    - d: Dismiss selected idea
    - g: Generate new ideas
    - r: Refresh ideas
    - Escape: Close detail panel
    """

    BINDINGS = [
        Binding("up", "select_previous", "Previous", show=False),
        Binding("down", "select_next", "Next", show=False),
        Binding("enter", "view_details", "View Details", show=True),
        Binding("c", "convert", "Convert to Task", show=True),
        Binding("d", "dismiss", "Dismiss", show=True),
        Binding("g", "generate", "Generate", show=True),
        Binding("r", "refresh", "Refresh", show=True),
        Binding("escape", "close_panel", "Close", show=False),
        Binding("a", "toggle_archived", "Toggle Archived", show=True),
    ]

    DEFAULT_CSS = """
    IdeationScreen {
        layout: horizontal;
        background: $background;
    }

    IdeationScreen #ideation-main {
        width: 1fr;
        height: 100%;
        layout: vertical;
    }

    IdeationScreen #ideation-header {
        height: 4;
        padding: 1;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    IdeationScreen #ideation-header #header-title {
        width: 1fr;
        content-align: left middle;
    }

    IdeationScreen #ideation-header .header-stats {
        width: auto;
        layout: horizontal;
        content-align: right middle;
    }

    IdeationScreen #ideation-header .stat-item {
        padding: 0 1;
        margin-right: 1;
        background: $muted 30%;
    }

    IdeationScreen #ideation-header .header-actions {
        width: auto;
        layout: horizontal;
    }

    IdeationScreen #ideation-header Button {
        margin-left: 1;
        min-width: 10;
    }

    IdeationScreen #ideation-content {
        height: 1fr;
    }

    IdeationScreen .ideas-list {
        padding: 1;
    }

    IdeationScreen .empty-type {
        padding: 4;
        text-align: center;
        color: $text-muted;
    }

    IdeationScreen .type-description {
        padding: 1;
        background: $muted 30%;
        margin-bottom: 1;
        color: $text-muted;
    }

    IdeationScreen .status-hint {
        height: 1;
        padding: 0 1;
        background: $surface;
        color: $text-muted;
        text-align: center;
    }
    """

    # Reactive state
    selected_idea_id: str = reactive("")
    show_archived: bool = reactive(False)
    show_dismissed: bool = reactive(False)

    class IdeaConverted(Message):
        """Message sent when an idea is converted to a task."""

        def __init__(self, idea_id: str) -> None:
            self.idea_id = idea_id
            super().__init__()

    class IdeaDismissed(Message):
        """Message sent when an idea is dismissed."""

        def __init__(self, idea_id: str) -> None:
            self.idea_id = idea_id
            super().__init__()

    class GenerateRequested(Message):
        """Message sent when idea generation is requested."""

        def __init__(self, enabled_types: List[IdeationType]) -> None:
            self.enabled_types = enabled_types
            super().__init__()

    class RefreshRequested(Message):
        """Message sent when refresh is requested."""

        pass

    def __init__(
        self,
        session: Optional[IdeationSession] = None,
        config: Optional[IdeationConfig] = None,
        on_convert: Optional[Callable[[Idea], None]] = None,
        on_dismiss: Optional[Callable[[Idea], None]] = None,
        on_generate: Optional[Callable[[List[IdeationType]], None]] = None,
        on_refresh: Optional[Callable[[], None]] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the ideation screen.

        Args:
            session: Current ideation session with ideas.
            config: Ideation configuration.
            on_convert: Callback when idea is converted.
            on_dismiss: Callback when idea is dismissed.
            on_generate: Callback when generation is requested.
            on_refresh: Callback when refresh is requested.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self._session = session
        self._config = config or IdeationConfig()
        self._on_convert = on_convert
        self._on_dismiss = on_dismiss
        self._on_generate = on_generate
        self._on_refresh = on_refresh
        self._selected_idea: Optional[Idea] = None

    @property
    def ideas(self) -> List[Idea]:
        """Get all ideas from the session."""
        return self._session.ideas if self._session else []

    @property
    def active_ideas(self) -> List[Idea]:
        """Get filtered ideas based on show_archived and show_dismissed."""
        ideas = self.ideas
        if not self.show_dismissed:
            ideas = [i for i in ideas if i.status != "dismissed"]
        if not self.show_archived:
            ideas = [i for i in ideas if i.status != "archived"]
        return ideas

    def _get_ideas_by_type(self, idea_type: IdeationType) -> List[Idea]:
        """Get ideas filtered by type."""
        return [i for i in self.active_ideas if i.type == idea_type]

    def _get_idea_by_id(self, idea_id: str) -> Optional[Idea]:
        """Get an idea by its ID."""
        for idea in self.ideas:
            if idea.id == idea_id:
                return idea
        return None

    def _get_summary(self) -> Dict[str, int]:
        """Get idea counts by type."""
        summary: Dict[str, int] = {t: 0 for t in ALL_IDEATION_TYPES}
        for idea in self.active_ideas:
            summary[idea.type] = summary.get(idea.type, 0) + 1
        return summary

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        # Show empty state if no session
        if not self._session:
            yield EmptyIdeationState(self._config, id="empty-state")
            return

        # Main content area
        with Container(id="ideation-main"):
            # Header with stats and actions
            summary = self._get_summary()
            total = len(self.active_ideas)

            with Container(id="ideation-header"):
                yield Static("💡 Feature Ideas", id="header-title", markup=False)

                with Horizontal(classes="header-stats"):
                    yield Static(f"Total: {total}", classes="stat-item")

                with Horizontal(classes="header-actions"):
                    yield Button("Refresh", id="btn-refresh", variant="default")
                    yield Button("+ Generate", id="btn-generate", variant="primary")

            # Tabbed content by type
            with TabbedContent(id="ideation-content"):
                # All ideas tab
                with TabPane("All", id="tab-all"):
                    with VerticalScroll(classes="ideas-list"):
                        if self.active_ideas:
                            for idea in self.active_ideas:
                                is_selected = idea.id == self.selected_idea_id
                                yield IdeaCard(
                                    idea,
                                    is_selected=is_selected,
                                    id=f"idea-{idea.id}",
                                )
                        else:
                            yield Static(
                                "No ideas to display",
                                classes="empty-type",
                            )

                # Per-type tabs
                for idea_type in ALL_IDEATION_TYPES:
                    icon = IDEATION_TYPE_ICONS.get(idea_type, "💡")
                    label = IDEATION_TYPE_LABELS.get(idea_type, idea_type)
                    type_ideas = self._get_ideas_by_type(idea_type)
                    count = len(type_ideas)

                    with TabPane(f"{icon} {label} ({count})", id=f"tab-{idea_type}"):
                        # Type description
                        desc = IDEATION_TYPE_DESCRIPTIONS.get(idea_type, "")
                        yield Static(desc, classes="type-description")

                        with VerticalScroll(classes="ideas-list"):
                            if type_ideas:
                                for idea in type_ideas:
                                    is_selected = idea.id == self.selected_idea_id
                                    yield IdeaCard(
                                        idea,
                                        is_selected=is_selected,
                                        id=f"idea-{idea.id}",
                                    )
                            else:
                                yield Static(
                                    f"No {label.lower()} ideas",
                                    classes="empty-type",
                                )

            # Status hint
            yield Static(
                "↑↓ Navigate | Enter View | c Convert | d Dismiss | g Generate",
                classes="status-hint",
            )

        # Detail panel (shown when idea is selected)
        if self._selected_idea:
            yield IdeaDetailPanel(self._selected_idea, id="detail-panel")

    def _update_ideas(self) -> None:
        """Refresh the ideas display."""
        # This is a simplified refresh - in a real app you'd update in place
        self.refresh()

    def _select_idea(self, idea_id: str) -> None:
        """Select an idea by ID."""
        self.selected_idea_id = idea_id
        self._selected_idea = self._get_idea_by_id(idea_id)
        self._update_ideas()

    def _close_panel(self) -> None:
        """Close the detail panel."""
        self.selected_idea_id = ""
        self._selected_idea = None
        self._update_ideas()

    # ========================================
    # Actions
    # ========================================

    def action_select_next(self) -> None:
        """Select the next idea."""
        ideas = self.active_ideas
        if not ideas:
            return

        current_index = -1
        for i, idea in enumerate(ideas):
            if idea.id == self.selected_idea_id:
                current_index = i
                break

        if current_index < len(ideas) - 1:
            self._select_idea(ideas[current_index + 1].id)
        elif current_index == -1:
            self._select_idea(ideas[0].id)

    def action_select_previous(self) -> None:
        """Select the previous idea."""
        ideas = self.active_ideas
        if not ideas:
            return

        current_index = -1
        for i, idea in enumerate(ideas):
            if idea.id == self.selected_idea_id:
                current_index = i
                break

        if current_index > 0:
            self._select_idea(ideas[current_index - 1].id)
        elif current_index == -1:
            self._select_idea(ideas[-1].id)

    def action_view_details(self) -> None:
        """View details of selected idea."""
        if self.selected_idea_id:
            self._selected_idea = self._get_idea_by_id(self.selected_idea_id)
            self._update_ideas()

    def action_convert(self) -> None:
        """Convert selected idea to task."""
        if self.selected_idea_id:
            idea = self._get_idea_by_id(self.selected_idea_id)
            if idea and idea.status not in ("converted", "dismissed", "archived"):
                if self._on_convert:
                    self._on_convert(idea)
                self.post_message(self.IdeaConverted(idea.id))
                self.notify(f"Converting '{truncate_text(idea.title, 30)}' to task")

    def action_dismiss(self) -> None:
        """Dismiss selected idea."""
        if self.selected_idea_id:
            idea = self._get_idea_by_id(self.selected_idea_id)
            if idea and idea.status not in ("converted", "dismissed", "archived"):
                if self._on_dismiss:
                    self._on_dismiss(idea)
                self.post_message(self.IdeaDismissed(idea.id))
                self.notify(f"Dismissed '{truncate_text(idea.title, 30)}'")

    def action_generate(self) -> None:
        """Generate new ideas."""
        enabled_types = self._config.enabled_types
        if self._on_generate:
            self._on_generate(enabled_types)
        self.post_message(self.GenerateRequested(enabled_types))
        self.notify("Generating new ideas...")

    def action_refresh(self) -> None:
        """Refresh ideas."""
        if self._on_refresh:
            self._on_refresh()
        self.post_message(self.RefreshRequested())

    def action_close_panel(self) -> None:
        """Close the detail panel."""
        self._close_panel()

    def action_toggle_archived(self) -> None:
        """Toggle showing archived ideas."""
        self.show_archived = not self.show_archived
        self._update_ideas()
        status = "shown" if self.show_archived else "hidden"
        self.notify(f"Archived ideas {status}")

    # ========================================
    # Event Handlers
    # ========================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        button_id = event.button.id or ""
        if button_id == "btn-generate":
            self.action_generate()
        elif button_id == "btn-refresh":
            self.action_refresh()

    def on_idea_card_selected(self, event: IdeaCard.Selected) -> None:
        """Handle idea card selection."""
        self._select_idea(event.idea_id)

    def on_idea_card_convert_requested(self, event: IdeaCard.ConvertRequested) -> None:
        """Handle convert request from card."""
        self.selected_idea_id = event.idea_id
        self.action_convert()

    def on_idea_card_dismiss_requested(self, event: IdeaCard.DismissRequested) -> None:
        """Handle dismiss request from card."""
        self.selected_idea_id = event.idea_id
        self.action_dismiss()

    def on_empty_ideation_state_generate_requested(
        self, event: EmptyIdeationState.GenerateRequested
    ) -> None:
        """Handle generate request from empty state."""
        if self._on_generate:
            self._on_generate(event.enabled_types)
        self.post_message(self.GenerateRequested(event.enabled_types))
        self.notify("Generating ideas...")

    def on_idea_detail_panel_close_requested(
        self, event: IdeaDetailPanel.CloseRequested
    ) -> None:
        """Handle close request from detail panel."""
        self._close_panel()

    def on_idea_detail_panel_convert_requested(
        self, event: IdeaDetailPanel.ConvertRequested
    ) -> None:
        """Handle convert request from detail panel."""
        self.selected_idea_id = event.idea_id
        self.action_convert()
        self._close_panel()

    def on_idea_detail_panel_dismiss_requested(
        self, event: IdeaDetailPanel.DismissRequested
    ) -> None:
        """Handle dismiss request from detail panel."""
        self.selected_idea_id = event.idea_id
        self.action_dismiss()
        self._close_panel()

    # ========================================
    # Public API
    # ========================================

    def set_session(self, session: IdeationSession) -> None:
        """Set the ideation session.

        Args:
            session: The ideation session with ideas.
        """
        self._session = session
        self._update_ideas()

    def set_config(self, config: IdeationConfig) -> None:
        """Set the ideation configuration.

        Args:
            config: The ideation configuration.
        """
        self._config = config

    def add_idea(self, idea: Idea) -> None:
        """Add a new idea.

        Args:
            idea: The idea to add.
        """
        if self._session:
            self._session.ideas.append(idea)
            self._update_ideas()

    def update_idea_status(self, idea_id: str, status: IdeationStatus) -> None:
        """Update an idea's status.

        Args:
            idea_id: The idea ID.
            status: The new status.
        """
        for idea in self.ideas:
            if idea.id == idea_id:
                idea.status = status
                break
        self._update_ideas()
