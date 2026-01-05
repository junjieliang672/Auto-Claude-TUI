"""
Project Store - State management for projects.

This module provides the ProjectStore class which manages:
- Project list and selection state
- Tab management for open projects
- Active project tracking
- Project state persistence

Equivalent to: apps/frontend/src/renderer/stores/project-store.ts
"""

from __future__ import annotations

from typing import List, Optional

from textual.reactive import reactive
from textual.widget import Widget

from utils.backend import Project, get_backend_client


class ProjectStore(Widget):
    """
    Manages project state - equivalent to project-store.ts.

    This store handles:
    - List of available projects
    - Currently selected project
    - Open project tabs
    - Tab ordering for drag-and-drop style reordering

    Uses Textual's reactive attributes for automatic UI updates.

    Example:
        store = ProjectStore()
        store.load_projects()
        store.select_project("project-123")
        store.open_project_tab("project-123")
    """

    # Reactive attributes for state that should trigger UI updates
    # Note: Using descriptor syntax as specified in spec.md
    projects: List[Project] = reactive(list, init=False)
    selected_project_id: Optional[str] = reactive(None, init=False)
    active_project_id: Optional[str] = reactive(None, init=False)
    open_project_ids: List[str] = reactive(list, init=False)
    tab_order: List[str] = reactive(list, init=False)
    is_loading: bool = reactive(False, init=False)
    error: Optional[str] = reactive(None, init=False)

    def __init__(
        self,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the project store.

        Args:
            name: Widget name
            id: Widget ID
            classes: CSS classes
        """
        super().__init__(name=name, id=id, classes=classes)
        # Initialize reactive lists properly
        self.projects = []
        self.open_project_ids = []
        self.tab_order = []

    # ========================================
    # Core State Setters
    # ========================================

    def set_projects(self, projects: List[Project]) -> None:
        """Set the projects list.

        Args:
            projects: List of Project instances
        """
        self.projects = list(projects)

    def set_loading(self, loading: bool) -> None:
        """Set the loading state.

        Args:
            loading: Whether loading is in progress
        """
        self.is_loading = loading

    def set_error(self, error: Optional[str]) -> None:
        """Set the error message.

        Args:
            error: Error message or None to clear
        """
        self.error = error

    # ========================================
    # Project Management
    # ========================================

    def add_project(self, project: Project) -> None:
        """Add a project to the list.

        Args:
            project: Project instance to add
        """
        self.projects = [*self.projects, project]

    def remove_project(self, project_id: str) -> None:
        """Remove a project from the list.

        Args:
            project_id: ID of project to remove
        """
        # Clear selection if removing selected project
        if self.selected_project_id == project_id:
            self.selected_project_id = None

        # Remove from projects list
        self.projects = [p for p in self.projects if p.id != project_id]

        # Also close tab if open
        if project_id in self.open_project_ids:
            self.close_project_tab(project_id)

    def update_project(self, project_id: str, **updates) -> None:
        """Update a project's attributes.

        Args:
            project_id: ID of project to update
            **updates: Attributes to update
        """
        updated_projects = []
        for p in self.projects:
            if p.id == project_id:
                # Create updated project (dataclass doesn't support direct update)
                # Copy attributes and apply updates
                project_dict = {
                    "id": p.id,
                    "name": updates.get("name", p.name),
                    "path": updates.get("path", p.path),
                    "auto_build_path": updates.get("auto_build_path", p.auto_build_path),
                    "settings": updates.get("settings", p.settings),
                    "created_at": p.created_at,
                    "updated_at": p.updated_at,
                }
                updated_projects.append(Project(**project_dict))
            else:
                updated_projects.append(p)
        self.projects = updated_projects

    def select_project(self, project_id: Optional[str]) -> None:
        """Select a project.

        Args:
            project_id: ID of project to select, or None to deselect
        """
        self.selected_project_id = project_id

    # ========================================
    # Tab Management
    # ========================================

    def open_project_tab(self, project_id: str) -> None:
        """Open a project tab.

        If the project isn't already open, adds it to open_project_ids
        and tab_order, then makes it active.

        Args:
            project_id: ID of project to open
        """
        if project_id not in self.open_project_ids:
            # Add to open list
            self.open_project_ids = [*self.open_project_ids, project_id]

            # Add to tab order if not present
            if project_id not in self.tab_order:
                self.tab_order = [*self.tab_order, project_id]

        # Make it active
        self.set_active_project(project_id)

    def close_project_tab(self, project_id: str) -> None:
        """Close a project tab.

        Removes the project from open tabs and selects another
        project if the closed one was active.

        Args:
            project_id: ID of project tab to close
        """
        # Remove from open list
        new_open_ids = [id for id in self.open_project_ids if id != project_id]
        new_tab_order = [id for id in self.tab_order if id != project_id]

        # If closing active project, select another one
        new_active_id = self.active_project_id
        if self.active_project_id == project_id:
            if new_tab_order:
                new_active_id = new_tab_order[0]
            else:
                new_active_id = None

        self.open_project_ids = new_open_ids
        self.tab_order = new_tab_order
        self.active_project_id = new_active_id

        # Also update selected for backward compatibility
        if new_active_id != self.selected_project_id:
            self.selected_project_id = new_active_id

    def set_active_project(self, project_id: Optional[str]) -> None:
        """Set the active project (current tab).

        Args:
            project_id: ID of project to make active
        """
        self.active_project_id = project_id
        # Also update selected for backward compatibility
        self.select_project(project_id)

    def reorder_tabs(self, from_index: int, to_index: int) -> None:
        """Reorder tabs by moving a tab from one position to another.

        Args:
            from_index: Source position
            to_index: Destination position
        """
        new_tab_order = list(self.tab_order)
        if 0 <= from_index < len(new_tab_order) and 0 <= to_index < len(new_tab_order):
            moved_tab = new_tab_order.pop(from_index)
            new_tab_order.insert(to_index, moved_tab)
            self.tab_order = new_tab_order

    # ========================================
    # Selectors (Computed Properties)
    # ========================================

    def get_selected_project(self) -> Optional[Project]:
        """Get the currently selected project.

        Returns:
            Selected Project instance or None
        """
        if not self.selected_project_id:
            return None
        return next(
            (p for p in self.projects if p.id == self.selected_project_id),
            None
        )

    def get_active_project(self) -> Optional[Project]:
        """Get the currently active project (active tab).

        Returns:
            Active Project instance or None
        """
        if not self.active_project_id:
            return None
        return next(
            (p for p in self.projects if p.id == self.active_project_id),
            None
        )

    def get_open_projects(self) -> List[Project]:
        """Get all open projects.

        Returns:
            List of open Project instances
        """
        return [p for p in self.projects if p.id in self.open_project_ids]

    def get_project_tabs(self) -> List[Project]:
        """Get open projects in tab order.

        Returns ordered list of projects based on tab_order,
        with any open projects not in tab_order appended.

        Returns:
            List of Project instances in tab order
        """
        # Get projects in tab order
        ordered = []
        for project_id in self.tab_order:
            project = next((p for p in self.projects if p.id == project_id), None)
            if project:
                ordered.append(project)

        # Add any open projects not in tab order
        for project in self.projects:
            if project.id in self.open_project_ids and project.id not in self.tab_order:
                ordered.append(project)

        return ordered

    def get_project_by_id(self, project_id: str) -> Optional[Project]:
        """Get a project by ID.

        Args:
            project_id: Project ID to find

        Returns:
            Project instance or None
        """
        return next((p for p in self.projects if p.id == project_id), None)

    # ========================================
    # Watchers (Side Effects)
    # ========================================

    def watch_selected_project_id(
        self, old_value: Optional[str], new_value: Optional[str]
    ) -> None:
        """React to project selection changes.

        Args:
            old_value: Previous project ID
            new_value: New project ID
        """
        self.log.info(f"Project selection changed: {old_value} -> {new_value}")

    def watch_active_project_id(
        self, old_value: Optional[str], new_value: Optional[str]
    ) -> None:
        """React to active project changes.

        Args:
            old_value: Previous active project ID
            new_value: New active project ID
        """
        self.log.info(f"Active project changed: {old_value} -> {new_value}")

    def watch_projects(
        self, old_value: List[Project], new_value: List[Project]
    ) -> None:
        """React to projects list changes.

        Args:
            old_value: Previous projects list
            new_value: New projects list
        """
        self.log.info(f"Projects updated: {len(old_value)} -> {len(new_value)}")

    # ========================================
    # Backend Integration
    # ========================================

    def load_projects(self) -> None:
        """Load projects from backend.

        This is a synchronous method that should be called from
        an async context using run_worker or similar.
        """
        self.set_loading(True)
        self.set_error(None)

        try:
            client = get_backend_client()
            projects = client.list_projects()
            self.set_projects(projects)

            # Clean up tab state - remove any IDs that no longer exist
            valid_ids = {p.id for p in projects}
            self.open_project_ids = [
                id for id in self.open_project_ids if id in valid_ids
            ]
            self.tab_order = [id for id in self.tab_order if id in valid_ids]

            if self.active_project_id and self.active_project_id not in valid_ids:
                self.active_project_id = None
            if self.selected_project_id and self.selected_project_id not in valid_ids:
                self.selected_project_id = None

            # Select first project if none selected
            if not self.selected_project_id and projects:
                self.select_project(projects[0].id)

        except Exception as e:
            self.set_error(str(e))
        finally:
            self.set_loading(False)

    def add_project_from_path(self, project_path: str) -> Optional[Project]:
        """Add a project by path.

        Args:
            project_path: Path to project directory

        Returns:
            Added Project instance or None on failure
        """
        try:
            client = get_backend_client()
            project = client.add_project(project_path)

            if project:
                self.add_project(project)
                self.select_project(project.id)
                self.open_project_tab(project.id)
                return project
            else:
                self.set_error("Failed to add project")
                return None

        except Exception as e:
            self.set_error(str(e))
            return None

    def remove_project_by_id(self, project_id: str) -> bool:
        """Remove a project by ID.

        Args:
            project_id: ID of project to remove

        Returns:
            True if successful
        """
        try:
            client = get_backend_client()
            if client.remove_project(project_id):
                self.remove_project(project_id)
                return True
            return False

        except Exception:
            return False
