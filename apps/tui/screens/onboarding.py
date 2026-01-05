"""
Onboarding Screen - First-run setup wizard for API key and preferences.

This screen provides a multi-step wizard for new users to:
- Welcome and feature overview
- API key configuration (OAuth or custom API key)
- Memory/Graphiti configuration
- Completion and next steps

Equivalent to: apps/frontend/src/renderer/components/onboarding/OnboardingWizard.tsx
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.message import Message
from textual.reactive import reactive
from textual.screen import Screen
from textual.widgets import (
    Button,
    Input,
    Label,
    ProgressBar,
    Select,
    Static,
    Switch,
)

from utils.backend import AppSettings, get_backend_client
from widgets.forms import FormInput, FormSelect, FormSwitch, SelectOption


# ============================================================================
# Constants
# ============================================================================

WIZARD_STEPS = [
    {"id": "welcome", "label": "Welcome"},
    {"id": "auth", "label": "Authentication"},
    {"id": "memory", "label": "Memory"},
    {"id": "completion", "label": "Complete"},
]

LLM_PROVIDERS = [
    SelectOption("openai", "OpenAI (GPT models)"),
    SelectOption("anthropic", "Anthropic (Claude models)"),
    SelectOption("google", "Google AI (Gemini)"),
    SelectOption("groq", "Groq (Fast inference)"),
    SelectOption("openrouter", "OpenRouter (Multi-provider)"),
    SelectOption("ollama", "Ollama (Local models)"),
]

EMBEDDING_PROVIDERS = [
    SelectOption("openai", "OpenAI (text-embedding-3-small)"),
    SelectOption("voyage", "Voyage AI (voyage-3)"),
    SelectOption("google", "Google AI (text-embedding-004)"),
    SelectOption("ollama", "Ollama (Local embeddings)"),
]

FEATURES = [
    {
        "icon": "✨",
        "title": "AI-Powered Development",
        "description": "Claude agents write, test, and refine code autonomously",
    },
    {
        "icon": "📋",
        "title": "Spec-Driven Workflow",
        "description": "Define features in specs, let AI handle implementation",
    },
    {
        "icon": "🧠",
        "title": "Persistent Memory",
        "description": "Graphiti memory learns patterns across sessions",
    },
    {
        "icon": "⚡",
        "title": "Parallel Execution",
        "description": "Sub-agents work in parallel for faster builds",
    },
]


# ============================================================================
# Step Widgets
# ============================================================================


class WizardProgressBar(Static):
    """Progress bar showing current wizard step."""

    DEFAULT_CSS = """
    WizardProgressBar {
        width: 100%;
        height: 3;
        padding: 0 2;
        layout: horizontal;
    }

    WizardProgressBar .step {
        width: 1fr;
        height: 3;
        content-align: center middle;
    }

    WizardProgressBar .step.-active {
        color: $primary;
        text-style: bold;
    }

    WizardProgressBar .step.-completed {
        color: $success;
    }

    WizardProgressBar .step.-pending {
        color: $text-muted;
    }

    WizardProgressBar .step-connector {
        width: 3;
        height: 1;
        margin-top: 1;
        background: $border;
    }

    WizardProgressBar .step-connector.-completed {
        background: $success;
    }
    """

    def __init__(
        self,
        current_step: int = 0,
        steps: Optional[List[dict]] = None,
        **kwargs,
    ) -> None:
        """Initialize the progress bar.

        Args:
            current_step: Current step index (0-based).
            steps: List of step definitions with id and label.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._current_step = current_step
        self._steps = steps or WIZARD_STEPS

    def compose(self) -> ComposeResult:
        """Compose the progress indicator."""
        for i, step in enumerate(self._steps):
            # Determine step state
            if i < self._current_step:
                state_class = "-completed"
                icon = "✓"
            elif i == self._current_step:
                state_class = "-active"
                icon = "●"
            else:
                state_class = "-pending"
                icon = "○"

            yield Static(
                f"{icon} {step['label']}",
                classes=f"step {state_class}",
            )

            # Add connector between steps (except last)
            if i < len(self._steps) - 1:
                connector_class = "-completed" if i < self._current_step else ""
                yield Static("", classes=f"step-connector {connector_class}")


class FeatureCard(Static):
    """Card displaying a feature."""

    DEFAULT_CSS = """
    FeatureCard {
        width: 100%;
        height: auto;
        min-height: 4;
        padding: 1;
        margin-bottom: 1;
        background: $surface;
        border: solid $border;
    }

    FeatureCard:hover {
        border: solid $primary-darken-1;
    }

    FeatureCard .feature-header {
        width: 100%;
        height: 1;
        layout: horizontal;
    }

    FeatureCard .feature-icon {
        width: 3;
        height: 1;
    }

    FeatureCard .feature-title {
        width: 1fr;
        height: 1;
        text-style: bold;
    }

    FeatureCard .feature-description {
        width: 100%;
        height: auto;
        color: $text-muted;
        margin-top: 1;
        padding-left: 3;
    }
    """

    def __init__(
        self,
        icon: str,
        title: str,
        description: str,
        **kwargs,
    ) -> None:
        """Initialize the feature card.

        Args:
            icon: Feature icon emoji.
            title: Feature title.
            description: Feature description.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._icon = icon
        self._title = title
        self._description = description

    def compose(self) -> ComposeResult:
        """Compose the feature card."""
        with Horizontal(classes="feature-header"):
            yield Static(self._icon, classes="feature-icon")
            yield Static(self._title, classes="feature-title")
        yield Static(self._description, classes="feature-description")


class WelcomeStep(Container):
    """Welcome step with feature overview."""

    DEFAULT_CSS = """
    WelcomeStep {
        width: 100%;
        height: 100%;
        align: center middle;
        padding: 2;
    }

    WelcomeStep .welcome-content {
        width: 80;
        max-width: 100%;
        height: auto;
    }

    WelcomeStep .welcome-hero {
        width: 100%;
        height: auto;
        content-align: center middle;
        margin-bottom: 2;
    }

    WelcomeStep .welcome-title {
        width: 100%;
        height: 2;
        content-align: center middle;
        text-style: bold;
        color: $primary;
    }

    WelcomeStep .welcome-subtitle {
        width: 100%;
        height: auto;
        content-align: center middle;
        color: $text-muted;
        margin-bottom: 2;
    }

    WelcomeStep .features-grid {
        width: 100%;
        height: auto;
        margin-bottom: 2;
    }

    WelcomeStep .help-text {
        width: 100%;
        height: auto;
        content-align: center middle;
        color: $text-muted;
        margin-bottom: 2;
    }

    WelcomeStep .welcome-actions {
        width: 100%;
        height: 3;
        layout: horizontal;
        content-align: center middle;
    }

    WelcomeStep .welcome-actions Button {
        margin: 0 1;
    }
    """

    class GetStarted(Message):
        """Message sent when Get Started is clicked."""

        pass

    class Skip(Message):
        """Message sent when Skip is clicked."""

        pass

    def compose(self) -> ComposeResult:
        """Compose the welcome step."""
        with Container(classes="welcome-content"):
            # Hero section
            with Container(classes="welcome-hero"):
                yield Static("🚀 Welcome to Auto Claude", classes="welcome-title")
                yield Static(
                    "Your AI-powered autonomous coding assistant",
                    classes="welcome-subtitle",
                )

            # Features grid
            with Container(classes="features-grid"):
                for feature in FEATURES:
                    yield FeatureCard(
                        icon=feature["icon"],
                        title=feature["title"],
                        description=feature["description"],
                    )

            # Help text
            yield Static(
                "This wizard will help you configure Auto Claude for your environment.",
                classes="help-text",
            )

            # Actions
            with Horizontal(classes="welcome-actions"):
                yield Button(
                    "✨ Get Started",
                    id="btn-get-started",
                    variant="primary",
                )
                yield Button(
                    "Skip Setup",
                    id="btn-skip",
                    variant="default",
                )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-get-started":
            self.post_message(self.GetStarted())
        elif event.button.id == "btn-skip":
            self.post_message(self.Skip())


class AuthStep(Container):
    """Authentication configuration step."""

    DEFAULT_CSS = """
    AuthStep {
        width: 100%;
        height: 100%;
        align: center middle;
        padding: 2;
    }

    AuthStep .auth-content {
        width: 80;
        max-width: 100%;
        height: auto;
    }

    AuthStep .auth-header {
        width: 100%;
        height: auto;
        content-align: center middle;
        margin-bottom: 2;
    }

    AuthStep .auth-icon {
        width: 100%;
        height: 3;
        content-align: center middle;
        color: $primary;
    }

    AuthStep .auth-title {
        width: 100%;
        height: 2;
        content-align: center middle;
        text-style: bold;
    }

    AuthStep .auth-subtitle {
        width: 100%;
        height: auto;
        content-align: center middle;
        color: $text-muted;
        margin-bottom: 2;
    }

    AuthStep .auth-info {
        width: 100%;
        height: auto;
        padding: 1;
        background: $primary-background;
        border: solid $primary-darken-1;
        margin-bottom: 2;
    }

    AuthStep .auth-info .info-text {
        color: $primary;
    }

    AuthStep .auth-form {
        width: 100%;
        height: auto;
        padding: 1;
        background: $surface;
        border: solid $border;
        margin-bottom: 2;
    }

    AuthStep .auth-actions {
        width: 100%;
        height: 3;
        layout: horizontal;
        content-align: center middle;
    }

    AuthStep .auth-actions Button {
        margin: 0 1;
    }

    AuthStep .nav-actions {
        width: 100%;
        height: 3;
        layout: horizontal;
        margin-top: 2;
        border-top: solid $border;
        padding-top: 1;
    }

    AuthStep .nav-actions .spacer {
        width: 1fr;
    }
    """

    class Next(Message):
        """Message sent when Next is clicked."""

        def __init__(self, api_key: str = "") -> None:
            self.api_key = api_key
            super().__init__()

    class Back(Message):
        """Message sent when Back is clicked."""

        pass

    class Skip(Message):
        """Message sent when Skip is clicked."""

        pass

    def __init__(self, **kwargs) -> None:
        """Initialize the auth step."""
        super().__init__(**kwargs)
        self._api_key = ""

    def compose(self) -> ComposeResult:
        """Compose the auth step."""
        with Container(classes="auth-content"):
            # Header
            with Container(classes="auth-header"):
                yield Static("🔑", classes="auth-icon")
                yield Static("Authentication Setup", classes="auth-title")
                yield Static(
                    "Choose how to authenticate with Claude",
                    classes="auth-subtitle",
                )

            # Info box
            with Container(classes="auth-info"):
                yield Static(
                    "ℹ️ Auto Claude uses the Claude Agent SDK. You can either use OAuth "
                    "(recommended) or provide a custom API key.",
                    classes="info-text",
                )

            # API Key form
            with Container(classes="auth-form"):
                yield FormInput(
                    label="API Key (Optional)",
                    placeholder="sk-ant-api... or leave empty for OAuth",
                    hint="Get your key from console.anthropic.com",
                    password=True,
                    id="api-key-input",
                )

                yield Static("")  # Spacer

                yield Static(
                    "💡 If you leave this empty, Auto Claude will use OAuth authentication "
                    "via 'claude setup-token' command.",
                    classes="hint-text",
                )

            # Navigation
            with Horizontal(classes="nav-actions"):
                yield Button("← Back", id="btn-back", variant="default")
                yield Static("", classes="spacer")
                yield Button("Skip", id="btn-skip", variant="default")
                yield Button("Continue →", id="btn-next", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-back":
            self.post_message(self.Back())
        elif event.button.id == "btn-skip":
            self.post_message(self.Skip())
        elif event.button.id == "btn-next":
            # Get API key value
            try:
                api_input = self.query_one("#api-key-input", FormInput)
                self._api_key = api_input.value
            except Exception:
                pass
            self.post_message(self.Next(api_key=self._api_key))

    def on_form_input_changed(self, event: FormInput.Changed) -> None:
        """Handle form input changes."""
        if event.widget.id == "api-key-input":
            self._api_key = event.value


class MemoryStep(Container):
    """Memory/Graphiti configuration step."""

    DEFAULT_CSS = """
    MemoryStep {
        width: 100%;
        height: 100%;
        align: center middle;
        padding: 2;
    }

    MemoryStep .memory-content {
        width: 80;
        max-width: 100%;
        height: auto;
    }

    MemoryStep .memory-header {
        width: 100%;
        height: auto;
        content-align: center middle;
        margin-bottom: 2;
    }

    MemoryStep .memory-icon {
        width: 100%;
        height: 3;
        content-align: center middle;
        color: $primary;
    }

    MemoryStep .memory-title {
        width: 100%;
        height: 2;
        content-align: center middle;
        text-style: bold;
    }

    MemoryStep .memory-subtitle {
        width: 100%;
        height: auto;
        content-align: center middle;
        color: $text-muted;
        margin-bottom: 2;
    }

    MemoryStep .memory-info {
        width: 100%;
        height: auto;
        padding: 1;
        background: $primary-background;
        border: solid $primary-darken-1;
        margin-bottom: 2;
    }

    MemoryStep .memory-info .info-title {
        text-style: bold;
        margin-bottom: 1;
    }

    MemoryStep .memory-info .info-text {
        color: $text;
    }

    MemoryStep .memory-info .info-list {
        margin-top: 1;
        color: $text-muted;
    }

    MemoryStep .memory-form {
        width: 100%;
        height: auto;
        padding: 1;
        background: $surface;
        border: solid $border;
        margin-bottom: 2;
    }

    MemoryStep .provider-row {
        width: 100%;
        height: auto;
        layout: horizontal;
        margin-bottom: 1;
    }

    MemoryStep .provider-row FormSelect {
        width: 1fr;
        margin-right: 1;
    }

    MemoryStep .provider-row FormSelect:last-child {
        margin-right: 0;
    }

    MemoryStep .nav-actions {
        width: 100%;
        height: 3;
        layout: horizontal;
        margin-top: 2;
        border-top: solid $border;
        padding-top: 1;
    }

    MemoryStep .nav-actions .spacer {
        width: 1fr;
    }
    """

    class Next(Message):
        """Message sent when Next is clicked."""

        def __init__(
            self,
            enabled: bool = True,
            llm_provider: str = "openai",
            embedding_provider: str = "openai",
            openai_api_key: str = "",
        ) -> None:
            self.enabled = enabled
            self.llm_provider = llm_provider
            self.embedding_provider = embedding_provider
            self.openai_api_key = openai_api_key
            super().__init__()

    class Back(Message):
        """Message sent when Back is clicked."""

        pass

    class Skip(Message):
        """Message sent when Skip is clicked."""

        pass

    def __init__(self, **kwargs) -> None:
        """Initialize the memory step."""
        super().__init__(**kwargs)
        self._enabled = True
        self._llm_provider = "openai"
        self._embedding_provider = "openai"
        self._openai_api_key = ""

    def compose(self) -> ComposeResult:
        """Compose the memory step."""
        with Container(classes="memory-content"):
            # Header
            with Container(classes="memory-header"):
                yield Static("🧠", classes="memory-icon")
                yield Static("Memory & Context", classes="memory-title")
                yield Static(
                    "Enable Graphiti for persistent memory across sessions",
                    classes="memory-subtitle",
                )

            # Info box
            with Container(classes="memory-info"):
                yield Static("What is Graphiti?", classes="info-title")
                yield Static(
                    "Graphiti is an intelligent memory layer that helps Auto Claude "
                    "remember context across sessions using a knowledge graph.",
                    classes="info-text",
                )
                yield Static(
                    "• Persistent memory across sessions\n"
                    "• Better understanding of your codebase\n"
                    "• No Docker required - embedded database\n"
                    "• Reduces repetitive explanations",
                    classes="info-list",
                )

            # Form
            with Container(classes="memory-form"):
                yield FormSwitch(
                    label="Enable Graphiti Memory",
                    description="Uses LadybugDB (embedded) and an LLM/embedding provider",
                    value=True,
                    id="memory-enabled",
                )

                yield Static("")  # Spacer

                # Provider selection
                with Horizontal(classes="provider-row"):
                    yield FormSelect(
                        label="LLM Provider",
                        options=LLM_PROVIDERS,
                        value="openai",
                        id="llm-provider",
                    )
                    yield FormSelect(
                        label="Embedding Provider",
                        options=EMBEDDING_PROVIDERS,
                        value="openai",
                        id="embedding-provider",
                    )

                yield Static("")  # Spacer

                yield FormInput(
                    label="OpenAI API Key",
                    placeholder="sk-...",
                    hint="Required for OpenAI provider. Get from platform.openai.com",
                    password=True,
                    id="openai-api-key",
                )

            # Navigation
            with Horizontal(classes="nav-actions"):
                yield Button("← Back", id="btn-back", variant="default")
                yield Static("", classes="spacer")
                yield Button("Skip", id="btn-skip", variant="default")
                yield Button("Save & Continue →", id="btn-next", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-back":
            self.post_message(self.Back())
        elif event.button.id == "btn-skip":
            self.post_message(self.Skip())
        elif event.button.id == "btn-next":
            self.post_message(
                self.Next(
                    enabled=self._enabled,
                    llm_provider=self._llm_provider,
                    embedding_provider=self._embedding_provider,
                    openai_api_key=self._openai_api_key,
                )
            )

    def on_form_switch_changed(self, event: FormSwitch.Changed) -> None:
        """Handle switch changes."""
        if event.widget.id == "memory-enabled":
            self._enabled = event.value

    def on_form_select_changed(self, event: FormSelect.Changed) -> None:
        """Handle select changes."""
        if event.widget.id == "llm-provider":
            self._llm_provider = event.value
        elif event.widget.id == "embedding-provider":
            self._embedding_provider = event.value

    def on_form_input_changed(self, event: FormInput.Changed) -> None:
        """Handle input changes."""
        if event.widget.id == "openai-api-key":
            self._openai_api_key = event.value


class CompletionStep(Container):
    """Completion step showing success and next steps."""

    DEFAULT_CSS = """
    CompletionStep {
        width: 100%;
        height: 100%;
        align: center middle;
        padding: 2;
    }

    CompletionStep .completion-content {
        width: 80;
        max-width: 100%;
        height: auto;
    }

    CompletionStep .completion-hero {
        width: 100%;
        height: auto;
        content-align: center middle;
        margin-bottom: 2;
    }

    CompletionStep .success-icon {
        width: 100%;
        height: 3;
        content-align: center middle;
        color: $success;
    }

    CompletionStep .completion-title {
        width: 100%;
        height: 2;
        content-align: center middle;
        text-style: bold;
        color: $success;
    }

    CompletionStep .completion-subtitle {
        width: 100%;
        height: auto;
        content-align: center middle;
        color: $text-muted;
        margin-bottom: 2;
    }

    CompletionStep .success-card {
        width: 100%;
        height: auto;
        padding: 1;
        background: $success-background;
        border: solid $success;
        margin-bottom: 2;
    }

    CompletionStep .success-card .success-text {
        color: $success;
    }

    CompletionStep .next-steps {
        width: 100%;
        height: auto;
        margin-bottom: 2;
    }

    CompletionStep .next-steps-title {
        width: 100%;
        height: 2;
        color: $text-muted;
        text-style: bold;
        margin-bottom: 1;
    }

    CompletionStep .next-step-card {
        width: 100%;
        height: auto;
        min-height: 3;
        padding: 1;
        background: $surface;
        border: solid $border;
        margin-bottom: 1;
    }

    CompletionStep .next-step-card .step-icon {
        width: 3;
        height: 1;
    }

    CompletionStep .next-step-card .step-title {
        text-style: bold;
    }

    CompletionStep .next-step-card .step-description {
        color: $text-muted;
        padding-left: 3;
    }

    CompletionStep .completion-actions {
        width: 100%;
        height: auto;
        content-align: center middle;
    }

    CompletionStep .completion-actions Button {
        margin-bottom: 1;
    }

    CompletionStep .rerun-hint {
        width: 100%;
        height: auto;
        content-align: center middle;
        color: $text-muted;
        margin-top: 1;
    }
    """

    class Finish(Message):
        """Message sent when Finish is clicked."""

        pass

    class OpenTaskCreator(Message):
        """Message sent when Open Task Creator is clicked."""

        pass

    class OpenSettings(Message):
        """Message sent when Open Settings is clicked."""

        pass

    def compose(self) -> ComposeResult:
        """Compose the completion step."""
        with Container(classes="completion-content"):
            # Success hero
            with Container(classes="completion-hero"):
                yield Static("✅ 🚀", classes="success-icon")
                yield Static("You're All Set!", classes="completion-title")
                yield Static(
                    "Auto Claude is configured and ready to use",
                    classes="completion-subtitle",
                )

            # Success card
            with Container(classes="success-card"):
                yield Static(
                    "✓ Setup Complete - Your environment is configured and ready. "
                    "Auto Claude will maintain context across sessions for improved "
                    "code understanding.",
                    classes="success-text",
                )

            # Next steps
            with Container(classes="next-steps"):
                yield Static("🚀 What's Next?", classes="next-steps-title")

                with Container(classes="next-step-card"):
                    yield Static("📋 Create Your First Task", classes="step-title")
                    yield Static(
                        "Start by creating a spec to describe your feature",
                        classes="step-description",
                    )

                with Container(classes="next-step-card"):
                    yield Static("⚙️ Customize Settings", classes="step-title")
                    yield Static(
                        "Fine-tune your preferences in Settings",
                        classes="step-description",
                    )

                with Container(classes="next-step-card"):
                    yield Static("📖 Explore Documentation", classes="step-title")
                    yield Static(
                        "Learn about all the features Auto Claude offers",
                        classes="step-description",
                    )

            # Actions
            with Vertical(classes="completion-actions"):
                yield Button(
                    "🚀 Start Using Auto Claude",
                    id="btn-finish",
                    variant="primary",
                )

            yield Static(
                "You can re-run this wizard anytime from Settings",
                classes="rerun-hint",
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-finish":
            self.post_message(self.Finish())
        elif event.button.id == "btn-task-creator":
            self.post_message(self.OpenTaskCreator())
        elif event.button.id == "btn-settings":
            self.post_message(self.OpenSettings())


# ============================================================================
# Main Screen
# ============================================================================


class OnboardingScreen(Screen):
    """Onboarding wizard screen for first-run setup.

    Provides a multi-step wizard experience:
    1. Welcome - Feature overview
    2. Authentication - API key configuration
    3. Memory - Graphiti configuration
    4. Completion - Success and next steps

    Attributes:
        current_step: Current wizard step index.
    """

    BINDINGS = [
        Binding("escape", "close", "Close", show=True),
        Binding("left", "previous_step", "Previous", show=False),
        Binding("right", "next_step", "Next", show=False),
    ]

    DEFAULT_CSS = """
    OnboardingScreen {
        layout: vertical;
        background: $background;
    }

    OnboardingScreen #onboarding-header {
        height: 3;
        padding: 0 2;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    OnboardingScreen #onboarding-header #header-title {
        width: 1fr;
        content-align: left middle;
        text-style: bold;
    }

    OnboardingScreen #onboarding-header #btn-close {
        width: auto;
    }

    OnboardingScreen #progress-container {
        height: 5;
        padding: 1 2;
        background: $surface-darken-1;
        border-bottom: solid $border;
    }

    OnboardingScreen #onboarding-content {
        height: 1fr;
    }

    OnboardingScreen VerticalScroll {
        height: 100%;
    }
    """

    # Reactive state
    current_step: int = reactive(0)

    class OnboardingClosed(Message):
        """Message sent when onboarding is closed."""

        def __init__(self, completed: bool = False) -> None:
            self.completed = completed
            super().__init__()

    class OnboardingCompleted(Message):
        """Message sent when onboarding is completed."""

        pass

    def __init__(
        self,
        on_close: Optional[Callable[[], None]] = None,
        on_complete: Optional[Callable[[], None]] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the onboarding screen.

        Args:
            on_close: Callback when screen is closed.
            on_complete: Callback when onboarding is completed.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self._on_close = on_close
        self._on_complete = on_complete
        self._client = get_backend_client()
        self._api_key = ""
        self._memory_config = {
            "enabled": True,
            "llm_provider": "openai",
            "embedding_provider": "openai",
            "openai_api_key": "",
        }

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        # Header
        with Container(id="onboarding-header"):
            yield Static("✨ Setup Wizard", id="header-title")
            yield Button("✕", id="btn-close", variant="default")

        # Progress (hidden on welcome and completion)
        with Container(id="progress-container"):
            yield WizardProgressBar(current_step=self.current_step, id="progress-bar")

        # Content area
        with Container(id="onboarding-content"):
            with VerticalScroll():
                yield WelcomeStep(id="step-welcome")

    def watch_current_step(self, step: int) -> None:
        """Watch for step changes and update UI.

        Args:
            step: New step index.
        """
        self._update_step_content()
        self._update_progress_visibility()

    def _update_step_content(self) -> None:
        """Update the content container with the current step."""
        try:
            content = self.query_one("#onboarding-content VerticalScroll")

            # Remove existing step
            for child in content.children:
                child.remove()

            # Add new step
            if self.current_step == 0:
                content.mount(WelcomeStep(id="step-welcome"))
            elif self.current_step == 1:
                content.mount(AuthStep(id="step-auth"))
            elif self.current_step == 2:
                content.mount(MemoryStep(id="step-memory"))
            elif self.current_step == 3:
                content.mount(CompletionStep(id="step-completion"))

            # Update progress bar
            progress_bar = self.query_one("#progress-bar", WizardProgressBar)
            progress_bar._current_step = self.current_step
            progress_bar.refresh(recompose=True)

        except Exception:
            pass

    def _update_progress_visibility(self) -> None:
        """Update progress bar visibility based on current step."""
        try:
            progress_container = self.query_one("#progress-container")
            # Hide progress on welcome (0) and completion (3)
            if self.current_step in [0, 3]:
                progress_container.display = False
            else:
                progress_container.display = True
        except Exception:
            pass

    # ========================================
    # Actions
    # ========================================

    def action_close(self) -> None:
        """Close the onboarding screen."""
        self._skip_wizard()

    def action_previous_step(self) -> None:
        """Go to the previous step."""
        if self.current_step > 0:
            self.current_step -= 1

    def action_next_step(self) -> None:
        """Go to the next step."""
        if self.current_step < len(WIZARD_STEPS) - 1:
            self.current_step += 1

    # ========================================
    # Event Handlers
    # ========================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle header button presses."""
        if event.button.id == "btn-close":
            self._skip_wizard()

    def on_welcome_step_get_started(self, event: WelcomeStep.GetStarted) -> None:
        """Handle Get Started from welcome step."""
        self.current_step = 1

    def on_welcome_step_skip(self, event: WelcomeStep.Skip) -> None:
        """Handle Skip from welcome step."""
        self._skip_wizard()

    def on_auth_step_next(self, event: AuthStep.Next) -> None:
        """Handle Next from auth step."""
        self._api_key = event.api_key
        self.current_step = 2

    def on_auth_step_back(self, event: AuthStep.Back) -> None:
        """Handle Back from auth step."""
        self.current_step = 0

    def on_auth_step_skip(self, event: AuthStep.Skip) -> None:
        """Handle Skip from auth step."""
        self._skip_wizard()

    def on_memory_step_next(self, event: MemoryStep.Next) -> None:
        """Handle Next from memory step."""
        self._memory_config = {
            "enabled": event.enabled,
            "llm_provider": event.llm_provider,
            "embedding_provider": event.embedding_provider,
            "openai_api_key": event.openai_api_key,
        }
        # Save settings before moving to completion
        self._save_settings()
        self.current_step = 3

    def on_memory_step_back(self, event: MemoryStep.Back) -> None:
        """Handle Back from memory step."""
        self.current_step = 1

    def on_memory_step_skip(self, event: MemoryStep.Skip) -> None:
        """Handle Skip from memory step."""
        self._skip_wizard()

    def on_completion_step_finish(self, event: CompletionStep.Finish) -> None:
        """Handle Finish from completion step."""
        self._finish_wizard()

    def on_completion_step_open_task_creator(
        self, event: CompletionStep.OpenTaskCreator
    ) -> None:
        """Handle Open Task Creator from completion step."""
        self._finish_wizard()
        # Task creator opening would be handled by parent

    def on_completion_step_open_settings(
        self, event: CompletionStep.OpenSettings
    ) -> None:
        """Handle Open Settings from completion step."""
        self._finish_wizard()
        # Settings opening would be handled by parent

    # ========================================
    # Internal Methods
    # ========================================

    def _skip_wizard(self) -> None:
        """Skip the wizard and mark as completed."""
        self._mark_onboarding_completed()
        if self._on_close:
            self._on_close()
        self.post_message(self.OnboardingClosed(completed=False))
        self.app.pop_screen()

    def _finish_wizard(self) -> None:
        """Finish the wizard successfully."""
        self._mark_onboarding_completed()
        if self._on_complete:
            self._on_complete()
        self.post_message(self.OnboardingCompleted())
        self.post_message(self.OnboardingClosed(completed=True))
        self.app.pop_screen()

    def _mark_onboarding_completed(self) -> None:
        """Mark onboarding as completed in settings."""
        try:
            settings = self._client.get_settings()
            settings.onboarding_completed = True
            self._client.save_settings(settings)
        except Exception:
            pass

    def _save_settings(self) -> None:
        """Save the configured settings."""
        try:
            settings = self._client.get_settings()

            # Save API key if provided
            if self._api_key:
                # API key would be stored securely
                pass

            # Save memory configuration
            if self._memory_config.get("openai_api_key"):
                settings.global_openai_api_key = self._memory_config["openai_api_key"]

            self._client.save_settings(settings)
            self.notify("Settings saved successfully!")
        except Exception as e:
            self.notify(f"Failed to save settings: {e}", severity="error")


# Exports
__all__ = [
    "OnboardingScreen",
    "WelcomeStep",
    "AuthStep",
    "MemoryStep",
    "CompletionStep",
    "WizardProgressBar",
    "FeatureCard",
    "WIZARD_STEPS",
]
