"""
Settings Screen - Application settings with tabbed sections.

This screen provides settings configuration with tabs:
- General: Agent settings, paths, notifications
- API Profiles: API profile management
- Appearance: Theme and display settings
- About: Application info and version

Equivalent to: apps/frontend/src/renderer/components/settings/AppSettings.tsx
"""

from __future__ import annotations

from typing import Callable, Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, VerticalScroll
from textual.message import Message
from textual.reactive import reactive
from textual.screen import Screen
from textual.widgets import (
    Button,
    Input,
    Label,
    OptionList,
    Select,
    Static,
    Switch,
    TabbedContent,
    TabPane,
)
from textual.widgets.option_list import Option

from utils.backend import AppSettings, BackendClient, get_backend_client


# Default values for settings
DEFAULT_MODELS = ["sonnet", "opus", "haiku"]
# Textual Select format: (display_text, value)
AVAILABLE_THEMES = [("Dark", "dark"), ("Light", "light")]
AVAILABLE_LANGUAGES = [("English", "en"), ("French", "fr")]


class SettingRow(Static):
    """A single setting row with label, description, and control."""

    DEFAULT_CSS = """
    SettingRow {
        width: 100%;
        height: auto;
        min-height: 3;
        padding: 1 0;
        border-bottom: solid $border;
    }

    SettingRow:last-of-type {
        border-bottom: none;
    }

    SettingRow .setting-label {
        width: 100%;
        height: 1;
        text-style: bold;
    }

    SettingRow .setting-description {
        width: 100%;
        height: auto;
        color: $text-muted;
        margin-bottom: 1;
    }

    SettingRow .setting-control {
        width: 100%;
        height: auto;
    }
    """

    def __init__(
        self,
        label: str,
        description: str = "",
        **kwargs,
    ) -> None:
        """Initialize the setting row.

        Args:
            label: The setting label.
            description: The setting description.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._label = label
        self._description = description

    def compose(self) -> ComposeResult:
        """Compose the setting row."""
        yield Static(self._label, classes="setting-label")
        if self._description:
            yield Static(self._description, classes="setting-description")
        yield Container(classes="setting-control")


class GeneralTab(Container):
    """General settings tab content."""

    DEFAULT_CSS = """
    GeneralTab {
        width: 100%;
        height: auto;
        padding: 1 2;
    }

    GeneralTab .section-title {
        width: 100%;
        height: 2;
        text-style: bold;
        color: $primary;
        border-bottom: solid $border;
        margin-bottom: 1;
    }

    GeneralTab .section-content {
        width: 100%;
        height: auto;
        margin-bottom: 2;
    }
    """

    def __init__(self, settings: AppSettings, **kwargs) -> None:
        """Initialize the general tab.

        Args:
            settings: Current application settings.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._settings = settings

    def compose(self) -> ComposeResult:
        """Compose the general tab content."""
        # Agent Settings Section
        yield Static("🤖 Agent Settings", classes="section-title")
        with Container(classes="section-content"):
            yield Static("Default Model", classes="setting-label")
            yield Static(
                "The default AI model for new tasks",
                classes="setting-description",
            )
            # Textual Select format: (prompt, value) - display text first, value second
            options = [(m.title(), m) for m in DEFAULT_MODELS]
            yield Select(
                options,
                value=self._settings.default_model,
                id="select-model",
            )

        # Notification Settings Section
        yield Static("🔔 Notifications", classes="section-title")
        with Container(classes="section-content"):
            yield Horizontal(
                Static("Task Complete Notifications", classes="setting-label"),
                Switch(
                    value=self._settings.notifications.get("on_task_complete", True),
                    id="switch-task-complete",
                ),
                classes="switch-row",
            )
            yield Horizontal(
                Static("Task Failed Notifications", classes="setting-label"),
                Switch(
                    value=self._settings.notifications.get("on_task_failed", True),
                    id="switch-task-failed",
                ),
                classes="switch-row",
            )
            yield Horizontal(
                Static("Review Needed Notifications", classes="setting-label"),
                Switch(
                    value=self._settings.notifications.get("on_review_needed", True),
                    id="switch-review-needed",
                ),
                classes="switch-row",
            )
            yield Horizontal(
                Static("Sound Notifications", classes="setting-label"),
                Switch(
                    value=self._settings.notifications.get("sound", False),
                    id="switch-sound",
                ),
                classes="switch-row",
            )


class APIProfilesTab(Container):
    """API Profiles tab content."""

    DEFAULT_CSS = """
    APIProfilesTab {
        width: 100%;
        height: auto;
        padding: 1 2;
    }

    APIProfilesTab .section-title {
        width: 100%;
        height: 2;
        text-style: bold;
        color: $primary;
        border-bottom: solid $border;
        margin-bottom: 1;
    }

    APIProfilesTab .profile-list {
        width: 100%;
        height: auto;
        min-height: 10;
        max-height: 20;
        margin-bottom: 1;
    }

    APIProfilesTab .profile-actions {
        width: 100%;
        height: 3;
        layout: horizontal;
    }

    APIProfilesTab .profile-actions Button {
        margin-right: 1;
    }

    APIProfilesTab .no-profiles {
        width: 100%;
        height: 5;
        content-align: center middle;
        color: $text-muted;
        border: dashed $border;
        background: $surface-darken-1;
    }
    """

    class ProfileSelected(Message):
        """Message sent when a profile is selected."""

        def __init__(self, profile_id: str) -> None:
            self.profile_id = profile_id
            super().__init__()

    class AddProfileRequested(Message):
        """Message sent when add profile is requested."""

        pass

    class EditProfileRequested(Message):
        """Message sent when edit profile is requested."""

        def __init__(self, profile_id: str) -> None:
            self.profile_id = profile_id
            super().__init__()

    class DeleteProfileRequested(Message):
        """Message sent when delete profile is requested."""

        def __init__(self, profile_id: str) -> None:
            self.profile_id = profile_id
            super().__init__()

    def __init__(self, **kwargs) -> None:
        """Initialize the API profiles tab."""
        super().__init__(**kwargs)
        self._client = get_backend_client()
        self._profiles_data = self._client._load_profiles_data() or {"profiles": []}
        self._selected_profile_id: Optional[str] = None

    def compose(self) -> ComposeResult:
        """Compose the API profiles tab content."""
        yield Static("🔑 API Profiles", classes="section-title")

        profiles = self._profiles_data.get("profiles", [])

        if profiles:
            options = [
                Option(f"{p.get('name', 'Unnamed')} ({p.get('provider', 'unknown')})", id=p.get("id", ""))
                for p in profiles
            ]
            yield OptionList(*options, id="profile-list", classes="profile-list")
        else:
            yield Static(
                "No API profiles configured.\nAdd a profile to get started.",
                classes="no-profiles",
            )

        with Horizontal(classes="profile-actions"):
            yield Button("+ Add Profile", id="btn-add-profile", variant="primary")
            yield Button("Edit", id="btn-edit-profile", variant="default", disabled=True)
            yield Button("Delete", id="btn-delete-profile", variant="error", disabled=True)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        """Handle profile selection."""
        self._selected_profile_id = str(event.option.id) if event.option.id else None
        # Enable edit/delete buttons
        try:
            edit_btn = self.query_one("#btn-edit-profile", Button)
            delete_btn = self.query_one("#btn-delete-profile", Button)
            edit_btn.disabled = False
            delete_btn.disabled = False
        except Exception:
            pass
        self.post_message(self.ProfileSelected(self._selected_profile_id or ""))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-add-profile":
            self.post_message(self.AddProfileRequested())
        elif event.button.id == "btn-edit-profile" and self._selected_profile_id:
            self.post_message(self.EditProfileRequested(self._selected_profile_id))
        elif event.button.id == "btn-delete-profile" and self._selected_profile_id:
            self.post_message(self.DeleteProfileRequested(self._selected_profile_id))


class AppearanceTab(Container):
    """Appearance settings tab content."""

    DEFAULT_CSS = """
    AppearanceTab {
        width: 100%;
        height: auto;
        padding: 1 2;
    }

    AppearanceTab .section-title {
        width: 100%;
        height: 2;
        text-style: bold;
        color: $primary;
        border-bottom: solid $border;
        margin-bottom: 1;
    }

    AppearanceTab .section-content {
        width: 100%;
        height: auto;
        margin-bottom: 2;
    }

    AppearanceTab .switch-row {
        width: 100%;
        height: 3;
        layout: horizontal;
    }

    AppearanceTab .switch-row Static {
        width: 1fr;
        content-align: left middle;
    }

    AppearanceTab .switch-row Switch {
        width: auto;
    }

    AppearanceTab .theme-preview {
        width: 100%;
        height: 5;
        margin-top: 1;
        padding: 1;
        border: solid $border;
        background: $surface;
    }
    """

    def __init__(self, settings: AppSettings, **kwargs) -> None:
        """Initialize the appearance tab.

        Args:
            settings: Current application settings.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._settings = settings

    def compose(self) -> ComposeResult:
        """Compose the appearance tab content."""
        # Theme Section
        yield Static("🎨 Theme", classes="section-title")
        with Container(classes="section-content"):
            yield Static("Color Theme", classes="setting-label")
            yield Static(
                "Choose between light and dark themes",
                classes="setting-description",
            )
            yield Select(
                AVAILABLE_THEMES,
                value=self._settings.theme,
                id="select-theme",
            )

            # Theme preview
            yield Container(
                Static("Theme Preview", classes="preview-label"),
                classes="theme-preview",
            )

        # Language Section
        yield Static("🌐 Language", classes="section-title")
        with Container(classes="section-content"):
            yield Static("Display Language", classes="setting-label")
            yield Static(
                "Select the display language for the application",
                classes="setting-description",
            )
            yield Select(
                AVAILABLE_LANGUAGES,
                value=self._settings.language,
                id="select-language",
            )


class AboutTab(Container):
    """About tab content showing app info and version."""

    DEFAULT_CSS = """
    AboutTab {
        width: 100%;
        height: auto;
        padding: 1 2;
    }

    AboutTab .app-logo {
        width: 100%;
        height: 5;
        content-align: center middle;
        text-style: bold;
        color: $primary;
        margin-bottom: 2;
    }

    AboutTab .app-info {
        width: 100%;
        height: auto;
        padding: 1;
        background: $surface;
        border: solid $border;
        margin-bottom: 2;
    }

    AboutTab .info-row {
        width: 100%;
        height: 1;
        layout: horizontal;
        margin-bottom: 1;
    }

    AboutTab .info-row .info-label {
        width: 20;
        text-style: bold;
    }

    AboutTab .info-row .info-value {
        width: 1fr;
        color: $text-muted;
    }

    AboutTab .section-title {
        width: 100%;
        height: 2;
        text-style: bold;
        color: $primary;
        border-bottom: solid $border;
        margin-bottom: 1;
    }

    AboutTab .links-container {
        width: 100%;
        height: auto;
    }

    AboutTab .links-container Button {
        margin-bottom: 1;
    }
    """

    def __init__(self, version: str = "0.0.0", **kwargs) -> None:
        """Initialize the about tab.

        Args:
            version: Application version.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self._version = version

    def compose(self) -> ComposeResult:
        """Compose the about tab content."""
        # App logo and title
        yield Static("🚀 Auto Claude TUI", classes="app-logo")

        # App info
        with Container(classes="app-info"):
            with Horizontal(classes="info-row"):
                yield Static("Version:", classes="info-label")
                yield Static(self._version, classes="info-value")

            with Horizontal(classes="info-row"):
                yield Static("Platform:", classes="info-label")
                yield Static("Terminal User Interface", classes="info-value")

            with Horizontal(classes="info-row"):
                yield Static("Framework:", classes="info-label")
                yield Static("Textual", classes="info-value")

        # Links section
        yield Static("🔗 Links", classes="section-title")
        with Container(classes="links-container"):
            yield Button(
                "📖 Documentation",
                id="btn-docs",
                variant="default",
            )
            yield Button(
                "🐛 Report Issue",
                id="btn-report-issue",
                variant="default",
            )
            yield Button(
                "⭐ GitHub Repository",
                id="btn-github",
                variant="default",
            )


class SettingsScreen(Screen):
    """Settings screen with tabbed sections.

    Provides configuration for:
    - General: Agent, paths, and notification settings
    - API Profiles: Manage API profiles
    - Appearance: Theme and language settings
    - About: Application info and version

    Attributes:
        settings: Current application settings.
    """

    BINDINGS = [
        Binding("escape", "close", "Close", show=True),
        Binding("ctrl+s", "save", "Save", show=True),
        Binding("tab", "focus_next", "Next Field", show=False),
        Binding("shift+tab", "focus_previous", "Previous Field", show=False),
        Binding("1", "switch_tab('general')", "General", show=False),
        Binding("2", "switch_tab('api-profiles')", "API Profiles", show=False),
        Binding("3", "switch_tab('appearance')", "Appearance", show=False),
        Binding("4", "switch_tab('about')", "About", show=False),
    ]

    DEFAULT_CSS = """
    SettingsScreen {
        layout: vertical;
        background: $background;
    }

    SettingsScreen #settings-header {
        height: 3;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    SettingsScreen #settings-header #header-title {
        width: 1fr;
        content-align: left middle;
        text-style: bold;
    }

    SettingsScreen #settings-header .header-actions {
        width: auto;
        layout: horizontal;
    }

    SettingsScreen #settings-header Button {
        margin-left: 1;
        min-width: 10;
    }

    SettingsScreen #settings-content {
        height: 1fr;
    }

    SettingsScreen TabbedContent {
        height: 100%;
    }

    SettingsScreen TabPane {
        padding: 0;
    }

    SettingsScreen #settings-footer {
        height: 3;
        padding: 0 1;
        background: $surface;
        border-top: solid $border;
        layout: horizontal;
        content-align: right middle;
    }

    SettingsScreen #settings-footer .footer-hint {
        width: 1fr;
        color: $text-muted;
    }

    SettingsScreen #settings-footer Button {
        margin-left: 1;
        min-width: 12;
    }

    SettingsScreen .switch-row {
        width: 100%;
        height: 3;
        layout: horizontal;
    }

    SettingsScreen .switch-row Static {
        width: 1fr;
        content-align: left middle;
    }

    SettingsScreen .switch-row Switch {
        width: auto;
    }

    SettingsScreen .setting-label {
        text-style: bold;
        margin-bottom: 0;
    }

    SettingsScreen .setting-description {
        color: $text-muted;
        margin-bottom: 1;
    }
    """

    # Reactive state
    is_dirty: bool = reactive(False)
    is_saving: bool = reactive(False)

    class SettingsClosed(Message):
        """Message sent when settings is closed."""

        def __init__(self, saved: bool = False) -> None:
            self.saved = saved
            super().__init__()

    class SettingsSaved(Message):
        """Message sent when settings are saved."""

        pass

    def __init__(
        self,
        settings: Optional[AppSettings] = None,
        on_close: Optional[Callable[[], None]] = None,
        on_save: Optional[Callable[[AppSettings], None]] = None,
        version: str = "0.0.0",
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the settings screen.

        Args:
            settings: Initial settings (loads from backend if not provided).
            on_close: Callback when settings is closed.
            on_save: Callback when settings are saved.
            version: Application version for About tab.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self._client = get_backend_client()
        self._settings = settings or self._client.get_settings()
        self._original_settings = AppSettings(
            theme=self._settings.theme,
            color_theme=self._settings.color_theme,
            default_model=self._settings.default_model,
            language=self._settings.language,
            notifications=dict(self._settings.notifications),
            onboarding_completed=self._settings.onboarding_completed,
        )
        self._on_close = on_close
        self._on_save = on_save
        self._version = version

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        # Header
        with Container(id="settings-header"):
            yield Static("⚙️ Settings", id="header-title")

        # Main content with tabs
        with Container(id="settings-content"):
            with TabbedContent(id="settings-tabs"):
                with TabPane("General", id="tab-general"):
                    with VerticalScroll():
                        yield GeneralTab(self._settings, id="general-content")

                with TabPane("API Profiles", id="tab-api-profiles"):
                    with VerticalScroll():
                        yield APIProfilesTab(id="api-profiles-content")

                with TabPane("Appearance", id="tab-appearance"):
                    with VerticalScroll():
                        yield AppearanceTab(self._settings, id="appearance-content")

                with TabPane("About", id="tab-about"):
                    with VerticalScroll():
                        yield AboutTab(version=self._version, id="about-content")

        # Footer with actions
        with Container(id="settings-footer"):
            yield Static(
                "Press [Ctrl+S] to save | [Esc] to close",
                classes="footer-hint",
            )
            yield Button("Cancel", id="btn-cancel", variant="default")
            yield Button("Save", id="btn-save", variant="primary")

    # ========================================
    # Actions
    # ========================================

    def action_close(self) -> None:
        """Close the settings screen."""
        if self.is_dirty:
            # Revert changes
            self._settings = self._original_settings
        if self._on_close:
            self._on_close()
        self.post_message(self.SettingsClosed(saved=False))
        self.app.pop_screen()

    def action_save(self) -> None:
        """Save settings and close."""
        self._save_settings()

    def action_switch_tab(self, tab_id: str) -> None:
        """Switch to a specific tab.

        Args:
            tab_id: The tab ID to switch to.
        """
        try:
            tabs = self.query_one("#settings-tabs", TabbedContent)
            tabs.active = f"tab-{tab_id}"
        except Exception:
            pass

    # ========================================
    # Event Handlers
    # ========================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-cancel":
            self.action_close()
        elif event.button.id == "btn-save":
            self._save_settings()
        elif event.button.id == "btn-docs":
            self.notify("Opening documentation...")
        elif event.button.id == "btn-report-issue":
            self.notify("Opening issue tracker...")
        elif event.button.id == "btn-github":
            self.notify("Opening GitHub repository...")

    def on_select_changed(self, event: Select.Changed) -> None:
        """Handle select changes."""
        self.is_dirty = True

        if event.select.id == "select-model":
            self._settings.default_model = str(event.value) if event.value else "sonnet"
        elif event.select.id == "select-theme":
            self._settings.theme = str(event.value) if event.value else "dark"
            # Apply theme preview
            self._apply_theme_preview()
        elif event.select.id == "select-language":
            self._settings.language = str(event.value) if event.value else "en"

    def on_switch_changed(self, event: Switch.Changed) -> None:
        """Handle switch changes."""
        self.is_dirty = True

        if event.switch.id == "switch-task-complete":
            self._settings.notifications["on_task_complete"] = event.value
        elif event.switch.id == "switch-task-failed":
            self._settings.notifications["on_task_failed"] = event.value
        elif event.switch.id == "switch-review-needed":
            self._settings.notifications["on_review_needed"] = event.value
        elif event.switch.id == "switch-sound":
            self._settings.notifications["sound"] = event.value

    def on_api_profiles_tab_add_profile_requested(
        self, event: APIProfilesTab.AddProfileRequested
    ) -> None:
        """Handle add profile request."""
        self.notify("Add profile dialog would open here")

    def on_api_profiles_tab_edit_profile_requested(
        self, event: APIProfilesTab.EditProfileRequested
    ) -> None:
        """Handle edit profile request."""
        self.notify(f"Edit profile: {event.profile_id}")

    def on_api_profiles_tab_delete_profile_requested(
        self, event: APIProfilesTab.DeleteProfileRequested
    ) -> None:
        """Handle delete profile request."""
        self.notify(f"Delete profile: {event.profile_id}")

    # ========================================
    # Internal Methods
    # ========================================

    def _save_settings(self) -> None:
        """Save the current settings."""
        self.is_saving = True

        # Save to backend
        success = self._client.save_settings(self._settings)

        self.is_saving = False

        if success:
            self.is_dirty = False
            self._original_settings = AppSettings(
                theme=self._settings.theme,
                color_theme=self._settings.color_theme,
                default_model=self._settings.default_model,
                language=self._settings.language,
                notifications=dict(self._settings.notifications),
                onboarding_completed=self._settings.onboarding_completed,
            )

            if self._on_save:
                self._on_save(self._settings)

            self.notify("Settings saved successfully!")
            self.post_message(self.SettingsSaved())
            self.post_message(self.SettingsClosed(saved=True))
            self.app.pop_screen()
        else:
            self.notify("Failed to save settings", severity="error")

    def _apply_theme_preview(self) -> None:
        """Apply theme preview to the app."""
        # In the full app, this would update the app's theme
        # For now, we just show a notification
        self.notify(f"Theme changed to: {self._settings.theme}")

    # ========================================
    # Public API
    # ========================================

    def get_settings(self) -> AppSettings:
        """Get the current settings.

        Returns:
            Current AppSettings instance.
        """
        return self._settings

    def set_settings(self, settings: AppSettings) -> None:
        """Set the settings.

        Args:
            settings: New settings to apply.
        """
        self._settings = settings
        self.is_dirty = True
