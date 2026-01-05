"""
Roadmap Screen - View project roadmap with features and milestones.

This screen provides a roadmap view matching the React Roadmap.tsx component:
- Multiple tabs: Kanban, Phases, Features, Priorities
- Feature cards with priority, complexity, impact badges
- Phase-based organization with milestones
- Empty state for projects without roadmaps
- Feature selection and actions (convert to spec, go to task)

Equivalent to: apps/frontend/src/renderer/components/Roadmap.tsx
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
    Label,
    Static,
    TabbedContent,
    TabPane,
)


# Type aliases matching React frontend types/roadmap.ts
RoadmapFeaturePriority = Literal["must", "should", "could", "wont"]
RoadmapFeatureStatus = Literal["under_review", "planned", "in_progress", "done"]
RoadmapPhaseStatus = Literal["planned", "in_progress", "completed"]
RoadmapStatus = Literal["draft", "active", "archived"]


# Constants matching React frontend constants/roadmap.ts
ROADMAP_PRIORITY_LABELS: Dict[str, str] = {
    "must": "Must Have",
    "should": "Should Have",
    "could": "Could Have",
    "wont": "Won't Have",
}

ROADMAP_STATUS_LABELS: Dict[str, str] = {
    "under_review": "Under Review",
    "planned": "Planned",
    "in_progress": "In Progress",
    "done": "Done",
}

ROADMAP_STATUS_COLUMNS: List[str] = [
    "under_review",
    "planned",
    "in_progress",
    "done",
]

PHASE_STATUS_ICONS: Dict[str, str] = {
    "planned": "📋",
    "in_progress": "🔄",
    "completed": "✅",
}


@dataclass
class TargetAudience:
    """Target audience data structure."""

    primary: str
    secondary: List[str] = field(default_factory=list)
    pain_points: List[str] = field(default_factory=list)
    goals: List[str] = field(default_factory=list)
    usage_context: str = ""


@dataclass
class RoadmapMilestone:
    """Milestone within a roadmap phase."""

    id: str
    title: str
    description: str
    features: List[str] = field(default_factory=list)
    status: Literal["planned", "achieved"] = "planned"
    target_date: Optional[datetime] = None


@dataclass
class RoadmapPhase:
    """Phase in the roadmap."""

    id: str
    name: str
    description: str
    order: int
    status: RoadmapPhaseStatus = "planned"
    features: List[str] = field(default_factory=list)
    milestones: List[RoadmapMilestone] = field(default_factory=list)


@dataclass
class RoadmapFeature:
    """Feature in the roadmap."""

    id: str
    title: str
    description: str
    rationale: str
    priority: RoadmapFeaturePriority
    complexity: Literal["low", "medium", "high"]
    impact: Literal["low", "medium", "high"]
    phase_id: str
    dependencies: List[str] = field(default_factory=list)
    status: RoadmapFeatureStatus = "under_review"
    acceptance_criteria: List[str] = field(default_factory=list)
    user_stories: List[str] = field(default_factory=list)
    linked_spec_id: Optional[str] = None
    competitor_insight_ids: List[str] = field(default_factory=list)
    votes: int = 0


@dataclass
class Roadmap:
    """Roadmap data structure."""

    id: str
    project_id: str
    project_name: str
    version: str
    vision: str
    target_audience: TargetAudience
    phases: List[RoadmapPhase] = field(default_factory=list)
    features: List[RoadmapFeature] = field(default_factory=list)
    status: RoadmapStatus = "draft"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


def truncate_text(text: str, max_length: int = 50) -> str:
    """Truncate text with ellipsis if too long.

    Args:
        text: Text to truncate.
        max_length: Maximum length before truncation.

    Returns:
        Truncated text with ellipsis if needed.
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


class PriorityBadge(Static):
    """Badge for displaying feature priority."""

    DEFAULT_CSS = """
    PriorityBadge {
        padding: 0 1;
        height: 1;
        min-width: 8;
        text-align: center;
    }

    PriorityBadge.-must {
        background: $error;
        color: $error-foreground;
    }

    PriorityBadge.-should {
        background: $warning;
        color: $warning-foreground;
    }

    PriorityBadge.-could {
        background: $info;
        color: $info-foreground;
    }

    PriorityBadge.-wont {
        background: $muted;
        color: $text-muted;
    }
    """

    def __init__(self, priority: str, **kwargs) -> None:
        """Initialize the priority badge.

        Args:
            priority: The priority value (must, should, could, wont).
            **kwargs: Additional arguments.
        """
        label = ROADMAP_PRIORITY_LABELS.get(priority, priority.title())
        super().__init__(label, **kwargs)
        self.add_class(f"-{priority}")


class StatusBadge(Static):
    """Badge for displaying feature status."""

    DEFAULT_CSS = """
    StatusBadge {
        padding: 0 1;
        height: 1;
        min-width: 10;
        text-align: center;
    }

    StatusBadge.-under-review {
        background: $muted;
        color: $text-muted;
    }

    StatusBadge.-planned {
        background: $info;
        color: $info-foreground;
    }

    StatusBadge.-in-progress {
        background: $primary;
        color: $primary-foreground;
    }

    StatusBadge.-done {
        background: $success;
        color: $success-foreground;
    }
    """

    def __init__(self, status: str, **kwargs) -> None:
        """Initialize the status badge.

        Args:
            status: The status value.
            **kwargs: Additional arguments.
        """
        label = ROADMAP_STATUS_LABELS.get(status, status.title())
        super().__init__(label, **kwargs)
        css_status = status.replace("_", "-")
        self.add_class(f"-{css_status}")


class ComplexityBadge(Static):
    """Badge for displaying feature complexity."""

    DEFAULT_CSS = """
    ComplexityBadge {
        padding: 0 1;
        height: 1;
        min-width: 6;
        text-align: center;
    }

    ComplexityBadge.-low {
        background: $success;
        color: $success-foreground;
    }

    ComplexityBadge.-medium {
        background: $warning;
        color: $warning-foreground;
    }

    ComplexityBadge.-high {
        background: $error;
        color: $error-foreground;
    }
    """

    def __init__(self, complexity: str, **kwargs) -> None:
        """Initialize the complexity badge.

        Args:
            complexity: The complexity value (low, medium, high).
            **kwargs: Additional arguments.
        """
        super().__init__(complexity.title(), **kwargs)
        self.add_class(f"-{complexity}")


class ImpactBadge(Static):
    """Badge for displaying feature impact."""

    DEFAULT_CSS = """
    ImpactBadge {
        padding: 0 1;
        height: 1;
        min-width: 8;
        text-align: center;
    }

    ImpactBadge.-low {
        background: $muted;
        color: $text-muted;
    }

    ImpactBadge.-medium {
        background: $info;
        color: $info-foreground;
    }

    ImpactBadge.-high {
        background: $success;
        color: $success-foreground;
    }
    """

    def __init__(self, impact: str, **kwargs) -> None:
        """Initialize the impact badge.

        Args:
            impact: The impact value (low, medium, high).
            **kwargs: Additional arguments.
        """
        super().__init__(f"{impact.title()} Impact", **kwargs)
        self.add_class(f"-{impact}")


class FeatureCard(Widget):
    """Card widget for displaying a roadmap feature."""

    DEFAULT_CSS = """
    FeatureCard {
        width: 100%;
        height: auto;
        min-height: 5;
        background: $surface;
        border: solid $border;
        padding: 1;
        margin-bottom: 1;
    }

    FeatureCard:hover {
        background: $surface-lighten-1;
    }

    FeatureCard:focus {
        border: solid $primary;
    }

    FeatureCard.-selected {
        border: solid $primary;
        background: $accent;
    }

    FeatureCard.-has-insight {
        border-left: tall $primary;
    }

    FeatureCard .feature-title {
        text-style: bold;
        color: $foreground;
        height: auto;
    }

    FeatureCard .feature-description {
        color: $text-muted;
        height: auto;
        margin-top: 1;
    }

    FeatureCard .badge-container {
        layout: horizontal;
        height: auto;
        margin-bottom: 1;
    }

    FeatureCard .badge-container > * {
        margin-right: 1;
    }

    FeatureCard .feature-footer {
        layout: horizontal;
        height: 3;
        margin-top: 1;
        align: left middle;
    }

    FeatureCard .feature-footer .spacer {
        width: 1fr;
    }

    FeatureCard .feature-footer Button {
        min-width: 8;
        height: 3;
    }
    """

    is_selected: bool = reactive(False)

    class Selected(Message):
        """Message sent when feature is selected."""

        def __init__(self, feature_id: str) -> None:
            self.feature_id = feature_id
            super().__init__()

    class ConvertToSpecRequested(Message):
        """Message sent when convert to spec is requested."""

        def __init__(self, feature_id: str) -> None:
            self.feature_id = feature_id
            super().__init__()

    class GoToTaskRequested(Message):
        """Message sent when go to task is requested."""

        def __init__(self, spec_id: str) -> None:
            self.spec_id = spec_id
            super().__init__()

    def __init__(
        self,
        feature: RoadmapFeature,
        is_selected: bool = False,
        has_competitor_insight: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the feature card.

        Args:
            feature: The feature data to display.
            is_selected: Whether this card is selected.
            has_competitor_insight: Whether feature has competitor insights.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.feature = feature
        self.is_selected = is_selected
        self._has_insight = has_competitor_insight or bool(feature.competitor_insight_ids)
        self.can_focus = True

    def compose(self) -> ComposeResult:
        """Compose the feature card content."""
        # Badge container
        with Horizontal(classes="badge-container"):
            yield PriorityBadge(self.feature.priority)
            yield ComplexityBadge(self.feature.complexity)
            yield ImpactBadge(self.feature.impact)
            if self._has_insight:
                yield Static("📈 Insight", classes="insight-badge")

        # Title
        yield Static(truncate_text(self.feature.title, 45), classes="feature-title")

        # Description
        if self.feature.description:
            yield Static(
                truncate_text(self.feature.description, 80),
                classes="feature-description",
            )

        # Footer with action button
        with Horizontal(classes="feature-footer"):
            yield Static("", classes="spacer")
            if self.feature.linked_spec_id:
                yield Button("Go to Task", id="btn-go-task", variant="default")
            elif self.feature.status != "done":
                yield Button("Build", id="btn-build", variant="primary")

    def on_mount(self) -> None:
        """Update classes on mount."""
        self._update_classes()

    def _update_classes(self) -> None:
        """Update CSS classes based on state."""
        self.set_class(self.is_selected, "-selected")
        self.set_class(self._has_insight, "-has-insight")

    def watch_is_selected(self, value: bool) -> None:
        """React to selection changes."""
        self.set_class(value, "-selected")

    def on_click(self) -> None:
        """Handle click - select the feature."""
        self.post_message(self.Selected(self.feature.id))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        event.stop()
        if event.button.id == "btn-build":
            self.post_message(self.ConvertToSpecRequested(self.feature.id))
        elif event.button.id == "btn-go-task" and self.feature.linked_spec_id:
            self.post_message(self.GoToTaskRequested(self.feature.linked_spec_id))


class PhaseCard(Widget):
    """Card widget for displaying a roadmap phase."""

    DEFAULT_CSS = """
    PhaseCard {
        width: 100%;
        height: auto;
        min-height: 8;
        background: $surface;
        border: solid $border;
        padding: 1;
        margin-bottom: 2;
    }

    PhaseCard.-first {
        border-top: tall $primary;
    }

    PhaseCard .phase-header {
        layout: horizontal;
        height: 3;
        margin-bottom: 1;
    }

    PhaseCard .phase-header .phase-icon {
        width: 3;
        content-align: center middle;
    }

    PhaseCard .phase-header .phase-title {
        width: 1fr;
        text-style: bold;
        content-align: left middle;
    }

    PhaseCard .phase-header .phase-status {
        width: auto;
    }

    PhaseCard .phase-description {
        color: $text-muted;
        margin-bottom: 1;
    }

    PhaseCard .features-header {
        text-style: bold;
        margin-top: 1;
        margin-bottom: 1;
    }

    PhaseCard .no-features {
        color: $text-muted;
        text-align: center;
        padding: 1;
    }
    """

    def __init__(
        self,
        phase: RoadmapPhase,
        features: List[RoadmapFeature],
        is_first: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the phase card.

        Args:
            phase: The phase data.
            features: Features in this phase.
            is_first: Whether this is the first phase.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.phase = phase
        self._features = features
        self._is_first = is_first

    def compose(self) -> ComposeResult:
        """Compose the phase card content."""
        # Header
        icon = PHASE_STATUS_ICONS.get(self.phase.status, "📋")
        with Horizontal(classes="phase-header"):
            yield Static(icon, classes="phase-icon")
            yield Static(self.phase.name, classes="phase-title")
            yield StatusBadge(self.phase.status, classes="phase-status")

        # Description
        if self.phase.description:
            yield Static(self.phase.description, classes="phase-description")

        # Features
        yield Static(f"Features ({len(self._features)})", classes="features-header")

        if self._features:
            for feature in self._features:
                yield FeatureCard(feature, id=f"feature-{feature.id}")
        else:
            yield Static("No features in this phase", classes="no-features")

    def on_mount(self) -> None:
        """Update classes on mount."""
        self.set_class(self._is_first, "-first")


class EmptyRoadmapState(Widget):
    """Empty state widget when no roadmap exists."""

    DEFAULT_CSS = """
    EmptyRoadmapState {
        width: 100%;
        height: 100%;
        content-align: center middle;
    }

    EmptyRoadmapState .empty-container {
        width: auto;
        max-width: 60;
        height: auto;
        background: $surface;
        border: solid $border;
        padding: 3;
        text-align: center;
    }

    EmptyRoadmapState .empty-icon {
        text-align: center;
        color: $text-muted;
        margin-bottom: 1;
    }

    EmptyRoadmapState .empty-title {
        text-style: bold;
        text-align: center;
        margin-bottom: 1;
    }

    EmptyRoadmapState .empty-description {
        color: $text-muted;
        text-align: center;
        margin-bottom: 2;
    }

    EmptyRoadmapState Button {
        margin: 0 auto;
    }
    """

    class GenerateRequested(Message):
        """Message sent when generate roadmap is requested."""

        pass

    def compose(self) -> ComposeResult:
        """Compose the empty state."""
        with Container(classes="empty-container"):
            yield Static("🗺️", classes="empty-icon")
            yield Static("No Roadmap Yet", classes="empty-title")
            yield Static(
                "Generate an AI-powered roadmap that understands your "
                "project's target audience and creates a strategic feature plan.",
                classes="empty-description",
            )
            yield Button(
                "✨ Generate Roadmap",
                id="btn-generate",
                variant="primary",
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press."""
        if event.button.id == "btn-generate":
            self.post_message(self.GenerateRequested())


class FeatureDetailPanel(Widget):
    """Side panel for displaying feature details."""

    DEFAULT_CSS = """
    FeatureDetailPanel {
        width: 40;
        height: 100%;
        background: $surface;
        border-left: solid $border;
        padding: 1;
        dock: right;
    }

    FeatureDetailPanel .panel-header {
        layout: horizontal;
        height: 3;
        border-bottom: solid $border;
        margin-bottom: 1;
    }

    FeatureDetailPanel .panel-header .panel-title {
        width: 1fr;
        text-style: bold;
        content-align: left middle;
    }

    FeatureDetailPanel .panel-header Button {
        width: auto;
    }

    FeatureDetailPanel .detail-section {
        margin-bottom: 2;
    }

    FeatureDetailPanel .section-title {
        text-style: bold;
        margin-bottom: 1;
    }

    FeatureDetailPanel .section-content {
        color: $text-muted;
    }

    FeatureDetailPanel .criteria-item {
        margin-left: 2;
        color: $text-muted;
    }

    FeatureDetailPanel .detail-badges {
        layout: horizontal;
        height: auto;
        margin-bottom: 1;
    }

    FeatureDetailPanel .detail-badges > * {
        margin-right: 1;
    }

    FeatureDetailPanel .panel-actions {
        height: 3;
        margin-top: 2;
        layout: horizontal;
    }

    FeatureDetailPanel .panel-actions Button {
        margin-right: 1;
    }
    """

    class CloseRequested(Message):
        """Message sent when panel close is requested."""

        pass

    class DeleteRequested(Message):
        """Message sent when delete is requested."""

        def __init__(self, feature_id: str) -> None:
            self.feature_id = feature_id
            super().__init__()

    def __init__(self, feature: RoadmapFeature, **kwargs) -> None:
        """Initialize the detail panel.

        Args:
            feature: The feature to display.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.feature = feature

    def compose(self) -> ComposeResult:
        """Compose the panel content."""
        # Header
        with Horizontal(classes="panel-header"):
            yield Static("Feature Details", classes="panel-title")
            yield Button("×", id="btn-close", variant="default")

        # Badges
        with Horizontal(classes="detail-badges"):
            yield PriorityBadge(self.feature.priority)
            yield StatusBadge(self.feature.status)
            yield ComplexityBadge(self.feature.complexity)
            yield ImpactBadge(self.feature.impact)

        # Title
        with Container(classes="detail-section"):
            yield Static("Title", classes="section-title")
            yield Static(self.feature.title, classes="section-content")

        # Description
        if self.feature.description:
            with Container(classes="detail-section"):
                yield Static("Description", classes="section-title")
                yield Static(self.feature.description, classes="section-content")

        # Rationale
        if self.feature.rationale:
            with Container(classes="detail-section"):
                yield Static("Rationale", classes="section-title")
                yield Static(self.feature.rationale, classes="section-content")

        # Acceptance Criteria
        if self.feature.acceptance_criteria:
            with Container(classes="detail-section"):
                yield Static(
                    f"Acceptance Criteria ({len(self.feature.acceptance_criteria)})",
                    classes="section-title",
                )
                for i, criteria in enumerate(self.feature.acceptance_criteria[:5], 1):
                    yield Static(f"• {criteria}", classes="criteria-item")
                if len(self.feature.acceptance_criteria) > 5:
                    yield Static(
                        f"  ... and {len(self.feature.acceptance_criteria) - 5} more",
                        classes="criteria-item",
                    )

        # Actions
        with Horizontal(classes="panel-actions"):
            if self.feature.linked_spec_id:
                yield Button("Go to Task", id="btn-go-task", variant="primary")
            elif self.feature.status != "done":
                yield Button("Build", id="btn-build", variant="primary")
            yield Button("Delete", id="btn-delete", variant="error")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-close":
            self.post_message(self.CloseRequested())
        elif event.button.id == "btn-delete":
            self.post_message(self.DeleteRequested(self.feature.id))
        elif event.button.id == "btn-build":
            self.post_message(FeatureCard.ConvertToSpecRequested(self.feature.id))
        elif event.button.id == "btn-go-task" and self.feature.linked_spec_id:
            self.post_message(FeatureCard.GoToTaskRequested(self.feature.linked_spec_id))


class RoadmapScreen(Screen):
    """Roadmap screen for viewing project roadmap.

    Provides views of the roadmap with features and milestones:
    - Kanban: Features organized by status columns
    - Phases: Features grouped by development phase
    - Features: All features in a list
    - Priorities: Features grouped by priority

    Attributes:
        roadmap: The roadmap data to display.
        selected_feature: Currently selected feature.
        active_tab: Currently active tab.
    """

    BINDINGS = [
        Binding("escape", "close_panel_or_exit", "Close/Exit", show=True),
        Binding("r", "refresh", "Refresh", show=True),
        Binding("a", "add_feature", "Add Feature", show=True),
        Binding("g", "generate", "Generate", show=True),
        Binding("up", "previous_feature", "Previous", show=False),
        Binding("down", "next_feature", "Next", show=False),
        Binding("enter", "select_feature", "Select", show=False),
        Binding("1", "switch_tab('kanban')", "Kanban", show=False),
        Binding("2", "switch_tab('phases')", "Phases", show=False),
        Binding("3", "switch_tab('features')", "Features", show=False),
        Binding("4", "switch_tab('priorities')", "Priorities", show=False),
    ]

    DEFAULT_CSS = """
    RoadmapScreen {
        layout: vertical;
        background: $background;
    }

    RoadmapScreen #roadmap-header {
        height: 3;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    RoadmapScreen #roadmap-header #header-title {
        width: 1fr;
        content-align: left middle;
        text-style: bold;
    }

    RoadmapScreen #roadmap-header .header-info {
        width: auto;
        content-align: right middle;
        color: $text-muted;
        margin-right: 2;
    }

    RoadmapScreen #roadmap-header .header-actions {
        width: auto;
        layout: horizontal;
    }

    RoadmapScreen #roadmap-header Button {
        margin-left: 1;
        min-width: 10;
    }

    RoadmapScreen #roadmap-content {
        height: 1fr;
    }

    RoadmapScreen TabbedContent {
        height: 100%;
    }

    RoadmapScreen TabPane {
        padding: 1;
    }

    RoadmapScreen .status-hint {
        height: 1;
        padding: 0 1;
        background: $surface;
        color: $text-muted;
        text-align: center;
    }

    RoadmapScreen .kanban-board {
        height: 100%;
        layout: horizontal;
    }

    RoadmapScreen .kanban-column {
        width: 1fr;
        height: 100%;
        min-width: 24;
        background: $surface;
        border: solid $border;
        margin-right: 1;
    }

    RoadmapScreen .kanban-column:last-of-type {
        margin-right: 0;
    }

    RoadmapScreen .kanban-column .column-header {
        height: 3;
        padding: 0 1;
        border-bottom: solid $border;
        layout: horizontal;
    }

    RoadmapScreen .kanban-column .column-title {
        width: 1fr;
        text-style: bold;
        content-align: left middle;
    }

    RoadmapScreen .kanban-column .column-count {
        width: auto;
        min-width: 3;
        height: 1;
        margin-top: 1;
        content-align: center middle;
        background: $muted;
        color: $text-muted;
        padding: 0 1;
    }

    RoadmapScreen .kanban-column .column-content {
        height: 1fr;
        padding: 1;
    }

    RoadmapScreen .priority-grid {
        layout: grid;
        grid-size: 2 2;
        grid-gutter: 1;
        height: 100%;
        padding: 1;
    }

    RoadmapScreen .priority-card {
        background: $surface;
        border: solid $border;
        padding: 1;
    }

    RoadmapScreen .priority-card .priority-header {
        layout: horizontal;
        height: 2;
        margin-bottom: 1;
    }

    RoadmapScreen .priority-card .priority-label {
        width: 1fr;
        text-style: bold;
    }

    RoadmapScreen .priority-card .priority-count {
        color: $text-muted;
    }
    """

    # Reactive state
    active_tab: str = reactive("kanban")
    selected_feature_id: Optional[str] = reactive(None)
    show_detail_panel: bool = reactive(False)

    class RefreshRequested(Message):
        """Message sent when refresh is requested."""

        pass

    class AddFeatureRequested(Message):
        """Message sent when add feature is requested."""

        pass

    class GenerateRequested(Message):
        """Message sent when generate roadmap is requested."""

        pass

    class GoToTaskRequested(Message):
        """Message sent when go to task is requested."""

        def __init__(self, spec_id: str) -> None:
            self.spec_id = spec_id
            super().__init__()

    class ConvertToSpecRequested(Message):
        """Message sent when convert to spec is requested."""

        def __init__(self, feature_id: str) -> None:
            self.feature_id = feature_id
            super().__init__()

    def __init__(
        self,
        roadmap: Optional[Roadmap] = None,
        project_id: Optional[str] = None,
        on_go_to_task: Optional[Callable[[str], None]] = None,
        on_refresh: Optional[Callable[[], None]] = None,
        on_generate: Optional[Callable[[], None]] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the roadmap screen.

        Args:
            roadmap: The roadmap data to display.
            project_id: The project ID.
            on_go_to_task: Callback when go to task is requested.
            on_refresh: Callback when refresh is requested.
            on_generate: Callback when generate is requested.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self._roadmap = roadmap
        self._project_id = project_id
        self._on_go_to_task = on_go_to_task
        self._on_refresh = on_refresh
        self._on_generate = on_generate

    @property
    def roadmap(self) -> Optional[Roadmap]:
        """Get the roadmap data."""
        return self._roadmap

    @roadmap.setter
    def roadmap(self, value: Optional[Roadmap]) -> None:
        """Set the roadmap data and refresh."""
        self._roadmap = value
        self.refresh()

    def _get_features_by_status(self) -> Dict[str, List[RoadmapFeature]]:
        """Group features by status.

        Returns:
            Dictionary of status -> features list.
        """
        if not self._roadmap:
            return {status: [] for status in ROADMAP_STATUS_COLUMNS}

        grouped: Dict[str, List[RoadmapFeature]] = {
            status: [] for status in ROADMAP_STATUS_COLUMNS
        }

        for feature in self._roadmap.features:
            if feature.status in grouped:
                grouped[feature.status].append(feature)

        return grouped

    def _get_features_by_phase(self, phase_id: str) -> List[RoadmapFeature]:
        """Get features for a specific phase.

        Args:
            phase_id: The phase ID.

        Returns:
            List of features in the phase.
        """
        if not self._roadmap:
            return []

        return [f for f in self._roadmap.features if f.phase_id == phase_id]

    def _get_features_by_priority(self) -> Dict[str, List[RoadmapFeature]]:
        """Group features by priority.

        Returns:
            Dictionary of priority -> features list.
        """
        if not self._roadmap:
            return {"must": [], "should": [], "could": [], "wont": []}

        grouped: Dict[str, List[RoadmapFeature]] = {
            "must": [],
            "should": [],
            "could": [],
            "wont": [],
        }

        for feature in self._roadmap.features:
            if feature.priority in grouped:
                grouped[feature.priority].append(feature)

        return grouped

    def _get_selected_feature(self) -> Optional[RoadmapFeature]:
        """Get the currently selected feature.

        Returns:
            Selected feature or None.
        """
        if not self._roadmap or not self.selected_feature_id:
            return None

        for feature in self._roadmap.features:
            if feature.id == self.selected_feature_id:
                return feature
        return None

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        if not self._roadmap:
            # Empty state
            yield EmptyRoadmapState(id="empty-state")
            return

        # Header
        with Container(id="roadmap-header"):
            yield Static(f"🗺️ {self._roadmap.project_name} Roadmap", id="header-title")
            yield Static(
                f"{len(self._roadmap.features)} features | {len(self._roadmap.phases)} phases",
                classes="header-info",
            )
            with Container(classes="header-actions"):
                yield Button("Refresh", id="btn-refresh", variant="default")
                yield Button("+ Feature", id="btn-add", variant="primary")

        # Main content with tabs
        with Container(id="roadmap-content"):
            with TabbedContent(id="roadmap-tabs"):
                # Kanban tab
                with TabPane("Kanban", id="tab-kanban"):
                    with VerticalScroll():
                        yield self._compose_kanban_view()

                # Phases tab
                with TabPane("Phases", id="tab-phases"):
                    with VerticalScroll():
                        yield self._compose_phases_view()

                # Features tab
                with TabPane("Features", id="tab-features"):
                    with VerticalScroll():
                        yield self._compose_features_view()

                # Priorities tab
                with TabPane("Priorities", id="tab-priorities"):
                    yield self._compose_priorities_view()

        # Status hint
        yield Static(
            "↑ ↓ Navigate | Enter Select | a Add | r Refresh | 1-4 Switch tabs",
            classes="status-hint",
        )

    def _compose_kanban_view(self) -> Widget:
        """Compose the Kanban view content."""
        features_by_status = self._get_features_by_status()

        board = Container(classes="kanban-board")
        for status in ROADMAP_STATUS_COLUMNS:
            features = features_by_status.get(status, [])
            label = ROADMAP_STATUS_LABELS.get(status, status.title())

            column = Container(classes="kanban-column", id=f"col-{status}")
            header = Container(classes="column-header")
            header.compose_add_child(Static(label, classes="column-title"))
            header.compose_add_child(Static(str(len(features)), classes="column-count"))
            column.compose_add_child(header)

            content = VerticalScroll(classes="column-content")
            for feature in features:
                content.compose_add_child(
                    FeatureCard(feature, id=f"feature-{feature.id}")
                )
            column.compose_add_child(content)
            board.compose_add_child(column)

        return board

    def _compose_phases_view(self) -> Widget:
        """Compose the phases view content."""
        container = Container()

        if self._roadmap:
            for i, phase in enumerate(self._roadmap.phases):
                features = self._get_features_by_phase(phase.id)
                container.compose_add_child(
                    PhaseCard(
                        phase,
                        features,
                        is_first=(i == 0),
                        id=f"phase-{phase.id}",
                    )
                )

        return container

    def _compose_features_view(self) -> Widget:
        """Compose the all features view content."""
        container = Container()

        if self._roadmap:
            for feature in self._roadmap.features:
                container.compose_add_child(
                    FeatureCard(feature, id=f"feature-{feature.id}")
                )

        return container

    def _compose_priorities_view(self) -> Widget:
        """Compose the priorities view content."""
        features_by_priority = self._get_features_by_priority()

        grid = Container(classes="priority-grid")

        for priority in ["must", "should", "could", "wont"]:
            features = features_by_priority.get(priority, [])
            label = ROADMAP_PRIORITY_LABELS.get(priority, priority.title())

            card = Container(classes="priority-card")
            header = Container(classes="priority-header")
            header.compose_add_child(PriorityBadge(priority, classes="priority-label"))
            header.compose_add_child(
                Static(f"{len(features)} features", classes="priority-count")
            )
            card.compose_add_child(header)

            scroll = VerticalScroll()
            for feature in features:
                scroll.compose_add_child(
                    FeatureCard(feature, id=f"feature-{feature.id}")
                )
            card.compose_add_child(scroll)
            grid.compose_add_child(card)

        return grid

    # ========================================
    # Actions
    # ========================================

    def action_close_panel_or_exit(self) -> None:
        """Close detail panel or exit screen."""
        if self.show_detail_panel:
            self.show_detail_panel = False
            self.selected_feature_id = None
            self._hide_detail_panel()
        else:
            self.app.pop_screen()

    def action_refresh(self) -> None:
        """Refresh the roadmap."""
        if self._on_refresh:
            self._on_refresh()
        self.post_message(self.RefreshRequested())
        self.notify("Refreshing roadmap...")

    def action_add_feature(self) -> None:
        """Add a new feature."""
        self.post_message(self.AddFeatureRequested())
        self.notify("Add feature dialog would open here")

    def action_generate(self) -> None:
        """Generate roadmap."""
        if self._on_generate:
            self._on_generate()
        self.post_message(self.GenerateRequested())

    def action_switch_tab(self, tab_id: str) -> None:
        """Switch to a specific tab.

        Args:
            tab_id: The tab to switch to.
        """
        self.active_tab = tab_id
        try:
            tabs = self.query_one("#roadmap-tabs", TabbedContent)
            tabs.active = f"tab-{tab_id}"
        except Exception:
            pass

    def action_previous_feature(self) -> None:
        """Select previous feature."""
        # Implementation for keyboard navigation
        pass

    def action_next_feature(self) -> None:
        """Select next feature."""
        # Implementation for keyboard navigation
        pass

    def action_select_feature(self) -> None:
        """Select the current feature."""
        if self.selected_feature_id:
            self.show_detail_panel = True
            self._show_detail_panel()

    # ========================================
    # Event Handlers
    # ========================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-refresh":
            self.action_refresh()
        elif event.button.id == "btn-add":
            self.action_add_feature()

    def on_feature_card_selected(self, event: FeatureCard.Selected) -> None:
        """Handle feature selection."""
        self.selected_feature_id = event.feature_id
        self.show_detail_panel = True
        self._show_detail_panel()

    def on_feature_card_convert_to_spec_requested(
        self, event: FeatureCard.ConvertToSpecRequested
    ) -> None:
        """Handle convert to spec request."""
        self.post_message(self.ConvertToSpecRequested(event.feature_id))
        self.notify(f"Converting feature to spec...")

    def on_feature_card_go_to_task_requested(
        self, event: FeatureCard.GoToTaskRequested
    ) -> None:
        """Handle go to task request."""
        if self._on_go_to_task:
            self._on_go_to_task(event.spec_id)
        self.post_message(self.GoToTaskRequested(event.spec_id))

    def on_empty_roadmap_state_generate_requested(
        self, event: EmptyRoadmapState.GenerateRequested
    ) -> None:
        """Handle generate roadmap request from empty state."""
        self.action_generate()

    def on_feature_detail_panel_close_requested(
        self, event: FeatureDetailPanel.CloseRequested
    ) -> None:
        """Handle detail panel close."""
        self.show_detail_panel = False
        self.selected_feature_id = None
        self._hide_detail_panel()

    def on_feature_detail_panel_delete_requested(
        self, event: FeatureDetailPanel.DeleteRequested
    ) -> None:
        """Handle feature delete request."""
        self.notify(f"Delete feature: {event.feature_id}")
        # Would trigger delete confirmation dialog

    # ========================================
    # Internal Methods
    # ========================================

    def _show_detail_panel(self) -> None:
        """Show the feature detail panel."""
        feature = self._get_selected_feature()
        if feature:
            try:
                # Remove existing panel if any
                self._hide_detail_panel()
                # Add new panel
                panel = FeatureDetailPanel(feature, id="detail-panel")
                self.mount(panel)
            except Exception:
                pass

    def _hide_detail_panel(self) -> None:
        """Hide the feature detail panel."""
        try:
            panel = self.query_one("#detail-panel", FeatureDetailPanel)
            panel.remove()
        except Exception:
            pass

    # ========================================
    # Public API
    # ========================================

    def set_roadmap(self, roadmap: Optional[Roadmap]) -> None:
        """Set the roadmap data.

        Args:
            roadmap: The roadmap data.
        """
        self._roadmap = roadmap
        self.refresh()

    def get_feature_count(self) -> int:
        """Get total feature count.

        Returns:
            Number of features.
        """
        if not self._roadmap:
            return 0
        return len(self._roadmap.features)

    def get_feature_count_by_status(self) -> Dict[str, int]:
        """Get feature counts by status.

        Returns:
            Dictionary of status -> count.
        """
        features_by_status = self._get_features_by_status()
        return {status: len(features) for status, features in features_by_status.items()}
