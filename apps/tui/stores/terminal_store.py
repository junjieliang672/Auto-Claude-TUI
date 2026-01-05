"""
Terminal Store - State management for terminal sessions.

This module provides the TerminalStore class which manages:
- Terminal session list and active terminal tracking
- Terminal status updates (idle, running, claude-active, exited)
- Claude mode and session management
- Worktree configuration for isolated development
- Terminal reordering for UI customization

Equivalent to: apps/frontend/src/renderer/stores/terminal-store.ts
"""

from __future__ import annotations

import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from textual.reactive import reactive
from textual.widget import Widget


# Terminal status types matching TypeScript definitions
TerminalStatus = str  # 'idle' | 'running' | 'claude-active' | 'exited'

# Valid terminal status values
TERMINAL_STATUS_IDLE = "idle"
TERMINAL_STATUS_RUNNING = "running"
TERMINAL_STATUS_CLAUDE_ACTIVE = "claude-active"
TERMINAL_STATUS_EXITED = "exited"


@dataclass
class TerminalWorktreeConfig:
    """
    Configuration for a terminal's associated git worktree.

    Used for isolated development where terminals operate in
    separate git worktrees.
    """
    path: str  # Path to the worktree directory
    branch: str  # Branch name for the worktree
    spec_id: Optional[str] = None  # Associated spec ID if applicable

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "path": self.path,
            "branch": self.branch,
            "specId": self.spec_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TerminalWorktreeConfig":
        """Create from dictionary."""
        return cls(
            path=data.get("path", ""),
            branch=data.get("branch", ""),
            spec_id=data.get("specId"),
        )


@dataclass
class Terminal:
    """
    Represents a terminal session.

    Each terminal has a unique ID, title, status, and working directory.
    Terminals can be in Claude mode when running Claude Code.
    """
    id: str  # Unique terminal identifier
    title: str  # Display title
    status: TerminalStatus  # Current status
    cwd: str  # Current working directory
    created_at: datetime  # Creation timestamp
    is_claude_mode: bool = False  # Whether Claude Code is active
    claude_session_id: Optional[str] = None  # Claude Code session ID for resume
    is_restored: bool = False  # Whether terminal was restored from saved session
    associated_task_id: Optional[str] = None  # Associated task ID for context
    project_path: Optional[str] = None  # Project this terminal belongs to
    worktree_config: Optional[TerminalWorktreeConfig] = None  # Worktree config
    is_claude_busy: bool = False  # Whether Claude is actively processing
    output_buffer: List[str] = field(default_factory=list)  # Terminal output buffer

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        result = {
            "id": self.id,
            "title": self.title,
            "status": self.status,
            "cwd": self.cwd,
            "createdAt": self.created_at.isoformat(),
            "isClaudeMode": self.is_claude_mode,
            "isRestored": self.is_restored,
            "isClaudeBusy": self.is_claude_busy,
        }
        if self.claude_session_id:
            result["claudeSessionId"] = self.claude_session_id
        if self.associated_task_id:
            result["associatedTaskId"] = self.associated_task_id
        if self.project_path:
            result["projectPath"] = self.project_path
        if self.worktree_config:
            result["worktreeConfig"] = self.worktree_config.to_dict()
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Terminal":
        """Create from dictionary."""
        worktree_config = None
        if data.get("worktreeConfig"):
            worktree_config = TerminalWorktreeConfig.from_dict(data["worktreeConfig"])

        created_at = data.get("createdAt")
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)
        elif not isinstance(created_at, datetime):
            created_at = datetime.now()

        return cls(
            id=data.get("id", str(uuid.uuid4())),
            title=data.get("title", "Terminal"),
            status=data.get("status", TERMINAL_STATUS_IDLE),
            cwd=data.get("cwd", os.path.expanduser("~")),
            created_at=created_at,
            is_claude_mode=data.get("isClaudeMode", False),
            claude_session_id=data.get("claudeSessionId"),
            is_restored=data.get("isRestored", False),
            associated_task_id=data.get("associatedTaskId"),
            project_path=data.get("projectPath"),
            worktree_config=worktree_config,
            is_claude_busy=data.get("isClaudeBusy", False),
            output_buffer=data.get("outputBuffer", []),
        )


@dataclass
class TerminalSession:
    """
    Serializable terminal session for persistence.

    Used when saving/restoring terminal sessions.
    """
    id: str
    title: str
    cwd: str
    created_at: str  # ISO format string
    claude_session_id: Optional[str] = None
    output_buffer: Optional[str] = None  # Combined output as string
    project_path: Optional[str] = None
    worktree_config: Optional[TerminalWorktreeConfig] = None


def _find_terminal_index(terminals: List[Terminal], terminal_id: str) -> int:
    """Find terminal index by ID.

    Args:
        terminals: List of terminals
        terminal_id: Terminal ID to find

    Returns:
        Index of terminal, or -1 if not found
    """
    for i, t in enumerate(terminals):
        if t.id == terminal_id:
            return i
    return -1


class TerminalStore(Widget):
    """
    Manages terminal session state - equivalent to terminal-store.ts.

    This store handles:
    - List of terminal sessions
    - Currently active terminal
    - Terminal status updates
    - Claude mode management
    - Worktree configuration
    - Terminal session persistence

    Uses Textual's reactive attributes for automatic UI updates.

    Example:
        store = TerminalStore()
        terminal = store.add_terminal("/home/user/project")
        store.set_active_terminal(terminal.id)
        store.set_claude_mode(terminal.id, True)
    """

    # Reactive attributes for state that should trigger UI updates
    terminals: List[Terminal] = reactive(list, init=False)
    active_terminal_id: Optional[str] = reactive(None, init=False)
    max_terminals: int = reactive(12, init=False)
    has_restored_sessions: bool = reactive(False, init=False)

    def __init__(
        self,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the terminal store.

        Args:
            name: Widget name
            id: Widget ID
            classes: CSS classes
        """
        super().__init__(name=name, id=id, classes=classes)
        # Initialize reactive lists properly
        self.terminals = []

    # ========================================
    # Core State Setters
    # ========================================

    def set_terminals(self, terminals: List[Terminal]) -> None:
        """Set the terminals list.

        Args:
            terminals: List of Terminal instances
        """
        self.terminals = list(terminals)

    def set_active_terminal(self, terminal_id: Optional[str]) -> None:
        """Set the active terminal.

        Args:
            terminal_id: ID of terminal to make active, or None
        """
        self.active_terminal_id = terminal_id

    def set_has_restored_sessions(self, value: bool) -> None:
        """Set whether sessions have been restored.

        Args:
            value: Whether sessions have been restored
        """
        self.has_restored_sessions = value

    def clear_all_terminals(self) -> None:
        """Clear all terminals and reset state."""
        self.terminals = []
        self.active_terminal_id = None
        self.has_restored_sessions = False

    # ========================================
    # Terminal Management
    # ========================================

    def add_terminal(
        self,
        cwd: Optional[str] = None,
        project_path: Optional[str] = None,
    ) -> Optional[Terminal]:
        """Add a new terminal.

        Args:
            cwd: Working directory for the terminal
            project_path: Project this terminal belongs to

        Returns:
            New Terminal instance, or None if max terminals reached
        """
        if len(self.terminals) >= self.max_terminals:
            return None

        new_terminal = Terminal(
            id=str(uuid.uuid4()),
            title=f"Terminal {len(self.terminals) + 1}",
            status=TERMINAL_STATUS_IDLE,
            cwd=cwd or os.path.expanduser("~"),
            created_at=datetime.now(),
            is_claude_mode=False,
            project_path=project_path,
        )

        self.terminals = [*self.terminals, new_terminal]
        self.active_terminal_id = new_terminal.id

        return new_terminal

    def add_restored_terminal(self, session: TerminalSession) -> Terminal:
        """Add a terminal restored from a saved session.

        Args:
            session: Saved terminal session data

        Returns:
            Restored Terminal instance
        """
        # Check if terminal already exists
        existing_idx = _find_terminal_index(self.terminals, session.id)
        if existing_idx != -1:
            return self.terminals[existing_idx]

        # Parse created_at
        try:
            created_at = datetime.fromisoformat(session.created_at)
        except (ValueError, TypeError):
            created_at = datetime.now()

        restored_terminal = Terminal(
            id=session.id,
            title=session.title,
            status=TERMINAL_STATUS_IDLE,  # Will be updated when PTY is created
            cwd=session.cwd,
            created_at=created_at,
            # Reset Claude mode to false - Claude Code is killed on app restart
            # Keep claude_session_id so users can resume
            is_claude_mode=False,
            claude_session_id=session.claude_session_id,
            is_restored=True,
            project_path=session.project_path,
            worktree_config=session.worktree_config,
        )

        # Restore output buffer if available
        if session.output_buffer:
            restored_terminal.output_buffer = session.output_buffer.split("\n")

        self.terminals = [*self.terminals, restored_terminal]

        # Set as active if no active terminal
        if not self.active_terminal_id:
            self.active_terminal_id = restored_terminal.id

        return restored_terminal

    def remove_terminal(self, terminal_id: str) -> None:
        """Remove a terminal.

        Args:
            terminal_id: ID of terminal to remove
        """
        new_terminals = [t for t in self.terminals if t.id != terminal_id]

        # Update active terminal if needed
        new_active_id = self.active_terminal_id
        if self.active_terminal_id == terminal_id:
            if new_terminals:
                new_active_id = new_terminals[-1].id
            else:
                new_active_id = None

        self.terminals = new_terminals
        self.active_terminal_id = new_active_id

    def update_terminal(self, terminal_id: str, **updates) -> None:
        """Update a terminal's attributes.

        Args:
            terminal_id: ID of terminal to update
            **updates: Attributes to update
        """
        index = _find_terminal_index(self.terminals, terminal_id)
        if index == -1:
            return

        new_terminals = list(self.terminals)
        terminal = new_terminals[index]

        # Apply updates to terminal
        for key, value in updates.items():
            if hasattr(terminal, key):
                setattr(terminal, key, value)

        self.terminals = new_terminals

    def set_terminal_status(self, terminal_id: str, status: TerminalStatus) -> None:
        """Set a terminal's status.

        Args:
            terminal_id: ID of terminal to update
            status: New status value
        """
        index = _find_terminal_index(self.terminals, terminal_id)
        if index == -1:
            return

        new_terminals = list(self.terminals)
        new_terminals[index].status = status
        self.terminals = new_terminals

    def reorder_terminals(self, active_id: str, over_id: str) -> None:
        """Reorder terminals by moving one terminal over another.

        Args:
            active_id: ID of terminal being moved
            over_id: ID of terminal to move over
        """
        old_index = _find_terminal_index(self.terminals, active_id)
        new_index = _find_terminal_index(self.terminals, over_id)

        if old_index == -1 or new_index == -1:
            return

        # Create new list with reordered terminals
        new_terminals = list(self.terminals)
        terminal = new_terminals.pop(old_index)
        new_terminals.insert(new_index, terminal)
        self.terminals = new_terminals

    # ========================================
    # Claude Mode Management
    # ========================================

    def set_claude_mode(self, terminal_id: str, is_claude_mode: bool) -> None:
        """Set a terminal's Claude mode state.

        When entering Claude mode, status is set to 'claude-active'.
        When leaving Claude mode, status is set to 'running'.

        Args:
            terminal_id: ID of terminal to update
            is_claude_mode: Whether Claude mode is active
        """
        index = _find_terminal_index(self.terminals, terminal_id)
        if index == -1:
            return

        new_terminals = list(self.terminals)
        terminal = new_terminals[index]

        terminal.is_claude_mode = is_claude_mode
        terminal.status = TERMINAL_STATUS_CLAUDE_ACTIVE if is_claude_mode else TERMINAL_STATUS_RUNNING

        # Reset busy state when leaving Claude mode
        if not is_claude_mode:
            terminal.is_claude_busy = False

        self.terminals = new_terminals

    def set_claude_session_id(self, terminal_id: str, session_id: str) -> None:
        """Set a terminal's Claude session ID.

        Args:
            terminal_id: ID of terminal to update
            session_id: Claude Code session ID for resume
        """
        index = _find_terminal_index(self.terminals, terminal_id)
        if index == -1:
            return

        new_terminals = list(self.terminals)
        new_terminals[index].claude_session_id = session_id
        self.terminals = new_terminals

    def set_claude_busy(self, terminal_id: str, is_busy: bool) -> None:
        """Set a terminal's Claude busy state.

        Args:
            terminal_id: ID of terminal to update
            is_busy: Whether Claude is actively processing
        """
        index = _find_terminal_index(self.terminals, terminal_id)
        if index == -1:
            return

        new_terminals = list(self.terminals)
        new_terminals[index].is_claude_busy = is_busy
        self.terminals = new_terminals

    # ========================================
    # Task and Worktree Configuration
    # ========================================

    def set_associated_task(
        self,
        terminal_id: str,
        task_id: Optional[str],
    ) -> None:
        """Set a terminal's associated task.

        Args:
            terminal_id: ID of terminal to update
            task_id: Task ID to associate, or None to clear
        """
        index = _find_terminal_index(self.terminals, terminal_id)
        if index == -1:
            return

        new_terminals = list(self.terminals)
        new_terminals[index].associated_task_id = task_id
        self.terminals = new_terminals

    def set_worktree_config(
        self,
        terminal_id: str,
        config: Optional[TerminalWorktreeConfig],
    ) -> None:
        """Set a terminal's worktree configuration.

        Args:
            terminal_id: ID of terminal to update
            config: Worktree configuration, or None to clear
        """
        index = _find_terminal_index(self.terminals, terminal_id)
        if index == -1:
            return

        new_terminals = list(self.terminals)
        new_terminals[index].worktree_config = config
        self.terminals = new_terminals

    # ========================================
    # Output Buffer Management
    # ========================================

    def append_output(self, terminal_id: str, output: str) -> None:
        """Append output to a terminal's buffer.

        Args:
            terminal_id: ID of terminal to update
            output: Output string to append
        """
        index = _find_terminal_index(self.terminals, terminal_id)
        if index == -1:
            return

        new_terminals = list(self.terminals)
        new_terminals[index].output_buffer.append(output)
        self.terminals = new_terminals

    def clear_output(self, terminal_id: str) -> None:
        """Clear a terminal's output buffer.

        Args:
            terminal_id: ID of terminal to clear
        """
        index = _find_terminal_index(self.terminals, terminal_id)
        if index == -1:
            return

        new_terminals = list(self.terminals)
        new_terminals[index].output_buffer = []
        self.terminals = new_terminals

    # ========================================
    # Selectors (Computed Properties)
    # ========================================

    def get_terminal(self, terminal_id: str) -> Optional[Terminal]:
        """Get a terminal by ID.

        Args:
            terminal_id: Terminal ID to find

        Returns:
            Terminal instance or None
        """
        index = _find_terminal_index(self.terminals, terminal_id)
        if index == -1:
            return None
        return self.terminals[index]

    def get_active_terminal(self) -> Optional[Terminal]:
        """Get the currently active terminal.

        Returns:
            Active Terminal instance or None
        """
        if not self.active_terminal_id:
            return None
        return self.get_terminal(self.active_terminal_id)

    def can_add_terminal(self, project_path: Optional[str] = None) -> bool:
        """Check if a new terminal can be added.

        Args:
            project_path: Optional project path to filter by

        Returns:
            True if under the terminal limit
        """
        # Count only non-exited terminals, optionally filtered by project
        active_terminals = [
            t for t in self.terminals
            if t.status != TERMINAL_STATUS_EXITED
            and (not project_path or t.project_path == project_path or not t.project_path)
        ]
        return len(active_terminals) < self.max_terminals

    def get_terminals_for_project(self, project_path: str) -> List[Terminal]:
        """Get all terminals for a specific project.

        Args:
            project_path: Project path to filter by

        Returns:
            List of terminals for the project
        """
        return [t for t in self.terminals if t.project_path == project_path]

    def get_worktree_count(self) -> int:
        """Get the count of terminals with worktree configurations.

        Returns:
            Number of terminals with worktrees
        """
        return len([t for t in self.terminals if t.worktree_config])

    def get_terminals_by_status(self, status: TerminalStatus) -> List[Terminal]:
        """Get all terminals with a specific status.

        Args:
            status: Status to filter by

        Returns:
            List of matching terminals
        """
        return [t for t in self.terminals if t.status == status]

    def get_claude_active_terminals(self) -> List[Terminal]:
        """Get all terminals in Claude mode.

        Returns:
            List of terminals with Claude active
        """
        return [t for t in self.terminals if t.is_claude_mode]

    # ========================================
    # Watchers (Side Effects)
    # ========================================

    def watch_active_terminal_id(
        self,
        old_value: Optional[str],
        new_value: Optional[str],
    ) -> None:
        """React to active terminal changes.

        Args:
            old_value: Previous terminal ID
            new_value: New terminal ID
        """
        try:
            self.log.info(f"Active terminal changed: {old_value} -> {new_value}")
        except Exception:
            # May fail during init if no active app context
            pass

    def watch_terminals(
        self,
        old_value: List[Terminal],
        new_value: List[Terminal],
    ) -> None:
        """React to terminals list changes.

        Args:
            old_value: Previous terminals list
            new_value: New terminals list
        """
        try:
            self.log.info(f"Terminals updated: {len(old_value)} -> {len(new_value)}")
        except Exception:
            # May fail during init if no active app context
            pass

    # ========================================
    # Session Persistence
    # ========================================

    def get_sessions_for_project(self, project_path: str) -> List[TerminalSession]:
        """Get terminal sessions for a project as serializable objects.

        Args:
            project_path: Project path to filter by

        Returns:
            List of TerminalSession objects for persistence
        """
        sessions = []
        for terminal in self.get_terminals_for_project(project_path):
            session = TerminalSession(
                id=terminal.id,
                title=terminal.title,
                cwd=terminal.cwd,
                created_at=terminal.created_at.isoformat(),
                claude_session_id=terminal.claude_session_id,
                output_buffer="\n".join(terminal.output_buffer) if terminal.output_buffer else None,
                project_path=terminal.project_path,
                worktree_config=terminal.worktree_config,
            )
            sessions.append(session)
        return sessions

    def focus_next_terminal(self) -> Optional[Terminal]:
        """Focus the next terminal in the list.

        Returns:
            Newly focused terminal or None
        """
        if not self.terminals:
            return None

        if not self.active_terminal_id:
            self.active_terminal_id = self.terminals[0].id
            return self.terminals[0]

        current_index = _find_terminal_index(self.terminals, self.active_terminal_id)
        if current_index == -1:
            self.active_terminal_id = self.terminals[0].id
            return self.terminals[0]

        next_index = (current_index + 1) % len(self.terminals)
        self.active_terminal_id = self.terminals[next_index].id
        return self.terminals[next_index]

    def focus_previous_terminal(self) -> Optional[Terminal]:
        """Focus the previous terminal in the list.

        Returns:
            Newly focused terminal or None
        """
        if not self.terminals:
            return None

        if not self.active_terminal_id:
            self.active_terminal_id = self.terminals[-1].id
            return self.terminals[-1]

        current_index = _find_terminal_index(self.terminals, self.active_terminal_id)
        if current_index == -1:
            self.active_terminal_id = self.terminals[-1].id
            return self.terminals[-1]

        prev_index = (current_index - 1) % len(self.terminals)
        self.active_terminal_id = self.terminals[prev_index].id
        return self.terminals[prev_index]
