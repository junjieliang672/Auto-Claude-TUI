"""
Auto Claude TUI - Main Application Class.

This module defines the AutoClaudeApp class which extends textual.App
and provides the main application structure, keyboard bindings, and view management.

Equivalent to: apps/frontend/src/renderer/App.tsx
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Type

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal
from textual.design import ColorSystem
from textual.reactive import reactive
from textual.screen import Screen
from textual.theme import Theme
from textual.widgets import Footer, Header, Static

# Import screens
from screens.kanban import KanbanScreen
from screens.welcome import WelcomeScreen
from screens.settings import SettingsScreen
from screens.onboarding import OnboardingScreen
from screens.terminals import TerminalsScreen
from screens.roadmap import RoadmapScreen
from screens.ideation import IdeationScreen
from screens.insights import InsightsScreen
from screens.context import ContextScreen
from screens.changelog import ChangelogScreen
from screens.worktrees import WorktreesScreen
from screens.agent_tools import AgentToolsScreen
from screens.github import GitHubScreen
from screens.gitlab import GitLabScreen

# Import stores
from stores.project_store import ProjectStore
from stores.task_store import TaskStore
from stores.settings_store import SettingsStore
from stores.terminal_store import TerminalStore

# Import widgets
from widgets.sidebar import Sidebar, SidebarView
from widgets.project_tabs import ProjectTabs
from widgets.dialogs import AddProjectDialog, OpenProjectDialog
from widgets.task_wizard import TaskCreationWizard
from widgets.error_dialog import (
    ErrorDialog,
    ErrorInfo,
    ErrorRecoveryOption,
    ErrorSeverity,
    create_network_error,
    create_file_error,
    create_backend_error,
    create_validation_error,
    create_critical_error,
)


# View name to Screen class mapping
VIEW_SCREENS: Dict[str, Type[Screen]] = {
    "kanban": KanbanScreen,
    "terminals": TerminalsScreen,
    "insights": InsightsScreen,
    "roadmap": RoadmapScreen,
    "ideation": IdeationScreen,
    "changelog": ChangelogScreen,
    "context": ContextScreen,
    "worktrees": WorktreesScreen,
    "github": GitHubScreen,
    "gitlab": GitLabScreen,
    "agent-tools": AgentToolsScreen,
}

# Valid view names
VALID_VIEWS: List[str] = [
    "kanban",
    "terminals",
    "insights",
    "roadmap",
    "ideation",
    "changelog",
    "context",
    "worktrees",
    "github",
    "gitlab",
    "agent-tools",
]


# ============================================
# Theme Definitions - Oscura Design System
# ============================================

# Dark theme color system (Oscura Midnight)
DARK_THEME_COLORS = ColorSystem(
    primary="#D6D876",
    secondary="#1A1A1F",
    warning="#D2D714",
    error="#FF5C5C",
    success="#4EBE96",
    accent="#2A2A1F",
    background="#0B0B0F",
    surface="#121216",
    panel="#0E0E12",
    dark=True,
)

# Light theme color system
LIGHT_THEME_COLORS = ColorSystem(
    primary="#A5A66A",
    secondary="#E8E8E3",
    warning="#D2D714",
    error="#D84F68",
    success="#4EBE96",
    accent="#EFEFE0",
    background="#F2F2ED",
    surface="#FFFFFF",
    panel="#FAFAF8",
    dark=False,
)

# Define named themes
DARK_THEME = Theme(
    name="dark",
    primary="#D6D876",
    secondary="#1A1A1F",
    warning="#D2D714",
    error="#FF5C5C",
    success="#4EBE96",
    accent="#2A2A1F",
    background="#0B0B0F",
    surface="#121216",
    panel="#0E0E12",
    dark=True,
)

LIGHT_THEME = Theme(
    name="light",
    primary="#A5A66A",
    secondary="#E8E8E3",
    warning="#D2D714",
    error="#D84F68",
    success="#4EBE96",
    accent="#EFEFE0",
    background="#F2F2ED",
    surface="#FFFFFF",
    panel="#FAFAF8",
    dark=False,
)


class ErrorBoundary(Container):
    """Error boundary widget to catch and display errors gracefully.

    Wraps content and displays error message if an exception occurs.
    """

    DEFAULT_CSS = """
    ErrorBoundary {
        width: 100%;
        height: 100%;
    }

    ErrorBoundary .error-container {
        width: 100%;
        height: 100%;
        align: center middle;
        background: $error-muted;
        padding: 2;
    }

    ErrorBoundary .error-icon {
        text-align: center;
        color: $error;
        margin-bottom: 1;
    }

    ErrorBoundary .error-title {
        text-align: center;
        text-style: bold;
        color: $error;
        margin-bottom: 1;
    }

    ErrorBoundary .error-message {
        text-align: center;
        color: $text-muted;
    }
    """

    error: Optional[str] = reactive(None)

    def __init__(self, *children, **kwargs) -> None:
        """Initialize the error boundary."""
        super().__init__(*children, **kwargs)
        self._children = children

    def compose(self) -> ComposeResult:
        """Compose the error boundary content."""
        if self.error:
            with Container(classes="error-container"):
                yield Static("⚠️", classes="error-icon")
                yield Static("Something went wrong", classes="error-title")
                yield Static(self.error, classes="error-message")
        else:
            yield from self._children

    def set_error(self, error: Optional[str]) -> None:
        """Set or clear the error state.

        Args:
            error: Error message or None to clear.
        """
        self.error = error
        self.refresh()


class MainContent(Container):
    """Main content area that switches between views.

    Manages the current view widget and handles view transitions.
    """

    DEFAULT_CSS = """
    MainContent {
        width: 1fr;
        height: 100%;
    }

    MainContent #view-container {
        width: 100%;
        height: 100%;
    }

    MainContent .loading-state {
        width: 100%;
        height: 100%;
        align: center middle;
        color: $text-muted;
    }
    """

    current_view: str = reactive("kanban")

    def __init__(self, **kwargs) -> None:
        """Initialize the main content area."""
        super().__init__(**kwargs)
        self._current_widget: Optional[Container] = None

    def compose(self) -> ComposeResult:
        """Compose the main content area."""
        with Container(id="view-container"):
            yield Static("Loading...", classes="loading-state")

    def watch_current_view(self, old_value: str, new_value: str) -> None:
        """React to view changes by updating the displayed content.

        Args:
            old_value: Previous view name.
            new_value: New view name.
        """
        self._update_view_widget()

    def _update_view_widget(self) -> None:
        """Update the view widget based on current_view."""
        try:
            container = self.query_one("#view-container", Container)

            # Clear existing content
            container.remove_children()

            # Mount placeholder for the view
            # Note: Actual screen content is managed by the App via push_screen
            view_name = self.current_view.replace("-", " ").title()
            container.mount(
                Static(f"📍 {view_name} View", classes="loading-state")
            )
        except Exception:
            pass


class AutoClaudeApp(App):
    """Main Auto Claude TUI Application.

    This is the primary application class that manages:
    - Keyboard shortcuts for navigation
    - View switching between different screens
    - Application-level state management
    - Theme and styling configuration
    - Store connections for reactive state
    - Error boundaries for graceful error handling

    Equivalent to the React App.tsx component structure.
    """

    # Load only main.tcss which has variables defined inline
    # Textual CSS doesn't support cross-file variable references
    CSS_PATH = ["styles/main.tcss"]
    TITLE = "Auto Claude"
    SUB_TITLE = "Terminal User Interface"

    # Valid theme modes
    THEME_MODES = {"dark", "light", "system"}

    # Keyboard shortcuts matching React frontend Sidebar.tsx
    # K=Kanban, A=Terminals, N=Insights, D=Roadmap, I=Ideation
    # L=Changelog, C=Context, W=Worktrees, G=GitHub, S=Settings, Q=Quit
    BINDINGS = [
        # NOTE: priority=True ensures these app-level navigation shortcuts
        # work even when child widgets have focus
        Binding("k", "switch_view('kanban')", "Kanban", show=True, priority=True),
        Binding("a", "switch_view('terminals')", "Terminals", show=True, priority=True),
        Binding("n", "switch_view('insights')", "Insights", show=True, priority=True),
        Binding("d", "switch_view('roadmap')", "Roadmap", show=True, priority=True),
        Binding("i", "switch_view('ideation')", "Ideation", show=True, priority=True),
        Binding("l", "switch_view('changelog')", "Changelog", show=True, priority=True),
        Binding("c", "switch_view('context')", "Context", show=True, priority=True),
        Binding("w", "switch_view('worktrees')", "Worktrees", show=True, priority=True),
        Binding("g", "switch_view('github')", "GitHub", show=True, priority=True),
        Binding("m", "switch_view('agent-tools')", "Agent Tools", show=False, priority=True),
        Binding("s", "open_settings", "Settings", show=True, priority=True),
        Binding("ctrl+n", "new_task", "New Task", show=False),
        Binding("ctrl+o", "open_project", "Open Project", show=False),
        Binding("ctrl+p", "add_project", "Add Project", show=False),
        Binding("q", "quit", "Quit", show=True, priority=True),
    ]

    # Reactive state (replaces Zustand stores from React frontend)
    active_view: str = reactive("kanban")
    active_project_id: Optional[str] = reactive(None)
    theme_mode: str = reactive("dark")
    github_enabled: bool = reactive(False)
    gitlab_enabled: bool = reactive(False)
    is_loading: bool = reactive(True)
    error: Optional[str] = reactive(None)

    def __init__(self) -> None:
        """Initialize the Auto Claude TUI application."""
        super().__init__()

        # Register custom themes for theme switching
        self.register_theme(DARK_THEME)
        self.register_theme(LIGHT_THEME)

        # Set default theme to dark
        self.theme = "dark"

        # Initialize stores as instance attributes
        self._project_store: Optional[ProjectStore] = None
        self._task_store: Optional[TaskStore] = None
        self._settings_store: Optional[SettingsStore] = None
        self._terminal_store: Optional[TerminalStore] = None

    @property
    def project_store(self) -> Optional[ProjectStore]:
        """Get the project store instance."""
        return self._project_store

    @property
    def task_store(self) -> Optional[TaskStore]:
        """Get the task store instance."""
        return self._task_store

    @property
    def settings_store(self) -> Optional[SettingsStore]:
        """Get the settings store instance."""
        return self._settings_store

    @property
    def terminal_store(self) -> Optional[TerminalStore]:
        """Get the terminal store instance."""
        return self._terminal_store

    def compose(self) -> ComposeResult:
        """Create child widgets for the application.

        This method defines the main layout structure matching the React App.tsx:
        - Header with app title
        - Sidebar for navigation
        - Main content area for views
        - Footer with shortcuts

        Stores are mounted as hidden widgets for reactive state management.
        """
        # Mount stores as hidden widgets for state management
        yield ProjectStore(id="project-store", classes="hidden")
        yield TaskStore(id="task-store", classes="hidden")
        yield SettingsStore(id="settings-store", classes="hidden")
        yield TerminalStore(id="terminal-store", classes="hidden")

        # Application header
        yield Header()

        # Main layout: Sidebar + Content
        with Horizontal(id="app-layout"):
            # Navigation sidebar
            yield Sidebar(
                active_view=self.active_view,
                github_enabled=self.github_enabled,
                gitlab_enabled=self.gitlab_enabled,
                project_selected=self.active_project_id is not None,
                id="sidebar",
            )

            # Main content area with error boundary
            with ErrorBoundary(id="error-boundary"):
                yield MainContent(id="main-content")

        # Application footer with shortcuts
        yield Footer()

    def on_mount(self) -> None:
        """Called when the application is mounted.

        Initializes stores, loads initial data, and sets up the application state.
        """
        self.log.info("Auto Claude TUI mounted")

        # Get store references
        try:
            self._project_store = self.query_one("#project-store", ProjectStore)
            self._task_store = self.query_one("#task-store", TaskStore)
            self._settings_store = self.query_one("#settings-store", SettingsStore)
            self._terminal_store = self.query_one("#terminal-store", TerminalStore)
        except Exception as e:
            self.log.error(f"Failed to get store references: {e}")

        # Load initial data
        self._load_initial_data()

    def _load_initial_data(self) -> None:
        """Load initial data from stores."""
        self.is_loading = True
        self.error = None

        try:
            # Load settings first
            if self._settings_store:
                self._settings_store.load_settings()
                settings = self._settings_store.get_settings()
                if settings:
                    # Set theme without triggering persistence (already loaded)
                    self.theme_mode = settings.theme
                    # Apply the theme immediately
                    self._apply_theme(settings.theme)

            # Load projects
            if self._project_store:
                self._project_store.load_projects()

                # Set active project if one exists
                project = self._project_store.get_active_project()
                if project:
                    self.active_project_id = project.id
                    self._load_project_data(project.id)
                else:
                    # Show welcome screen if no project selected
                    self._show_welcome_screen()

            self.is_loading = False

        except Exception as e:
            self.error = str(e)
            self.is_loading = False
            self.log.error(f"Failed to load initial data: {e}")

    def _load_project_data(self, project_id: str) -> None:
        """Load data for a specific project.

        Args:
            project_id: The ID of the project to load.
        """
        try:
            # Load tasks for the project
            if self._task_store:
                self._task_store.load_tasks(project_id)

            # Update sidebar to show project is selected
            self._update_sidebar()

            # Load the current view
            self._switch_to_view(self.active_view)

        except Exception as e:
            self.log.error(f"Failed to load project data: {e}")
            self.notify(f"Error loading project: {e}", severity="error")

    def _show_welcome_screen(self) -> None:
        """Show the welcome screen when no project is selected."""
        # Pop back to default screen instead of pushing a new welcome screen
        # This avoids the duplicate ID issue
        while len(self._screen_stack) > 1:
            self.pop_screen()

        # The welcome screen is shown in the main content area
        # by the MainContent widget when active_view is None

    def _update_sidebar(self) -> None:
        """Update the sidebar widget state."""
        try:
            sidebar = self.query_one("#sidebar", Sidebar)
            sidebar.active_view = self.active_view
            sidebar.project_selected = self.active_project_id is not None
            sidebar.github_enabled = self.github_enabled
            sidebar.gitlab_enabled = self.gitlab_enabled
        except Exception:
            pass

    def _switch_to_view(self, view: str) -> None:
        """Switch to the specified view.

        Args:
            view: The view name to switch to.
        """
        if view not in VALID_VIEWS:
            self.notify(f"Unknown view: {view}", severity="warning")
            return

        # Get the screen class for this view
        screen_class = VIEW_SCREENS.get(view)
        if not screen_class:
            self.notify(f"Screen not found for view: {view}", severity="warning")
            return

        try:
            # FIXED: Don't use push_screen for views - it creates modal overlays
            # that capture keyboard events. Instead, mount widgets in MainContent.

            # Pop any existing view screens that were erroneously pushed
            while len(self._screen_stack) > 1:
                top_screen = self._screen_stack[-1]
                if top_screen.id and top_screen.id.endswith('-screen'):
                    self.pop_screen()
                else:
                    break

            # Find the main content container
            try:
                main_content = self.query_one("#view-container", Container)
            except Exception:
                self.log.error("Could not find #view-container")
                return

            # Clear existing content
            main_content.remove_children()

            # Create screen widget (but don't push it!)
            screen_widget = self._create_screen_for_view(view, screen_class)

            # Mount it in the container instead
            main_content.mount(screen_widget)

        except Exception as e:
            self.log.error(f"Failed to switch to view {view}: {e}")
            self.notify(f"Error switching view: {e}", severity="error")

    def _create_screen_for_view(self, view: str, screen_class: Type[Screen]) -> Screen:
        """Create a screen instance for the given view.

        Args:
            view: The view name.
            screen_class: The screen class to instantiate.

        Returns:
            The screen instance.
        """
        if view == "kanban":
            tasks = []
            if self._task_store:
                # Convert TaskWithProgress to Task for KanbanScreen
                tasks = [t.task for t in self._task_store.tasks]
            return screen_class(
                tasks=tasks,
                on_task_click=self._on_task_clicked,
                on_new_task=self.action_new_task,
                on_refresh=self._refresh_tasks,
                id=f"{view}-screen",
            )
        elif view == "terminals":
            return screen_class(id=f"{view}-screen")
        else:
            # Default: instantiate with just the id
            return screen_class(id=f"{view}-screen")

    # ========================================
    # Actions - View Switching
    # ========================================

    def action_switch_view(self, view: str) -> None:
        """Switch to a different view/screen.

        Args:
            view: The name of the view to switch to (kanban, terminals, etc.)
        """
        if view not in VALID_VIEWS:
            self.notify(f"Invalid view: {view}", severity="warning")
            return

        # Don't switch if already on this view
        if view == self.active_view:
            return

        # REMOVED: Multi-project check - app now always uses CWD
        # All views are accessible without project selection

        self.active_view = view
        self._switch_to_view(view)

    def action_open_settings(self) -> None:
        """Open the settings dialog/screen."""
        settings = None
        if self._settings_store:
            settings = self._settings_store.get_settings()

        settings_screen = SettingsScreen(
            settings=settings,
            on_close=self._on_settings_closed,
            on_save=self._on_settings_saved,
            version="0.1.0",  # TODO: Get from package
            id="settings-screen",
        )
        self.push_screen(settings_screen)

    def action_new_task(self) -> None:
        """Open the new task creation wizard."""
        # REMOVED: Multi-project check - app now always uses CWD

        wizard = TaskCreationWizard(
            project_id=self.active_project_id,
            on_complete=self._on_task_created,
            on_cancel=self._on_task_wizard_cancelled,
            id="task-wizard",
        )
        self.push_screen(wizard)

    def action_add_project(self) -> None:
        """Open the add project dialog."""
        dialog = AddProjectDialog(
            on_submit=self._on_project_added,
            on_cancel=self._on_dialog_cancelled,
            id="add-project-dialog",
        )
        self.push_screen(dialog)

    def action_open_project(self) -> None:
        """Open the project selection dialog."""
        dialog = OpenProjectDialog(
            on_submit=self._on_project_opened,
            on_cancel=self._on_dialog_cancelled,
            id="open-project-dialog",
        )
        self.push_screen(dialog)

    def action_quit(self) -> None:
        """Quit the application."""
        self.exit()

    # ========================================
    # Watchers - Reactive State Changes
    # ========================================

    def watch_active_view(self, old_value: str, new_value: str) -> None:
        """React to active view changes.

        Args:
            old_value: The previous view name
            new_value: The new view name
        """
        self.log.info(f"View changed: {old_value} -> {new_value}")
        self._update_sidebar()

    def watch_active_project_id(
        self, old_value: Optional[str], new_value: Optional[str]
    ) -> None:
        """React to project selection changes.

        Args:
            old_value: The previous project ID
            new_value: The new project ID
        """
        self.log.info(f"Project changed: {old_value} -> {new_value}")
        self._update_sidebar()

        if new_value:
            self._load_project_data(new_value)
        else:
            self._show_welcome_screen()

    def watch_theme_mode(self, old_value: str, new_value: str) -> None:
        """React to theme mode changes.

        Applies the theme by updating Textual's dark mode setting and
        persisting the preference to settings storage.

        Args:
            old_value: Previous theme mode.
            new_value: New theme mode.
        """
        self.log.info(f"Theme changed: {old_value} -> {new_value}")
        self._apply_theme(new_value)

    def _apply_theme(self, theme_mode: str) -> None:
        """Apply the specified theme mode.

        Handles theme switching by:
        1. Resolving "system" to actual theme (defaults to dark in TUI)
        2. Setting Textual's theme property to the registered theme
        3. CSS variables are automatically updated by Textual

        Args:
            theme_mode: Theme mode ("dark", "light", or "system")
        """
        if theme_mode not in self.THEME_MODES:
            theme_mode = "dark"  # Default fallback

        # Resolve system theme (in TUI, default to dark)
        effective_theme = theme_mode
        if theme_mode == "system":
            effective_theme = self._detect_system_theme()

        # Apply the theme using Textual's registered theme system
        # This automatically updates CSS variables based on the theme definition
        try:
            self.theme = effective_theme
        except Exception as e:
            self.log.error(f"Failed to apply theme {effective_theme}: {e}")
            # Fallback to dark theme
            self.theme = "dark"

    def _detect_system_theme(self) -> str:
        """Detect the system's preferred color scheme.

        In terminal environments, this defaults to dark mode as most
        terminals use dark backgrounds. Future enhancement could detect
        terminal background color.

        Returns:
            "dark" or "light" based on system preference
        """
        # Default to dark for terminal environments
        # Could be enhanced to detect terminal background color
        return "dark"

    def set_theme(self, theme: str, persist: bool = True) -> None:
        """Set the application theme.

        Public method to change the theme with optional persistence.

        Args:
            theme: Theme mode ("dark", "light", or "system")
            persist: Whether to persist the theme to settings (default: True)
        """
        if theme not in self.THEME_MODES:
            self.notify(f"Invalid theme: {theme}", severity="warning")
            return

        # Update the reactive attribute (triggers watch_theme_mode)
        self.theme_mode = theme

        # Persist to settings if requested
        if persist and self._settings_store:
            self._settings_store.set_theme(theme)

    def watch_error(self, old_value: Optional[str], new_value: Optional[str]) -> None:
        """React to error state changes.

        Args:
            old_value: Previous error message.
            new_value: New error message.
        """
        if new_value:
            self.log.error(f"Application error: {new_value}")
            try:
                error_boundary = self.query_one("#error-boundary", ErrorBoundary)
                error_boundary.set_error(new_value)
            except Exception:
                pass

    # ========================================
    # Message Handlers - Sidebar Events
    # ========================================

    def on_sidebar_view_selected(self, event: Sidebar.ViewSelected) -> None:
        """Handle view selection from sidebar.

        Args:
            event: The view selected event.
        """
        self.action_switch_view(event.view)

    def on_sidebar_settings_clicked(self, event: Sidebar.SettingsClicked) -> None:
        """Handle settings button click from sidebar."""
        self.action_open_settings()

    def on_sidebar_new_task_clicked(self, event: Sidebar.NewTaskClicked) -> None:
        """Handle new task button click from sidebar."""
        self.action_new_task()

    # ========================================
    # Message Handlers - Welcome Screen Events
    # ========================================

    def on_welcome_screen_project_selected(
        self, event: WelcomeScreen.ProjectSelected
    ) -> None:
        """Handle project selection from welcome screen."""
        self._on_project_selected(event.project_id)

    def on_welcome_screen_new_project_requested(
        self, event: WelcomeScreen.NewProjectRequested
    ) -> None:
        """Handle new project request from welcome screen."""
        self.action_add_project()

    def on_welcome_screen_open_project_requested(
        self, event: WelcomeScreen.OpenProjectRequested
    ) -> None:
        """Handle open project request from welcome screen."""
        self.action_open_project()

    # ========================================
    # Message Handlers - Settings Events
    # ========================================

    def on_settings_screen_settings_saved(
        self, event: SettingsScreen.SettingsSaved
    ) -> None:
        """Handle settings saved event."""
        self.notify("Settings saved successfully!")

    def on_settings_screen_settings_closed(
        self, event: SettingsScreen.SettingsClosed
    ) -> None:
        """Handle settings closed event."""
        if event.saved:
            # Reload settings from store
            if self._settings_store:
                settings = self._settings_store.get_settings()
                if settings:
                    self.theme_mode = settings.theme

    # ========================================
    # Callback Methods
    # ========================================

    def _on_project_selected(self, project_id: str) -> None:
        """Handle project selection.

        Args:
            project_id: The selected project ID.
        """
        if self._project_store:
            self._project_store.select_project(project_id)
            self._project_store.open_project_tab(project_id)

        self.active_project_id = project_id
        self.pop_screen()  # Close welcome screen if open
        self._load_project_data(project_id)

    def _on_project_added(self, project_path: str) -> None:
        """Handle project addition.

        Args:
            project_path: Path to the added project.
        """
        if self._project_store:
            project = self._project_store.add_project_from_path(project_path)
            if project:
                self.active_project_id = project.id
                self.notify(f"Project added: {project.name}")
            else:
                self.notify("Failed to add project", severity="error")
        self.pop_screen()

    def _on_project_opened(self, project_path: str) -> None:
        """Handle project opened from file dialog.

        Args:
            project_path: Path to the opened project.
        """
        self._on_project_added(project_path)

    def _on_dialog_cancelled(self) -> None:
        """Handle dialog cancellation."""
        self.pop_screen()

    def _on_task_clicked(self, task) -> None:
        """Handle task click in kanban view.

        Args:
            task: The clicked task.
        """
        # Import here to avoid circular imports
        from widgets.task_detail import TaskDetailModal

        modal = TaskDetailModal(
            task=task,
            on_close=self._on_task_detail_closed,
            id="task-detail-modal",
        )
        self.push_screen(modal)

    def _on_task_detail_closed(self) -> None:
        """Handle task detail modal closed."""
        self.pop_screen()

    def _on_task_created(self, task_data) -> None:
        """Handle task creation completion.

        Args:
            task_data: The created task data.
        """
        self.notify("Task created successfully!")
        self.pop_screen()
        self._refresh_tasks()

    def _on_task_wizard_cancelled(self) -> None:
        """Handle task wizard cancellation."""
        self.pop_screen()

    def _on_settings_closed(self) -> None:
        """Handle settings screen closed."""
        self.pop_screen()

    def _on_settings_saved(self, settings) -> None:
        """Handle settings saved.

        Args:
            settings: The saved settings.
        """
        if self._settings_store:
            self._settings_store.save_settings(settings)
        self.theme_mode = settings.theme

    def _refresh_tasks(self) -> None:
        """Refresh the tasks list."""
        if self._task_store and self.active_project_id:
            self._task_store.load_tasks(self.active_project_id)

    # ========================================
    # Error Handling Methods
    # ========================================

    def show_error(
        self,
        error_info: ErrorInfo,
        show_details: bool = False,
    ) -> None:
        """Show an error dialog with the given error information.

        Args:
            error_info: Structured error information to display.
            show_details: Whether to show technical details initially.
        """
        dialog = ErrorDialog(
            error_info=error_info,
            show_details_initially=show_details,
            id="error-dialog",
        )
        self.push_screen(dialog)

    def show_error_message(
        self,
        title: str,
        message: str,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        retry_action: Optional[Callable[[], None]] = None,
    ) -> None:
        """Show a simple error dialog with optional retry.

        Args:
            title: Error title.
            message: Error description.
            severity: Error severity level.
            retry_action: Optional callback to retry the operation.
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

        error_info = ErrorInfo(
            title=title,
            message=message,
            severity=severity,
            recovery_options=options,
        )
        self.show_error(error_info)

    def show_exception_error(
        self,
        exc: Exception,
        title: Optional[str] = None,
        context: Optional[str] = None,
        retry_action: Optional[Callable[[], None]] = None,
    ) -> None:
        """Show an error dialog for an exception.

        Args:
            exc: The exception to display.
            title: Custom title (defaults to exception type).
            context: Context about what operation failed.
            retry_action: Optional callback to retry the operation.
        """
        message = str(exc) or "An unexpected error occurred."
        if context:
            message = f"{context}\n\n{message}"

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

        error_info = ErrorInfo.from_exception(
            exc,
            title=title,
            message=message,
            recovery_options=options,
        )
        self.show_error(error_info, show_details=True)

    def handle_backend_error(
        self,
        error: Exception,
        operation: str,
        retry_action: Optional[Callable[[], None]] = None,
    ) -> None:
        """Handle errors from backend operations.

        Args:
            error: The error that occurred.
            operation: Description of the operation that failed.
            retry_action: Optional callback to retry the operation.
        """
        error_info = create_backend_error(
            message=f"Failed to {operation}: {str(error)}",
            details=str(error),
            retry_action=retry_action,
        )
        self.show_error(error_info)

    def handle_file_error(
        self,
        error: Exception,
        file_path: Optional[str] = None,
        retry_action: Optional[Callable[[], None]] = None,
    ) -> None:
        """Handle file system errors.

        Args:
            error: The error that occurred.
            file_path: Path to the problematic file.
            retry_action: Optional callback to retry the operation.
        """
        error_info = create_file_error(
            message=str(error),
            file_path=file_path,
            retry_action=retry_action,
        )
        self.show_error(error_info)

    def handle_network_error(
        self,
        error: Exception,
        retry_action: Optional[Callable[[], None]] = None,
    ) -> None:
        """Handle network-related errors.

        Args:
            error: The error that occurred.
            retry_action: Optional callback to retry the operation.
        """
        error_info = create_network_error(
            message=str(error),
            retry_action=retry_action,
        )
        self.show_error(error_info)

    def handle_validation_error(
        self,
        message: str,
        field_name: Optional[str] = None,
        suggestion: Optional[str] = None,
    ) -> None:
        """Handle validation errors.

        Args:
            message: Error message.
            field_name: Name of the field with validation error.
            suggestion: Suggestion for fixing the error.
        """
        error_info = create_validation_error(
            message=message,
            field_name=field_name,
            suggestion=suggestion,
        )
        self.show_error(error_info)

    def handle_critical_error(
        self,
        message: str,
        details: Optional[str] = None,
    ) -> None:
        """Handle critical/fatal errors.

        Args:
            message: Error message.
            details: Technical details.
        """
        error_info = create_critical_error(
            message=message,
            details=details,
            restart_action=self._restart_app,
        )
        self.show_error(error_info, show_details=True)

    def _restart_app(self) -> None:
        """Restart the application."""
        # Request app restart by exiting with a special code
        self.exit(return_code=42)  # Special code for restart

    def on_error_dialog_recovery_selected(
        self, event: ErrorDialog.RecoverySelected
    ) -> None:
        """Handle recovery option selection from error dialog.

        Args:
            event: The recovery selected event.
        """
        self.log.info(f"Error recovery selected: {event.option_id}")

    def on_error_dialog_error_dismissed(
        self, event: ErrorDialog.ErrorDismissed
    ) -> None:
        """Handle error dialog dismissal.

        Args:
            event: The error dismissed event.
        """
        self.log.info(f"Error dismissed: {event.error_info.title}")
