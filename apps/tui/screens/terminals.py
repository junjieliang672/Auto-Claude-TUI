"""
Terminals Screen - Terminal grid view for managing multiple terminal sessions.

This screen provides a grid layout for multiple terminals:
- Up to 12 terminals in a responsive grid
- Split pane support (vertical/horizontal)
- Terminal creation/closing
- Keyboard navigation between terminals
- Claude mode invocation

Equivalent to: apps/frontend/src/renderer/components/TerminalGrid.tsx
"""

from __future__ import annotations

from typing import Callable, List, Optional, Tuple

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Grid, Horizontal, Vertical
from textual.message import Message
from textual.reactive import reactive
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import Button, Static

from stores.terminal_store import (
    Terminal,
    TerminalStore,
    TERMINAL_STATUS_IDLE,
    TERMINAL_STATUS_RUNNING,
    TERMINAL_STATUS_CLAUDE_ACTIVE,
    TERMINAL_STATUS_EXITED,
)


# Maximum number of terminals
MAX_TERMINALS = 12


def get_grid_layout(count: int) -> Tuple[int, int]:
    """Calculate optimal grid layout based on terminal count.

    Args:
        count: Number of terminals.

    Returns:
        Tuple of (rows, cols) for the grid.
    """
    if count == 0:
        return (0, 0)
    if count == 1:
        return (1, 1)
    if count == 2:
        return (1, 2)
    if count <= 4:
        return (2, 2)
    if count <= 6:
        return (2, 3)
    if count <= 9:
        return (3, 3)
    return (3, 4)  # Max 12 terminals = 3x4


# Status display labels
STATUS_LABELS = {
    TERMINAL_STATUS_IDLE: "Idle",
    TERMINAL_STATUS_RUNNING: "Running",
    TERMINAL_STATUS_CLAUDE_ACTIVE: "Claude Active",
    TERMINAL_STATUS_EXITED: "Exited",
}

# Status icons
STATUS_ICONS = {
    TERMINAL_STATUS_IDLE: "⏸",
    TERMINAL_STATUS_RUNNING: "▶",
    TERMINAL_STATUS_CLAUDE_ACTIVE: "✨",
    TERMINAL_STATUS_EXITED: "✕",
}


class TerminalStatusBadge(Static):
    """Badge displaying terminal status."""

    DEFAULT_CSS = """
    TerminalStatusBadge {
        width: auto;
        height: 1;
        padding: 0 1;
        margin-left: 1;
    }

    TerminalStatusBadge.-idle {
        background: $muted;
        color: $text-muted;
    }

    TerminalStatusBadge.-running {
        background: $success-muted;
        color: $success;
    }

    TerminalStatusBadge.-claude-active {
        background: $primary-muted;
        color: $primary;
    }

    TerminalStatusBadge.-exited {
        background: $error-muted;
        color: $error;
    }
    """

    def __init__(self, status: str, **kwargs) -> None:
        """Initialize the status badge.

        Args:
            status: Terminal status.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.status = status
        self._update_classes()

    def _update_classes(self) -> None:
        """Update CSS classes based on status."""
        # Remove all status classes
        for s in [TERMINAL_STATUS_IDLE, TERMINAL_STATUS_RUNNING,
                  TERMINAL_STATUS_CLAUDE_ACTIVE, TERMINAL_STATUS_EXITED]:
            css_class = s.replace("_", "-").replace(" ", "-")
            self.remove_class(f"-{css_class}")
        # Add current status class
        css_class = self.status.replace("_", "-").replace(" ", "-")
        self.add_class(f"-{css_class}")

    def render(self) -> str:
        """Render the badge content."""
        icon = STATUS_ICONS.get(self.status, "?")
        label = STATUS_LABELS.get(self.status, self.status)
        return f"{icon} {label}"

    def set_status(self, status: str) -> None:
        """Update the status.

        Args:
            status: New terminal status.
        """
        self.status = status
        self._update_classes()
        self.refresh()


class TerminalPanel(Widget):
    """A single terminal panel in the grid.

    Displays terminal info with header showing title and status.
    The actual terminal content would be rendered via PTY integration.
    """

    DEFAULT_CSS = """
    TerminalPanel {
        width: 1fr;
        height: 1fr;
        min-width: 20;
        min-height: 8;
        background: $surface;
        border: solid $border;
    }

    TerminalPanel:focus-within {
        border: solid $primary;
    }

    TerminalPanel.-active {
        border: solid $primary;
    }

    TerminalPanel.-claude-mode {
        border: solid $warning;
    }

    TerminalPanel .terminal-header {
        height: 2;
        padding: 0 1;
        background: $surface-darken-1;
        border-bottom: solid $border;
        layout: horizontal;
    }

    TerminalPanel .terminal-header .terminal-icon {
        width: 2;
        content-align: center middle;
        color: $primary;
    }

    TerminalPanel .terminal-header .terminal-title {
        width: 1fr;
        content-align: left middle;
        text-style: bold;
    }

    TerminalPanel .terminal-header .terminal-actions {
        width: auto;
        layout: horizontal;
    }

    TerminalPanel .terminal-header .terminal-actions Button {
        width: 3;
        min-width: 3;
        padding: 0;
        margin: 0;
        border: none;
        background: transparent;
    }

    TerminalPanel .terminal-header .terminal-actions Button:hover {
        background: $error-muted;
    }

    TerminalPanel .terminal-content {
        height: 1fr;
        padding: 1;
        background: $background;
    }

    TerminalPanel .terminal-output {
        width: 100%;
        height: 100%;
        color: $text;
        background: transparent;
    }

    TerminalPanel .terminal-placeholder {
        width: 100%;
        height: 100%;
        content-align: center middle;
        color: $text-muted;
    }

    TerminalPanel .terminal-footer {
        height: 1;
        padding: 0 1;
        background: $surface-darken-1;
        border-top: solid $border;
        layout: horizontal;
    }

    TerminalPanel .terminal-footer .terminal-cwd {
        width: 1fr;
        color: $text-muted;
    }

    TerminalPanel .terminal-footer .terminal-index {
        width: auto;
        color: $text-muted;
    }
    """

    # Reactive attributes
    is_active: bool = reactive(False)

    class Selected(Message):
        """Message sent when terminal is selected."""

        def __init__(self, terminal_id: str) -> None:
            self.terminal_id = terminal_id
            super().__init__()

    class CloseRequested(Message):
        """Message sent when close is requested."""

        def __init__(self, terminal_id: str) -> None:
            self.terminal_id = terminal_id
            super().__init__()

    class ClaudeModeRequested(Message):
        """Message sent when Claude mode is requested."""

        def __init__(self, terminal_id: str) -> None:
            self.terminal_id = terminal_id
            super().__init__()

    def __init__(
        self,
        terminal: Terminal,
        index: int = 0,
        is_active: bool = False,
        **kwargs,
    ) -> None:
        """Initialize the terminal panel.

        Args:
            terminal: Terminal data.
            index: Terminal index (for display).
            is_active: Whether this terminal is active.
            **kwargs: Additional arguments.
        """
        super().__init__(**kwargs)
        self.terminal = terminal
        self.index = index
        self.is_active = is_active
        self.can_focus = True

    def compose(self) -> ComposeResult:
        """Create the panel content."""
        # Header with title and actions
        with Container(classes="terminal-header"):
            yield Static("$", classes="terminal-icon")
            yield Static(self.terminal.title, classes="terminal-title", id="title")
            yield TerminalStatusBadge(self.terminal.status, id="status-badge")
            with Container(classes="terminal-actions"):
                if not self.terminal.is_claude_mode:
                    yield Button("✨", id="btn-claude", variant="default")
                yield Button("✕", id="btn-close", variant="error")

        # Content area (terminal output)
        with Container(classes="terminal-content"):
            if self.terminal.output_buffer:
                output = "\n".join(self.terminal.output_buffer[-20:])  # Last 20 lines
                yield Static(output, classes="terminal-output", id="output")
            else:
                yield Static(
                    f"Terminal ready\nPress Enter to focus\n\n$ ",
                    classes="terminal-placeholder",
                    id="placeholder",
                )

        # Footer with cwd and index
        with Container(classes="terminal-footer"):
            # Truncate cwd for display
            cwd = self.terminal.cwd
            if len(cwd) > 40:
                cwd = "..." + cwd[-37:]
            yield Static(cwd, classes="terminal-cwd")
            yield Static(f"[{self.index + 1}]", classes="terminal-index")

    def on_mount(self) -> None:
        """Initialize on mount."""
        self._update_classes()

    def _update_classes(self) -> None:
        """Update CSS classes based on state."""
        self.set_class(self.is_active, "-active")
        self.set_class(self.terminal.is_claude_mode, "-claude-mode")

    def watch_is_active(self, value: bool) -> None:
        """React to active state changes."""
        self._update_classes()

    async def on_click(self, event) -> None:
        """Handle click events."""
        self.post_message(self.Selected(self.terminal.id))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        event.stop()
        if event.button.id == "btn-close":
            self.post_message(self.CloseRequested(self.terminal.id))
        elif event.button.id == "btn-claude":
            self.post_message(self.ClaudeModeRequested(self.terminal.id))

    async def on_key(self, event) -> None:
        """Handle key events."""
        if event.key == "enter":
            self.post_message(self.Selected(self.terminal.id))
            event.stop()
        elif event.key == "x" or event.key == "q":
            self.post_message(self.CloseRequested(self.terminal.id))
            event.stop()
        elif event.key == "c":
            self.post_message(self.ClaudeModeRequested(self.terminal.id))
            event.stop()

    def update_terminal(self, terminal: Terminal) -> None:
        """Update with new terminal data.

        Args:
            terminal: Updated terminal data.
        """
        self.terminal = terminal
        self._update_classes()

        # Update title
        try:
            title = self.query_one("#title", Static)
            title.update(terminal.title)
        except Exception:
            pass

        # Update status badge
        try:
            badge = self.query_one("#status-badge", TerminalStatusBadge)
            badge.set_status(terminal.status)
        except Exception:
            pass

        self.refresh()


class EmptyTerminalsState(Static):
    """Empty state displayed when no terminals exist."""

    DEFAULT_CSS = """
    EmptyTerminalsState {
        width: 100%;
        height: 100%;
        content-align: center middle;
        padding: 4;
    }

    EmptyTerminalsState .empty-container {
        width: auto;
        height: auto;
        layout: vertical;
        content-align: center middle;
    }

    EmptyTerminalsState .empty-icon {
        width: 100%;
        height: 5;
        text-align: center;
        color: $primary;
    }

    EmptyTerminalsState .empty-title {
        width: 100%;
        text-align: center;
        text-style: bold;
        margin-bottom: 1;
    }

    EmptyTerminalsState .empty-description {
        width: 100%;
        text-align: center;
        color: $text-muted;
        margin-bottom: 2;
    }

    EmptyTerminalsState .empty-hint {
        width: 100%;
        text-align: center;
        color: $text-muted;
    }

    EmptyTerminalsState .empty-hint kbd {
        padding: 0 1;
        background: $surface;
        border: solid $border;
    }
    """

    def compose(self) -> ComposeResult:
        """Compose the empty state content."""
        with Container(classes="empty-container"):
            yield Static("[ $ _ ]", classes="empty-icon")
            yield Static("Agent Terminals", classes="empty-title")
            yield Static(
                "Spawn multiple terminals to run Claude agents in parallel.",
                classes="empty-description",
            )
            yield Static(
                "Press [Ctrl+T] to create a new terminal.",
                classes="empty-hint",
            )


class TerminalsScreen(Screen):
    """Terminals screen with grid layout for multiple terminal sessions.

    Provides a grid view of terminals organized by count:
    - 1 terminal: Full width
    - 2 terminals: 1x2 grid
    - 3-4 terminals: 2x2 grid
    - 5-6 terminals: 2x3 grid
    - 7-9 terminals: 3x3 grid
    - 10-12 terminals: 3x4 grid

    Supports keyboard navigation:
    - Ctrl+T: New terminal
    - Ctrl+W: Close active terminal
    - Left/Right: Navigate between terminals
    - Up/Down: Navigate between rows
    - 1-9: Select terminal by index
    - c: Invoke Claude mode on active terminal
    - a: Invoke Claude mode on all terminals
    """

    BINDINGS = [
        Binding("ctrl+t", "new_terminal", "New Terminal", show=True, priority=True),
        Binding("ctrl+w", "close_terminal", "Close Terminal", show=True, priority=True),
        Binding("left", "focus_previous", "Previous", show=False),
        Binding("right", "focus_next", "Next", show=False),
        Binding("up", "focus_up", "Up", show=False),
        Binding("down", "focus_down", "Down", show=False),
        Binding("1", "focus_terminal(1)", "Terminal 1", show=False),
        Binding("2", "focus_terminal(2)", "Terminal 2", show=False),
        Binding("3", "focus_terminal(3)", "Terminal 3", show=False),
        Binding("4", "focus_terminal(4)", "Terminal 4", show=False),
        Binding("5", "focus_terminal(5)", "Terminal 5", show=False),
        Binding("6", "focus_terminal(6)", "Terminal 6", show=False),
        Binding("7", "focus_terminal(7)", "Terminal 7", show=False),
        Binding("8", "focus_terminal(8)", "Terminal 8", show=False),
        Binding("9", "focus_terminal(9)", "Terminal 9", show=False),
        Binding("c", "invoke_claude", "Invoke Claude", show=True),
        Binding("a", "invoke_claude_all", "Claude All", show=True),
        Binding("escape", "deselect", "Deselect", show=False),
        Binding("r", "refresh", "Refresh", show=True),
    ]

    DEFAULT_CSS = """
    TerminalsScreen {
        layout: vertical;
        background: $background;
    }

    TerminalsScreen #terminals-header {
        height: 3;
        padding: 0 1;
        background: $surface;
        border-bottom: solid $border;
        layout: horizontal;
    }

    TerminalsScreen #terminals-header #header-info {
        width: 1fr;
        content-align: left middle;
    }

    TerminalsScreen #terminals-header #header-info .header-label {
        color: $text-muted;
    }

    TerminalsScreen #terminals-header .header-actions {
        width: auto;
        layout: horizontal;
    }

    TerminalsScreen #terminals-header Button {
        margin-left: 1;
        min-width: 14;
    }

    TerminalsScreen #terminals-content {
        height: 1fr;
        padding: 1;
    }

    TerminalsScreen #terminals-grid {
        width: 100%;
        height: 100%;
    }

    TerminalsScreen .grid-1x1 {
        grid-size: 1 1;
    }

    TerminalsScreen .grid-1x2 {
        grid-size: 2 1;
        grid-gutter: 1;
    }

    TerminalsScreen .grid-2x2 {
        grid-size: 2 2;
        grid-gutter: 1;
    }

    TerminalsScreen .grid-2x3 {
        grid-size: 3 2;
        grid-gutter: 1;
    }

    TerminalsScreen .grid-3x3 {
        grid-size: 3 3;
        grid-gutter: 1;
    }

    TerminalsScreen .grid-3x4 {
        grid-size: 4 3;
        grid-gutter: 1;
    }

    TerminalsScreen .status-hint {
        height: 1;
        padding: 0 1;
        background: $surface;
        color: $text-muted;
        text-align: center;
    }
    """

    # Reactive state
    project_path: Optional[str] = reactive(None, init=False)

    class NewTerminalRequested(Message):
        """Message sent when new terminal is requested."""

        pass

    class TerminalClosed(Message):
        """Message sent when a terminal is closed."""

        def __init__(self, terminal_id: str) -> None:
            self.terminal_id = terminal_id
            super().__init__()

    class ClaudeModeInvoked(Message):
        """Message sent when Claude mode is invoked."""

        def __init__(self, terminal_id: str) -> None:
            self.terminal_id = terminal_id
            super().__init__()

    class RefreshRequested(Message):
        """Message sent when refresh is requested."""

        pass

    def __init__(
        self,
        terminal_store: Optional[TerminalStore] = None,
        project_path: Optional[str] = None,
        on_new_terminal: Optional[Callable[[], None]] = None,
        on_close_terminal: Optional[Callable[[str], None]] = None,
        on_invoke_claude: Optional[Callable[[str], None]] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the terminals screen.

        Args:
            terminal_store: Terminal store for state management.
            project_path: Current project path.
            on_new_terminal: Callback for new terminal request.
            on_close_terminal: Callback for close terminal request.
            on_invoke_claude: Callback for Claude mode invocation.
            name: Screen name.
            id: Screen ID.
            classes: CSS classes.
        """
        super().__init__(name=name, id=id, classes=classes)
        self._store = terminal_store or TerminalStore()
        self.project_path = project_path
        self._on_new_terminal = on_new_terminal
        self._on_close_terminal = on_close_terminal
        self._on_invoke_claude = on_invoke_claude

    @property
    def terminals(self) -> List[Terminal]:
        """Get terminals for current project.

        Returns:
            List of terminals, filtered by project and excluding exited.
        """
        all_terminals = self._store.terminals

        if self.project_path:
            filtered = [
                t for t in all_terminals
                if t.project_path == self.project_path or not t.project_path
            ]
        else:
            filtered = all_terminals

        # Exclude exited terminals
        return [t for t in filtered if t.status != TERMINAL_STATUS_EXITED]

    @property
    def active_terminal_id(self) -> Optional[str]:
        """Get active terminal ID."""
        return self._store.active_terminal_id

    def compose(self) -> ComposeResult:
        """Create the screen layout."""
        terminals = self.terminals

        # Header with info and actions
        with Container(id="terminals-header"):
            with Container(id="header-info"):
                yield Static(
                    f"{len(terminals)} / {MAX_TERMINALS} terminals",
                    classes="header-label",
                    id="terminal-count",
                )

            with Container(classes="header-actions"):
                # Show "Invoke Claude All" if any terminals are running without Claude
                has_runnable = any(
                    t.status == TERMINAL_STATUS_RUNNING and not t.is_claude_mode
                    for t in terminals
                )
                if has_runnable:
                    yield Button(
                        "✨ Claude All",
                        id="btn-claude-all",
                        variant="default",
                    )

                yield Button(
                    "+ New Terminal",
                    id="btn-new-terminal",
                    variant="primary",
                    disabled=len(terminals) >= MAX_TERMINALS,
                )

        # Main content area
        with Container(id="terminals-content"):
            if terminals:
                # Calculate grid layout
                rows, cols = get_grid_layout(len(terminals))
                grid_class = f"grid-{rows}x{cols}"

                with Grid(id="terminals-grid", classes=grid_class):
                    for i, terminal in enumerate(terminals):
                        is_active = terminal.id == self.active_terminal_id
                        yield TerminalPanel(
                            terminal,
                            index=i,
                            is_active=is_active,
                            id=f"terminal-{terminal.id}",
                        )
            else:
                yield EmptyTerminalsState()

        # Status hint
        yield Static(
            "Ctrl+T New | Ctrl+W Close | ← → Navigate | c Claude | a Claude All",
            classes="status-hint",
        )

    def on_mount(self) -> None:
        """Handle mount event."""
        # Focus first terminal if available
        terminals = self.terminals
        if terminals:
            self._focus_terminal(terminals[0].id)

    def _update_header(self) -> None:
        """Update the header info."""
        terminals = self.terminals

        try:
            count_label = self.query_one("#terminal-count", Static)
            count_label.update(f"{len(terminals)} / {MAX_TERMINALS} terminals")
        except Exception:
            pass

        try:
            new_btn = self.query_one("#btn-new-terminal", Button)
            new_btn.disabled = len(terminals) >= MAX_TERMINALS
        except Exception:
            pass

    def _focus_terminal(self, terminal_id: str) -> None:
        """Focus a terminal by ID.

        Args:
            terminal_id: Terminal ID to focus.
        """
        self._store.set_active_terminal(terminal_id)

        # Update panel active states
        for terminal in self.terminals:
            try:
                panel = self.query_one(f"#terminal-{terminal.id}", TerminalPanel)
                panel.is_active = terminal.id == terminal_id
            except Exception:
                pass

    def _get_terminal_index(self, terminal_id: str) -> int:
        """Get index of a terminal.

        Args:
            terminal_id: Terminal ID.

        Returns:
            Index of terminal, or -1 if not found.
        """
        for i, t in enumerate(self.terminals):
            if t.id == terminal_id:
                return i
        return -1

    # ========================================
    # Actions
    # ========================================

    def action_new_terminal(self) -> None:
        """Create a new terminal."""
        if len(self.terminals) >= MAX_TERMINALS:
            self.notify("Maximum terminals reached", severity="warning")
            return

        terminal = self._store.add_terminal(
            cwd=self.project_path,
            project_path=self.project_path,
        )

        if terminal:
            if self._on_new_terminal:
                self._on_new_terminal()
            self.post_message(self.NewTerminalRequested())
            self._rebuild_grid()
            self.notify(f"Created {terminal.title}")

    def action_close_terminal(self) -> None:
        """Close the active terminal."""
        if not self.active_terminal_id:
            return

        self._close_terminal(self.active_terminal_id)

    def _close_terminal(self, terminal_id: str) -> None:
        """Close a terminal by ID.

        Args:
            terminal_id: Terminal ID to close.
        """
        terminal = self._store.get_terminal(terminal_id)
        if not terminal:
            return

        title = terminal.title
        self._store.remove_terminal(terminal_id)

        if self._on_close_terminal:
            self._on_close_terminal(terminal_id)

        self.post_message(self.TerminalClosed(terminal_id))
        self._rebuild_grid()
        self.notify(f"Closed {title}")

    def action_focus_previous(self) -> None:
        """Focus the previous terminal."""
        terminal = self._store.focus_previous_terminal()
        if terminal:
            self._focus_terminal(terminal.id)

    def action_focus_next(self) -> None:
        """Focus the next terminal."""
        terminal = self._store.focus_next_terminal()
        if terminal:
            self._focus_terminal(terminal.id)

    def action_focus_up(self) -> None:
        """Focus terminal in the row above."""
        terminals = self.terminals
        if not terminals or not self.active_terminal_id:
            return

        current_idx = self._get_terminal_index(self.active_terminal_id)
        if current_idx == -1:
            return

        _, cols = get_grid_layout(len(terminals))
        new_idx = current_idx - cols
        if new_idx >= 0:
            self._focus_terminal(terminals[new_idx].id)

    def action_focus_down(self) -> None:
        """Focus terminal in the row below."""
        terminals = self.terminals
        if not terminals or not self.active_terminal_id:
            return

        current_idx = self._get_terminal_index(self.active_terminal_id)
        if current_idx == -1:
            return

        _, cols = get_grid_layout(len(terminals))
        new_idx = current_idx + cols
        if new_idx < len(terminals):
            self._focus_terminal(terminals[new_idx].id)

    def action_focus_terminal(self, index: int) -> None:
        """Focus terminal by index (1-based).

        Args:
            index: 1-based terminal index.
        """
        terminals = self.terminals
        idx = index - 1  # Convert to 0-based

        if 0 <= idx < len(terminals):
            self._focus_terminal(terminals[idx].id)

    def action_invoke_claude(self) -> None:
        """Invoke Claude mode on the active terminal."""
        if not self.active_terminal_id:
            return

        terminal = self._store.get_terminal(self.active_terminal_id)
        if not terminal:
            return

        if terminal.is_claude_mode:
            self.notify("Claude mode already active", severity="warning")
            return

        if terminal.status != TERMINAL_STATUS_RUNNING:
            self.notify("Terminal must be running to invoke Claude", severity="warning")
            return

        self._store.set_claude_mode(self.active_terminal_id, True)

        if self._on_invoke_claude:
            self._on_invoke_claude(self.active_terminal_id)

        self.post_message(self.ClaudeModeInvoked(self.active_terminal_id))
        self.notify(f"Invoked Claude on {terminal.title}")

        # Update panel
        try:
            panel = self.query_one(f"#terminal-{terminal.id}", TerminalPanel)
            panel.update_terminal(self._store.get_terminal(terminal.id))
        except Exception:
            pass

    def action_invoke_claude_all(self) -> None:
        """Invoke Claude mode on all eligible terminals."""
        invoked = 0

        for terminal in self.terminals:
            if terminal.status == TERMINAL_STATUS_RUNNING and not terminal.is_claude_mode:
                self._store.set_claude_mode(terminal.id, True)

                if self._on_invoke_claude:
                    self._on_invoke_claude(terminal.id)

                self.post_message(self.ClaudeModeInvoked(terminal.id))
                invoked += 1

                # Update panel
                try:
                    panel = self.query_one(f"#terminal-{terminal.id}", TerminalPanel)
                    panel.update_terminal(self._store.get_terminal(terminal.id))
                except Exception:
                    pass

        if invoked > 0:
            self.notify(f"Invoked Claude on {invoked} terminal(s)")
        else:
            self.notify("No eligible terminals", severity="warning")

    def action_deselect(self) -> None:
        """Clear terminal selection."""
        self._store.set_active_terminal(None)

        for terminal in self.terminals:
            try:
                panel = self.query_one(f"#terminal-{terminal.id}", TerminalPanel)
                panel.is_active = False
            except Exception:
                pass

    def action_refresh(self) -> None:
        """Refresh the terminals view."""
        self._rebuild_grid()
        self.post_message(self.RefreshRequested())
        self.notify("Refreshed terminals")

    # ========================================
    # Event Handlers
    # ========================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "btn-new-terminal":
            self.action_new_terminal()
        elif event.button.id == "btn-claude-all":
            self.action_invoke_claude_all()

    def on_terminal_panel_selected(self, event: TerminalPanel.Selected) -> None:
        """Handle terminal selection."""
        self._focus_terminal(event.terminal_id)

    def on_terminal_panel_close_requested(
        self, event: TerminalPanel.CloseRequested
    ) -> None:
        """Handle terminal close request."""
        self._close_terminal(event.terminal_id)

    def on_terminal_panel_claude_mode_requested(
        self, event: TerminalPanel.ClaudeModeRequested
    ) -> None:
        """Handle Claude mode request."""
        terminal = self._store.get_terminal(event.terminal_id)
        if terminal and terminal.status == TERMINAL_STATUS_RUNNING:
            self._store.set_claude_mode(event.terminal_id, True)

            if self._on_invoke_claude:
                self._on_invoke_claude(event.terminal_id)

            self.post_message(self.ClaudeModeInvoked(event.terminal_id))
            self.notify(f"Invoked Claude on {terminal.title}")

            # Update panel
            try:
                panel = self.query_one(f"#terminal-{terminal.id}", TerminalPanel)
                panel.update_terminal(self._store.get_terminal(terminal.id))
            except Exception:
                pass

    # ========================================
    # Grid Management
    # ========================================

    def _rebuild_grid(self) -> None:
        """Rebuild the terminals grid."""
        self._update_header()

        try:
            content = self.query_one("#terminals-content", Container)

            # Remove existing grid or empty state
            for child in list(content.children):
                child.remove()

            terminals = self.terminals

            if terminals:
                # Calculate grid layout
                rows, cols = get_grid_layout(len(terminals))
                grid_class = f"grid-{rows}x{cols}"

                grid = Grid(id="terminals-grid", classes=grid_class)
                content.mount(grid)

                for i, terminal in enumerate(terminals):
                    is_active = terminal.id == self.active_terminal_id
                    panel = TerminalPanel(
                        terminal,
                        index=i,
                        is_active=is_active,
                        id=f"terminal-{terminal.id}",
                    )
                    grid.mount(panel)
            else:
                content.mount(EmptyTerminalsState())

        except Exception:
            pass

    # ========================================
    # Public API
    # ========================================

    def set_project_path(self, path: Optional[str]) -> None:
        """Set the current project path.

        Args:
            path: Project path to filter terminals by.
        """
        self.project_path = path
        self._rebuild_grid()

    def set_terminal_store(self, store: TerminalStore) -> None:
        """Set the terminal store.

        Args:
            store: Terminal store instance.
        """
        self._store = store
        self._rebuild_grid()

    def get_terminal_count(self) -> int:
        """Get the number of visible terminals.

        Returns:
            Number of terminals.
        """
        return len(self.terminals)

    def has_terminals(self) -> bool:
        """Check if there are any terminals.

        Returns:
            True if there are terminals.
        """
        return len(self.terminals) > 0

    def can_add_terminal(self) -> bool:
        """Check if a new terminal can be added.

        Returns:
            True if under the limit.
        """
        return len(self.terminals) < MAX_TERMINALS
