"""
Agent Tools Screen - MCP Server and AI agent configuration.

This screen provides MCP server and tool configuration for each agent phase.
Helps users understand what tools are available during different execution phases.
Shows per-project MCP configuration with toggles to enable/disable servers.

Equivalent to: apps/frontend/src/renderer/components/AgentTools.tsx
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Literal, Optional, Set

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, VerticalScroll
from textual.message import Message
from textual.reactive import reactive
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import (
    Button,
    Collapsible,
    Label,
    Static,
    Switch,
    TabbedContent,
    TabPane,
)


# Type aliases
AgentCategory = Literal["spec", "build", "qa", "utility", "ideation"]
ModelType = Literal["sonnet", "opus", "haiku"]
ThinkingLevel = Literal["none", "low", "medium", "high"]
SettingsSourceType = Literal["phase", "feature", "fixed"]


# Category metadata
CATEGORY_LABELS: Dict[str, str] = {
    "spec": "Spec Creation",
    "build": "Build",
    "qa": "QA",
    "utility": "Utility",
    "ideation": "Ideation",
}

CATEGORY_ICONS: Dict[str, str] = {
    "spec": "📝",
    "build": "🔨",
    "qa": "✅",
    "utility": "🔧",
    "ideation": "💡",
}

# MCP Server definitions
MCP_SERVERS: Dict[str, Dict[str, Any]] = {
    "context7": {
        "name": "Context7",
        "description": "Documentation lookup for libraries and frameworks",
        "icon": "🔍",
        "tools": ["mcp__context7__resolve-library-id", "mcp__context7__get-library-docs"],
    },
    "graphiti-memory": {
        "name": "Graphiti Memory",
        "description": "Knowledge graph for cross-session context",
        "icon": "🧠",
        "tools": [
            "mcp__graphiti-memory__search_nodes",
            "mcp__graphiti-memory__search_facts",
            "mcp__graphiti-memory__add_episode",
            "mcp__graphiti-memory__get_episodes",
            "mcp__graphiti-memory__get_entity_edge",
        ],
    },
    "auto-claude": {
        "name": "Auto-Claude Tools",
        "description": "Build progress tracking, session context",
        "icon": "📋",
        "tools": [
            "mcp__auto-claude__update_subtask_status",
            "mcp__auto-claude__get_build_progress",
            "mcp__auto-claude__record_discovery",
            "mcp__auto-claude__record_gotcha",
            "mcp__auto-claude__get_session_context",
            "mcp__auto-claude__update_qa_status",
        ],
    },
    "linear": {
        "name": "Linear",
        "description": "Project management via Linear API",
        "icon": "📊",
        "tools": [
            "mcp__linear-server__list_teams",
            "mcp__linear-server__list_projects",
            "mcp__linear-server__list_issues",
            "mcp__linear-server__create_issue",
            "mcp__linear-server__update_issue",
        ],
    },
    "electron": {
        "name": "Electron MCP",
        "description": "Desktop app automation via Chrome DevTools Protocol",
        "icon": "🖥️",
        "tools": [
            "mcp__electron__get_electron_window_info",
            "mcp__electron__take_screenshot",
            "mcp__electron__send_command_to_electron",
            "mcp__electron__read_electron_logs",
        ],
    },
    "puppeteer": {
        "name": "Puppeteer MCP",
        "description": "Web browser automation for web frontends",
        "icon": "🌐",
        "tools": [
            "mcp__puppeteer__puppeteer_connect_active_tab",
            "mcp__puppeteer__puppeteer_navigate",
            "mcp__puppeteer__puppeteer_screenshot",
            "mcp__puppeteer__puppeteer_click",
            "mcp__puppeteer__puppeteer_fill",
            "mcp__puppeteer__puppeteer_select",
            "mcp__puppeteer__puppeteer_hover",
            "mcp__puppeteer__puppeteer_evaluate",
        ],
    },
}

# All available MCP servers
ALL_MCP_SERVERS = list(MCP_SERVERS.keys())


@dataclass
class SettingsSource:
    """Settings source configuration for an agent."""

    type: SettingsSourceType
    phase: Optional[str] = None
    feature: Optional[str] = None
    model: Optional[ModelType] = None
    thinking: Optional[ThinkingLevel] = None


@dataclass
class AgentConfig:
    """Configuration for an AI agent."""

    id: str
    label: str
    description: str
    category: AgentCategory
    tools: List[str] = field(default_factory=list)
    mcp_servers: List[str] = field(default_factory=list)
    mcp_optional: List[str] = field(default_factory=list)
    settings_source: Optional[SettingsSource] = None


@dataclass
class AgentMcpOverride:
    """MCP override configuration for an agent."""

    add: List[str] = field(default_factory=list)
    remove: List[str] = field(default_factory=list)


@dataclass
class McpServerState:
    """State of MCP servers for a project."""

    context7_enabled: bool = True
    graphiti_enabled: bool = False
    linear_mcp_enabled: bool = False
    electron_enabled: bool = False
    puppeteer_enabled: bool = False


@dataclass
class CustomMcpServer:
    """Custom MCP server configuration."""

    id: str
    name: str
    type: Literal["command", "url"]
    command: Optional[str] = None
    args: Optional[List[str]] = None
    url: Optional[str] = None
    description: Optional[str] = None


# Agent configurations - mirrors AGENT_CONFIGS from backend
AGENT_CONFIGS: Dict[str, AgentConfig] = {
    # Spec Creation Phases
    "spec_gatherer": AgentConfig(
        id="spec_gatherer",
        label="Spec Gatherer",
        description="Collects initial requirements from user",
        category="spec",
        tools=["Read", "Glob", "Grep", "WebFetch", "WebSearch"],
        mcp_servers=[],
        settings_source=SettingsSource(type="phase", phase="spec"),
    ),
    "spec_researcher": AgentConfig(
        id="spec_researcher",
        label="Spec Researcher",
        description="Validates external integrations and APIs",
        category="spec",
        tools=["Read", "Glob", "Grep", "WebFetch", "WebSearch"],
        mcp_servers=["context7"],
        settings_source=SettingsSource(type="phase", phase="spec"),
    ),
    "spec_writer": AgentConfig(
        id="spec_writer",
        label="Spec Writer",
        description="Creates the spec.md document",
        category="spec",
        tools=["Read", "Glob", "Grep", "Write", "Edit", "Bash"],
        mcp_servers=[],
        settings_source=SettingsSource(type="phase", phase="spec"),
    ),
    "spec_critic": AgentConfig(
        id="spec_critic",
        label="Spec Critic",
        description="Self-critique using deep analysis",
        category="spec",
        tools=["Read", "Glob", "Grep"],
        mcp_servers=[],
        settings_source=SettingsSource(type="phase", phase="spec"),
    ),
    "spec_discovery": AgentConfig(
        id="spec_discovery",
        label="Spec Discovery",
        description="Initial project discovery and analysis",
        category="spec",
        tools=["Read", "Glob", "Grep", "WebFetch", "WebSearch"],
        mcp_servers=[],
        settings_source=SettingsSource(type="phase", phase="spec"),
    ),
    "spec_context": AgentConfig(
        id="spec_context",
        label="Spec Context",
        description="Builds context from existing codebase",
        category="spec",
        tools=["Read", "Glob", "Grep"],
        mcp_servers=[],
        settings_source=SettingsSource(type="phase", phase="spec"),
    ),
    "spec_validation": AgentConfig(
        id="spec_validation",
        label="Spec Validation",
        description="Validates spec completeness and quality",
        category="spec",
        tools=["Read", "Glob", "Grep"],
        mcp_servers=[],
        settings_source=SettingsSource(type="phase", phase="spec"),
    ),
    # Build Phases
    "planner": AgentConfig(
        id="planner",
        label="Planner",
        description="Creates implementation plan with subtasks",
        category="build",
        tools=["Read", "Glob", "Grep", "Write", "Edit", "Bash", "WebFetch", "WebSearch"],
        mcp_servers=["context7", "graphiti-memory", "auto-claude"],
        mcp_optional=["linear"],
        settings_source=SettingsSource(type="phase", phase="planning"),
    ),
    "coder": AgentConfig(
        id="coder",
        label="Coder",
        description="Implements individual subtasks",
        category="build",
        tools=["Read", "Glob", "Grep", "Write", "Edit", "Bash", "WebFetch", "WebSearch"],
        mcp_servers=["context7", "graphiti-memory", "auto-claude"],
        mcp_optional=["linear"],
        settings_source=SettingsSource(type="phase", phase="coding"),
    ),
    # QA Phases
    "qa_reviewer": AgentConfig(
        id="qa_reviewer",
        label="QA Reviewer",
        description="Validates acceptance criteria",
        category="qa",
        tools=["Read", "Glob", "Grep", "Bash", "WebFetch", "WebSearch"],
        mcp_servers=["context7", "graphiti-memory", "auto-claude"],
        mcp_optional=["linear", "electron", "puppeteer"],
        settings_source=SettingsSource(type="phase", phase="qa"),
    ),
    "qa_fixer": AgentConfig(
        id="qa_fixer",
        label="QA Fixer",
        description="Fixes QA-reported issues",
        category="qa",
        tools=["Read", "Glob", "Grep", "Write", "Edit", "Bash", "WebFetch", "WebSearch"],
        mcp_servers=["context7", "graphiti-memory", "auto-claude"],
        mcp_optional=["linear", "electron", "puppeteer"],
        settings_source=SettingsSource(type="phase", phase="qa"),
    ),
    # Utility Phases
    "pr_reviewer": AgentConfig(
        id="pr_reviewer",
        label="PR Reviewer",
        description="Reviews GitHub pull requests",
        category="utility",
        tools=["Read", "Glob", "Grep", "WebFetch", "WebSearch"],
        mcp_servers=["context7"],
        settings_source=SettingsSource(type="feature", feature="githubPrs"),
    ),
    "commit_message": AgentConfig(
        id="commit_message",
        label="Commit Message",
        description="Generates commit messages",
        category="utility",
        tools=[],
        mcp_servers=[],
        settings_source=SettingsSource(type="feature", feature="utility"),
    ),
    "merge_resolver": AgentConfig(
        id="merge_resolver",
        label="Merge Resolver",
        description="Resolves merge conflicts",
        category="utility",
        tools=[],
        mcp_servers=[],
        settings_source=SettingsSource(type="feature", feature="utility"),
    ),
    "insights": AgentConfig(
        id="insights",
        label="Insights",
        description="Extracts code insights",
        category="utility",
        tools=["Read", "Glob", "Grep", "WebFetch", "WebSearch"],
        mcp_servers=[],
        settings_source=SettingsSource(type="feature", feature="insights"),
    ),
    "analysis": AgentConfig(
        id="analysis",
        label="Analysis",
        description="Codebase analysis with context lookup",
        category="utility",
        tools=["Read", "Glob", "Grep", "WebFetch", "WebSearch"],
        mcp_servers=["context7"],
        settings_source=SettingsSource(type="feature", feature="insights"),
    ),
    "batch_analysis": AgentConfig(
        id="batch_analysis",
        label="Batch Analysis",
        description="Batch processing of issues or items",
        category="utility",
        tools=["Read", "Glob", "Grep", "WebFetch", "WebSearch"],
        mcp_servers=[],
        settings_source=SettingsSource(type="feature", feature="githubIssues"),
    ),
    # Ideation & Roadmap
    "ideation": AgentConfig(
        id="ideation",
        label="Ideation",
        description="Generates feature ideas",
        category="ideation",
        tools=["Read", "Glob", "Grep", "WebFetch", "WebSearch"],
        mcp_servers=[],
        settings_source=SettingsSource(type="feature", feature="ideation"),
    ),
    "roadmap_discovery": AgentConfig(
        id="roadmap_discovery",
        label="Roadmap Discovery",
        description="Discovers roadmap items",
        category="ideation",
        tools=["Read", "Glob", "Grep", "WebFetch", "WebSearch"],
        mcp_servers=["context7"],
        settings_source=SettingsSource(type="feature", feature="roadmap"),
    ),
}


def get_model_label(model: Optional[str]) -> str:
    """Get display label for model."""
    labels = {
        "sonnet": "Sonnet",
        "opus": "Opus",
        "haiku": "Haiku",
    }
    return labels.get(model or "sonnet", model or "Unknown")


def get_thinking_label(thinking: Optional[str]) -> str:
    """Get display label for thinking level."""
    labels = {
        "none": "None",
        "low": "Low",
        "medium": "Medium",
        "high": "High",
    }
    return labels.get(thinking or "none", thinking or "None")


class McpServerBadge(Static):
    """Badge showing MCP server status."""

    DEFAULT_CSS = """
    McpServerBadge {
        width: auto;
        height: 1;
        padding: 0 1;
        margin-right: 1;
    }

    McpServerBadge.-enabled {
        background: $success 20%;
        color: $success;
    }

    McpServerBadge.-disabled {
        background: $muted;
        color: $text-muted;
        text-style: strike;
    }

    McpServerBadge.-added {
        background: $primary 20%;
        color: $primary;
    }
    """

    def __init__(
        self,
        server_id: str,
        is_enabled: bool = True,
        is_added: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the badge."""
        server_info = MCP_SERVERS.get(server_id, {"name": server_id, "icon": "🔌"})
        label = f"{server_info.get('icon', '🔌')} {server_info.get('name', server_id)}"
        super().__init__(label, **kwargs)
        if is_added:
            self.add_class("-added")
        elif is_enabled:
            self.add_class("-enabled")
        else:
            self.add_class("-disabled")


class ToolBadge(Static):
    """Badge showing a tool."""

    DEFAULT_CSS = """
    ToolBadge {
        width: auto;
        height: 1;
        padding: 0 1;
        margin-right: 1;
        background: $muted;
    }
    """


class AgentCard(Widget):
    """Card showing agent configuration."""

    DEFAULT_CSS = """
    AgentCard {
        width: 100%;
        height: auto;
        min-height: 5;
        padding: 1;
        margin-bottom: 1;
        background: $surface;
        border: solid $border;
    }

    AgentCard:hover {
        border: solid $primary;
    }

    AgentCard .agent-header {
        layout: horizontal;
        height: 1;
        margin-bottom: 1;
    }

    AgentCard .agent-icon {
        width: 3;
    }

    AgentCard .agent-name {
        width: 1fr;
        text-style: bold;
    }

    AgentCard .agent-badges {
        width: auto;
        layout: horizontal;
    }

    AgentCard .model-badge {
        width: auto;
        padding: 0 1;
        margin-left: 1;
        background: $secondary 20%;
        color: $secondary;
    }

    AgentCard .agent-description {
        height: 1;
        color: $text-muted;
        margin-bottom: 1;
    }

    AgentCard .mcp-section {
        margin-top: 1;
    }

    AgentCard .mcp-section-title {
        height: 1;
        color: $text-muted;
        text-style: bold;
        text-transform: uppercase;
        margin-bottom: 1;
    }

    AgentCard .mcp-servers {
        layout: horizontal;
        height: auto;
    }

    AgentCard .tools-section {
        margin-top: 1;
    }

    AgentCard .tools-section-title {
        height: 1;
        color: $text-muted;
        text-style: bold;
        text-transform: uppercase;
        margin-bottom: 1;
    }

    AgentCard .tools-list {
        layout: horizontal;
        height: auto;
    }

    AgentCard .mcp-count {
        width: auto;
        color: $text-muted;
    }

    AgentCard .expand-button {
        width: auto;
        height: 1;
        background: transparent;
        border: none;
        color: $primary;
        padding: 0;
    }
    """

    is_expanded: bool = reactive(False)

    class McpToggled(Message):
        """Message sent when MCP toggle is requested."""

        def __init__(self, agent_id: str, mcp_id: str, action: str) -> None:
            """Initialize the message.

            Args:
                agent_id: Agent ID.
                mcp_id: MCP server ID.
                action: Either "add" or "remove".
            """
            self.agent_id = agent_id
            self.mcp_id = mcp_id
            self.action = action
            super().__init__()

    def __init__(
        self,
        config: AgentConfig,
        model: str = "sonnet",
        thinking: str = "none",
        overrides: Optional[AgentMcpOverride] = None,
        mcp_server_states: Optional[McpServerState] = None,
        **kwargs,
    ) -> None:
        """Initialize the agent card."""
        super().__init__(**kwargs)
        self._config = config
        self._model = model
        self._thinking = thinking
        self._overrides = overrides or AgentMcpOverride()
        self._mcp_states = mcp_server_states or McpServerState()

    @property
    def effective_mcps(self) -> List[str]:
        """Get effective MCPs after overrides."""
        defaults = self._config.mcp_servers + self._config.mcp_optional
        added = self._overrides.add
        removed = self._overrides.remove

        combined = list(set(defaults + added))
        return [mcp for mcp in combined if mcp not in removed]

    @property
    def removed_mcps(self) -> List[str]:
        """Get MCPs that were removed from defaults."""
        defaults = self._config.mcp_servers + self._config.mcp_optional
        return [mcp for mcp in defaults if mcp in self._overrides.remove]

    def compose(self) -> ComposeResult:
        """Compose the agent card."""
        icon = CATEGORY_ICONS.get(self._config.category, "🤖")

        with Horizontal(classes="agent-header"):
            yield Static(icon, classes="agent-icon")
            yield Static(self._config.label, classes="agent-name")
            with Horizontal(classes="agent-badges"):
                yield Static(get_model_label(self._model), classes="model-badge")
                yield Static(get_thinking_label(self._thinking), classes="model-badge")

        yield Static(self._config.description, classes="agent-description")

        # Show MCP count and expand toggle
        mcp_count = len(self.effective_mcps)
        with Horizontal(classes="mcp-section"):
            yield Static(f"{mcp_count} MCP servers", classes="mcp-count")
            label = "▼" if self.is_expanded else "▶"
            yield Button(label, id="btn-expand", classes="expand-button")

        # Expanded content
        if self.is_expanded:
            # MCP Servers
            if self.effective_mcps or self.removed_mcps:
                with Container(classes="mcp-section"):
                    yield Static("MCP SERVERS", classes="mcp-section-title")
                    with Horizontal(classes="mcp-servers"):
                        for mcp_id in self.effective_mcps:
                            is_added = mcp_id not in (self._config.mcp_servers + self._config.mcp_optional)
                            yield McpServerBadge(
                                mcp_id,
                                is_enabled=True,
                                is_added=is_added,
                            )
                        for mcp_id in self.removed_mcps:
                            yield McpServerBadge(mcp_id, is_enabled=False)

            # Tools
            if self._config.tools:
                with Container(classes="tools-section"):
                    yield Static("AVAILABLE TOOLS", classes="tools-section-title")
                    with Horizontal(classes="tools-list"):
                        for tool in self._config.tools:
                            yield ToolBadge(tool)
            else:
                with Container(classes="tools-section"):
                    yield Static("AVAILABLE TOOLS", classes="tools-section-title")
                    yield Static("Text-only (no tools)", classes="mcp-count")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-expand":
            self.is_expanded = not self.is_expanded
            self.refresh(recompose=True)


class McpServerToggle(Widget):
    """Toggle for an MCP server."""

    DEFAULT_CSS = """
    McpServerToggle {
        width: 100%;
        height: 3;
        padding: 0 1;
        border-bottom: solid $border;
    }

    McpServerToggle:last-of-type {
        border-bottom: none;
    }

    McpServerToggle .toggle-row {
        layout: horizontal;
        height: 100%;
    }

    McpServerToggle .toggle-icon {
        width: 3;
        content-align: left middle;
    }

    McpServerToggle .toggle-info {
        width: 1fr;
        height: 100%;
    }

    McpServerToggle .toggle-name {
        text-style: bold;
    }

    McpServerToggle .toggle-description {
        color: $text-muted;
    }

    McpServerToggle .toggle-switch {
        width: auto;
        content-align: right middle;
    }

    McpServerToggle.-disabled {
        opacity: 0.5;
    }
    """

    class Toggled(Message):
        """Message sent when server is toggled."""

        def __init__(self, server_id: str, enabled: bool) -> None:
            self.server_id = server_id
            self.enabled = enabled
            super().__init__()

    def __init__(
        self,
        server_id: str,
        is_enabled: bool = True,
        is_configurable: bool = True,
        reason: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Initialize the toggle."""
        super().__init__(**kwargs)
        self._server_id = server_id
        self._is_enabled = is_enabled
        self._is_configurable = is_configurable
        self._reason = reason
        if not is_configurable:
            self.add_class("-disabled")

    def compose(self) -> ComposeResult:
        """Compose the toggle."""
        server_info = MCP_SERVERS.get(
            self._server_id,
            {"name": self._server_id, "icon": "🔌", "description": "Unknown server"},
        )

        with Horizontal(classes="toggle-row"):
            yield Static(server_info.get("icon", "🔌"), classes="toggle-icon")
            with Container(classes="toggle-info"):
                yield Static(server_info.get("name", self._server_id), classes="toggle-name")
                desc = self._reason or server_info.get("description", "")
                yield Static(desc, classes="toggle-description")
            with Container(classes="toggle-switch"):
                yield Switch(
                    value=self._is_enabled,
                    id=f"switch-{self._server_id}",
                    disabled=not self._is_configurable,
                )

    def on_switch_changed(self, event: Switch.Changed) -> None:
        """Handle switch change."""
        self._is_enabled = event.value
        self.post_message(self.Toggled(self._server_id, event.value))


class CategorySection(Widget):
    """Collapsible section for agent category."""

    DEFAULT_CSS = """
    CategorySection {
        width: 100%;
        height: auto;
        margin-bottom: 1;
    }

    CategorySection .category-header {
        layout: horizontal;
        height: 2;
        padding: 0 1;
        background: $surface;
        border: solid $border;
    }

    CategorySection .category-header:hover {
        background: $surface-lighten-1;
    }

    CategorySection .category-icon {
        width: 3;
        content-align: left middle;
    }

    CategorySection .category-label {
        width: 1fr;
        content-align: left middle;
        text-style: bold;
    }

    CategorySection .category-count {
        width: auto;
        content-align: right middle;
        color: $text-muted;
    }

    CategorySection .category-expand {
        width: 3;
        content-align: center middle;
        color: $text-muted;
    }

    CategorySection .category-content {
        padding: 1;
    }

    CategorySection .agents-grid {
        height: auto;
    }
    """

    is_expanded: bool = reactive(True)

    class ToggleExpanded(Message):
        """Message sent when expand is toggled."""

        def __init__(self, category: str, expanded: bool) -> None:
            self.category = category
            self.expanded = expanded
            super().__init__()

    def __init__(
        self,
        category: str,
        agents: List[AgentConfig],
        mcp_states: Optional[McpServerState] = None,
        overrides: Optional[Dict[str, AgentMcpOverride]] = None,
        expanded: bool = True,
        **kwargs,
    ) -> None:
        """Initialize the category section."""
        super().__init__(**kwargs)
        self._category = category
        self._agents = agents
        self._mcp_states = mcp_states or McpServerState()
        self._overrides = overrides or {}
        self.is_expanded = expanded

    def compose(self) -> ComposeResult:
        """Compose the category section."""
        icon = CATEGORY_ICONS.get(self._category, "📦")
        label = CATEGORY_LABELS.get(self._category, self._category.title())
        count = len(self._agents)

        # Header
        with Horizontal(classes="category-header", id=f"header-{self._category}"):
            yield Static(icon, classes="category-icon")
            yield Static(label, classes="category-label")
            yield Static(f"({count} agents)", classes="category-count")
            expand_icon = "▼" if self.is_expanded else "▶"
            yield Static(expand_icon, classes="category-expand")

        # Content
        if self.is_expanded:
            with Container(classes="category-content"):
                with Container(classes="agents-grid"):
                    for agent in self._agents:
                        override = self._overrides.get(agent.id)
                        yield AgentCard(
                            config=agent,
                            model="sonnet",  # Default, should come from settings
                            thinking="none",  # Default, should come from settings
                            overrides=override,
                            mcp_server_states=self._mcp_states,
                            id=f"agent-{agent.id}",
                        )

    def on_click(self, event: Any) -> None:
        """Handle click on header."""
        # Check if click was on header
        try:
            header = self.query_one(f"#header-{self._category}")
            # If click is within header bounds, toggle
            if hasattr(event, "y") and event.y <= 2:
                self.is_expanded = not self.is_expanded
                self.post_message(self.ToggleExpanded(self._category, self.is_expanded))
                self.refresh(recompose=True)
        except Exception:
            pass


class McpConfigSection(Container):
    """Section for MCP server configuration."""

    DEFAULT_CSS = """
    McpConfigSection {
        width: 100%;
        height: auto;
        padding: 1;
        background: $surface;
        border: solid $border;
        margin-bottom: 1;
    }

    McpConfigSection .config-header {
        layout: horizontal;
        height: 2;
        margin-bottom: 1;
    }

    McpConfigSection .config-title {
        width: 1fr;
        text-style: bold;
    }

    McpConfigSection .config-hint {
        width: auto;
        color: $text-muted;
    }

    McpConfigSection .server-list {
        height: auto;
    }

    McpConfigSection .section-divider {
        height: 1;
        margin-top: 1;
        margin-bottom: 1;
        border-top: solid $border;
    }

    McpConfigSection .section-label {
        height: 1;
        color: $text-muted;
        text-style: bold;
        text-transform: uppercase;
        margin-bottom: 1;
    }

    McpConfigSection .always-enabled {
        opacity: 0.6;
    }
    """

    class ServerToggled(Message):
        """Message sent when a server is toggled."""

        def __init__(self, server_id: str, enabled: bool) -> None:
            self.server_id = server_id
            self.enabled = enabled
            super().__init__()

    def __init__(
        self,
        mcp_states: Optional[McpServerState] = None,
        graphiti_configured: bool = False,
        linear_configured: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the config section."""
        super().__init__(**kwargs)
        self._mcp_states = mcp_states or McpServerState()
        self._graphiti_configured = graphiti_configured
        self._linear_configured = linear_configured

    def compose(self) -> ComposeResult:
        """Compose the config section."""
        with Horizontal(classes="config-header"):
            yield Static("MCP Server Configuration", classes="config-title")
            yield Static("Toggle servers for this project", classes="config-hint")

        with Container(classes="server-list"):
            # Context7
            yield McpServerToggle(
                "context7",
                is_enabled=self._mcp_states.context7_enabled,
                is_configurable=True,
            )

            # Graphiti Memory
            graphiti_reason = None if self._graphiti_configured else "Not configured"
            yield McpServerToggle(
                "graphiti-memory",
                is_enabled=self._mcp_states.graphiti_enabled and self._graphiti_configured,
                is_configurable=self._graphiti_configured,
                reason=graphiti_reason,
            )

            # Linear
            linear_reason = None if self._linear_configured else "Not configured"
            yield McpServerToggle(
                "linear",
                is_enabled=self._mcp_states.linear_mcp_enabled and self._linear_configured,
                is_configurable=self._linear_configured,
                reason=linear_reason,
            )

            # Browser Automation Section
            yield Static("", classes="section-divider")
            yield Static("BROWSER AUTOMATION", classes="section-label")

            yield McpServerToggle(
                "electron",
                is_enabled=self._mcp_states.electron_enabled,
                is_configurable=True,
            )

            yield McpServerToggle(
                "puppeteer",
                is_enabled=self._mcp_states.puppeteer_enabled,
                is_configurable=True,
            )

            # Always-enabled servers
            yield Static("", classes="section-divider")
            with Container(classes="always-enabled"):
                yield McpServerToggle(
                    "auto-claude",
                    is_enabled=True,
                    is_configurable=False,
                    reason="Always enabled",
                )

    def on_mcp_server_toggle_toggled(self, event: McpServerToggle.Toggled) -> None:
        """Handle server toggle."""
        self.post_message(self.ServerToggled(event.server_id, event.enabled))


class EmptyAgentToolsState(Widget):
    """Empty state when no project is selected."""

    DEFAULT_CSS = """
    EmptyAgentToolsState {
        width: 100%;
        height: 100%;
        content-align: center middle;
        padding: 4;
    }

    EmptyAgentToolsState .empty-container {
        width: 60;
        height: auto;
        padding: 2;
        background: $surface;
        border: solid $border;
        content-align: center middle;
    }

    EmptyAgentToolsState .empty-icon {
        text-align: center;
        margin-bottom: 1;
    }

    EmptyAgentToolsState .empty-title {
        text-align: center;
        text-style: bold;
        margin-bottom: 1;
    }

    EmptyAgentToolsState .empty-description {
        text-align: center;
        color: $text-muted;
    }
    """

    def __init__(self, message: str = "No Project Selected", description: str = "", **kwargs) -> None:
        """Initialize the empty state."""
        super().__init__(**kwargs)
        self._message = message
        self._description = description

    def compose(self) -> ComposeResult:
        """Compose the empty state."""
        with Container(classes="empty-container"):
            yield Static("🔧", classes="empty-icon")
            yield Static(self._message, classes="empty-title")
            if self._description:
                yield Static(self._description, classes="empty-description")


class AgentToolsScreen(Screen):
    """Agent Tools screen for configuring MCP servers and AI agent tools.

    Provides MCP server configuration for each project:
    - Toggle servers on/off
    - View agent configurations by category
    - See which tools each agent has access to

    Supports keyboard navigation:
    - Tab: Switch between fields
    - 1-5: Toggle category sections
    - Escape: Close
    """

    BINDINGS = [
        Binding("escape", "close", "Close", show=True),
        Binding("1", "toggle_category('spec')", "Spec", show=False),
        Binding("2", "toggle_category('build')", "Build", show=False),
        Binding("3", "toggle_category('qa')", "QA", show=False),
        Binding("4", "toggle_category('utility')", "Utility", show=False),
        Binding("5", "toggle_category('ideation')", "Ideation", show=False),
        Binding("ctrl+r", "refresh", "Refresh", show=True),
    ]

    DEFAULT_CSS = """
    AgentToolsScreen {
        layout: vertical;
        background: $background;
    }

    AgentToolsScreen #agent-tools-header {
        height: 4;
        padding: 1;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    AgentToolsScreen .header-icon {
        width: 4;
        height: 2;
        background: $primary 20%;
        content-align: center middle;
    }

    AgentToolsScreen .header-info {
        width: 1fr;
        margin-left: 1;
    }

    AgentToolsScreen .header-title {
        text-style: bold;
    }

    AgentToolsScreen .header-subtitle {
        color: $text-muted;
    }

    AgentToolsScreen .header-stats {
        width: auto;
        content-align: right middle;
        color: $text-muted;
    }

    AgentToolsScreen #agent-tools-content {
        height: 1fr;
    }

    AgentToolsScreen .content-scroll {
        padding: 1;
    }

    AgentToolsScreen .project-name {
        color: $text-muted;
    }
    """

    # Reactive state
    expanded_categories: Set[str] = reactive(set)

    class Closed(Message):
        """Message sent when screen is closed."""

        pass

    class McpServerChanged(Message):
        """Message sent when MCP server setting changes."""

        def __init__(self, server_id: str, enabled: bool) -> None:
            self.server_id = server_id
            self.enabled = enabled
            super().__init__()

    def __init__(
        self,
        project_id: Optional[str] = None,
        project_name: Optional[str] = None,
        mcp_states: Optional[McpServerState] = None,
        overrides: Optional[Dict[str, AgentMcpOverride]] = None,
        graphiti_configured: bool = False,
        linear_configured: bool = False,
        on_close: Optional[Callable[[], None]] = None,
        on_server_toggle: Optional[Callable[[str, bool], None]] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the agent tools screen.

        Args:
            project_id: Current project ID.
            project_name: Current project name.
            mcp_states: MCP server states.
            overrides: Agent MCP overrides.
            graphiti_configured: Whether Graphiti is configured.
            linear_configured: Whether Linear is configured.
            on_close: Callback when closed.
            on_server_toggle: Callback when server is toggled.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self._project_id = project_id
        self._project_name = project_name
        self._mcp_states = mcp_states or McpServerState()
        self._overrides = overrides or {}
        self._graphiti_configured = graphiti_configured
        self._linear_configured = linear_configured
        self._on_close = on_close
        self._on_server_toggle = on_server_toggle
        # Default expanded categories
        self.expanded_categories = {"spec", "build", "qa"}

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        # Header
        with Container(id="agent-tools-header"):
            yield Static("🔧", classes="header-icon")
            with Container(classes="header-info"):
                with Horizontal():
                    yield Static("MCP Server Overview", classes="header-title")
                    if self._project_name:
                        yield Static(f" for {self._project_name}", classes="project-name")
                yield Static(
                    "Configure MCP servers and view agent tools",
                    classes="header-subtitle",
                )
            if self._mcp_states:
                enabled_count = self._count_enabled_servers()
                yield Static(f"{enabled_count} servers enabled", classes="header-stats")

        # Content
        with Container(id="agent-tools-content"):
            # Show empty state if no project
            if not self._project_id:
                yield EmptyAgentToolsState(
                    message="No Project Selected",
                    description="Select a project to configure\nMCP servers and view agent tools.",
                )
                return

            with VerticalScroll(classes="content-scroll"):
                # MCP Configuration Section
                yield McpConfigSection(
                    mcp_states=self._mcp_states,
                    graphiti_configured=self._graphiti_configured,
                    linear_configured=self._linear_configured,
                    id="mcp-config",
                )

                # Agent Categories
                agents_by_category = self._group_agents_by_category()
                for category in ["spec", "build", "qa", "utility", "ideation"]:
                    agents = agents_by_category.get(category, [])
                    if agents:
                        yield CategorySection(
                            category=category,
                            agents=agents,
                            mcp_states=self._mcp_states,
                            overrides=self._overrides,
                            expanded=category in self.expanded_categories,
                            id=f"category-{category}",
                        )

    def _count_enabled_servers(self) -> int:
        """Count enabled MCP servers."""
        count = 1  # auto-claude always enabled
        if self._mcp_states.context7_enabled:
            count += 1
        if self._mcp_states.graphiti_enabled and self._graphiti_configured:
            count += 1
        if self._mcp_states.linear_mcp_enabled and self._linear_configured:
            count += 1
        if self._mcp_states.electron_enabled:
            count += 1
        if self._mcp_states.puppeteer_enabled:
            count += 1
        return count

    def _group_agents_by_category(self) -> Dict[str, List[AgentConfig]]:
        """Group agents by category."""
        groups: Dict[str, List[AgentConfig]] = {}
        for agent in AGENT_CONFIGS.values():
            category = agent.category
            if category not in groups:
                groups[category] = []
            groups[category].append(agent)
        return groups

    # ========================================
    # Actions
    # ========================================

    def action_close(self) -> None:
        """Close the screen."""
        if self._on_close:
            self._on_close()
        self.post_message(self.Closed())
        self.app.pop_screen()

    def action_toggle_category(self, category: str) -> None:
        """Toggle category expansion."""
        if category in self.expanded_categories:
            self.expanded_categories.discard(category)
        else:
            self.expanded_categories.add(category)
        self.refresh(recompose=True)

    def action_refresh(self) -> None:
        """Refresh the screen."""
        self.refresh(recompose=True)

    # ========================================
    # Event Handlers
    # ========================================

    def on_mcp_config_section_server_toggled(
        self, event: McpConfigSection.ServerToggled
    ) -> None:
        """Handle server toggle from config section."""
        # Update local state
        if event.server_id == "context7":
            self._mcp_states.context7_enabled = event.enabled
        elif event.server_id == "graphiti-memory":
            self._mcp_states.graphiti_enabled = event.enabled
        elif event.server_id == "linear":
            self._mcp_states.linear_mcp_enabled = event.enabled
        elif event.server_id == "electron":
            self._mcp_states.electron_enabled = event.enabled
        elif event.server_id == "puppeteer":
            self._mcp_states.puppeteer_enabled = event.enabled

        # Callback
        if self._on_server_toggle:
            self._on_server_toggle(event.server_id, event.enabled)

        # Post message
        self.post_message(self.McpServerChanged(event.server_id, event.enabled))

    def on_category_section_toggle_expanded(
        self, event: CategorySection.ToggleExpanded
    ) -> None:
        """Handle category toggle."""
        if event.expanded:
            self.expanded_categories.add(event.category)
        else:
            self.expanded_categories.discard(event.category)

    # ========================================
    # Public API
    # ========================================

    def set_mcp_states(self, states: McpServerState) -> None:
        """Set MCP server states.

        Args:
            states: New MCP server states.
        """
        self._mcp_states = states
        self.refresh(recompose=True)

    def set_project(
        self,
        project_id: Optional[str],
        project_name: Optional[str] = None,
    ) -> None:
        """Set the current project.

        Args:
            project_id: Project ID.
            project_name: Project name.
        """
        self._project_id = project_id
        self._project_name = project_name
        self.refresh(recompose=True)

    def set_overrides(self, overrides: Dict[str, AgentMcpOverride]) -> None:
        """Set agent MCP overrides.

        Args:
            overrides: Agent MCP overrides.
        """
        self._overrides = overrides
        self.refresh(recompose=True)
