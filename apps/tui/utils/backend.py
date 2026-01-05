"""
Backend Integration Layer
=========================

Integration layer for communicating with the existing Python backend.
Provides unified API for:
- Project discovery and management
- Task/spec loading and operations
- Settings persistence
- Backend process management

This layer bridges the TUI with the existing backend functionality,
reusing the same data structures and file formats.
"""

import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, TypedDict

# Type definitions matching frontend types
TaskStatus = str  # 'backlog' | 'in_progress' | 'ai_review' | 'human_review' | 'done'
SubtaskStatus = str  # 'pending' | 'in_progress' | 'completed' | 'failed'


class NotificationSettings(TypedDict, total=False):
    """Notification settings for a project."""
    on_task_complete: bool
    on_task_failed: bool
    on_review_needed: bool
    sound: bool


class ProjectSettings(TypedDict, total=False):
    """Project-specific settings."""
    model: str
    memory_backend: str  # 'graphiti' | 'file'
    linear_sync: bool
    linear_team_id: Optional[str]
    notifications: NotificationSettings
    graphiti_mcp_enabled: bool
    graphiti_mcp_url: Optional[str]
    main_branch: Optional[str]
    use_claude_md: Optional[bool]


@dataclass
class Project:
    """Represents an Auto Claude project."""
    id: str
    name: str
    path: str
    auto_build_path: str
    settings: ProjectSettings
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_path(cls, project_path: Path) -> Optional["Project"]:
        """Create a Project from a directory path.

        Args:
            project_path: Path to project directory

        Returns:
            Project instance if valid, None otherwise
        """
        auto_claude_dir = project_path / ".auto-claude"
        if not auto_claude_dir.exists():
            return None

        # Generate ID from path
        project_id = str(project_path.resolve()).replace("/", "_").replace("\\", "_")

        # Load settings from .env if exists
        settings: ProjectSettings = {
            "model": "sonnet",
            "memory_backend": "file",
            "linear_sync": False,
            "notifications": {
                "on_task_complete": True,
                "on_task_failed": True,
                "on_review_needed": True,
                "sound": False,
            },
            "graphiti_mcp_enabled": False,
        }

        env_file = auto_claude_dir / ".env"
        if env_file.exists():
            settings = cls._load_settings_from_env(env_file, settings)

        return cls(
            id=project_id,
            name=project_path.name,
            path=str(project_path),
            auto_build_path=str(auto_claude_dir),
            settings=settings,
            created_at=datetime.fromtimestamp(auto_claude_dir.stat().st_ctime),
            updated_at=datetime.fromtimestamp(auto_claude_dir.stat().st_mtime),
        )

    @staticmethod
    def _load_settings_from_env(
        env_file: Path, defaults: ProjectSettings
    ) -> ProjectSettings:
        """Load project settings from .env file."""
        settings = defaults.copy()

        try:
            with open(env_file, "r") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if "=" in line:
                        key, value = line.split("=", 1)
                        key = key.strip()
                        value = value.strip().strip('"').strip("'")

                        if key == "AUTO_BUILD_MODEL":
                            settings["model"] = value
                        elif key == "GRAPHITI_ENABLED" and value.lower() == "true":
                            settings["memory_backend"] = "graphiti"
                        elif key == "LINEAR_ENABLED" and value.lower() == "true":
                            settings["linear_sync"] = True
                        elif key == "LINEAR_TEAM_ID":
                            settings["linear_team_id"] = value
                        elif key == "GRAPHITI_MCP_ENABLED" and value.lower() == "true":
                            settings["graphiti_mcp_enabled"] = True
                        elif key == "DEFAULT_BRANCH":
                            settings["main_branch"] = value
        except Exception:
            pass  # Return defaults on error

        return settings


@dataclass
class Subtask:
    """Represents a subtask in an implementation plan."""
    id: str
    title: str
    description: str
    status: SubtaskStatus
    files: List[str] = field(default_factory=list)
    verification: Optional[Dict[str, Any]] = None


@dataclass
class Task:
    """Represents a task/spec in Auto Claude."""
    id: str
    spec_id: str
    project_id: str
    title: str
    description: str
    status: TaskStatus
    subtasks: List[Subtask]
    logs: List[str]
    metadata: Optional[Dict[str, Any]] = None
    specs_path: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @classmethod
    def from_spec_dir(cls, spec_dir: Path, project_id: str) -> Optional["Task"]:
        """Create a Task from a spec directory.

        Args:
            spec_dir: Path to spec directory
            project_id: ID of parent project

        Returns:
            Task instance if valid, None otherwise
        """
        spec_file = spec_dir / "spec.md"
        if not spec_file.exists():
            return None

        spec_id = spec_dir.name

        # Load spec.md for title/description
        title = spec_id
        description = ""
        try:
            with open(spec_file, "r") as f:
                content = f.read()
                lines = content.strip().split("\n")
                if lines:
                    # Extract title from first markdown heading
                    for line in lines:
                        if line.startswith("# "):
                            title = line[2:].strip()
                            break
                    # Use first paragraph as description
                    in_overview = False
                    for line in lines:
                        if "## Overview" in line:
                            in_overview = True
                            continue
                        if in_overview and line.strip() and not line.startswith("#"):
                            description = line.strip()
                            break
        except Exception:
            pass

        # Load implementation plan for subtasks and status
        subtasks: List[Subtask] = []
        status: TaskStatus = "backlog"

        plan_file = spec_dir / "implementation_plan.json"
        if plan_file.exists():
            try:
                with open(plan_file, "r") as f:
                    plan = json.load(f)

                # Extract feature/title from plan
                if plan.get("feature"):
                    title = plan["feature"]
                elif plan.get("title"):
                    title = plan["title"]

                # Extract subtasks from phases
                for phase in plan.get("phases", []):
                    for st in phase.get("subtasks", []):
                        subtasks.append(Subtask(
                            id=st.get("id", ""),
                            title=st.get("description", ""),
                            description=st.get("description", ""),
                            status=st.get("status", "pending"),
                            files=[],
                            verification=st.get("verification"),
                        ))

                # Determine status from plan
                status = plan.get("status", "backlog")
                if status == "in_progress":
                    # Check if any subtask is in progress
                    any_in_progress = any(s.status == "in_progress" for s in subtasks)
                    if not any_in_progress:
                        any_completed = any(s.status == "completed" for s in subtasks)
                        if any_completed:
                            status = "in_progress"
            except Exception:
                pass

        # Load task metadata
        metadata: Optional[Dict[str, Any]] = None
        metadata_file = spec_dir / "task_metadata.json"
        if metadata_file.exists():
            try:
                with open(metadata_file, "r") as f:
                    metadata = json.load(f)
            except Exception:
                pass

        return cls(
            id=spec_id,
            spec_id=spec_id,
            project_id=project_id,
            title=title,
            description=description,
            status=status,
            subtasks=subtasks,
            logs=[],
            metadata=metadata,
            specs_path=str(spec_dir),
            created_at=datetime.fromtimestamp(spec_dir.stat().st_ctime),
            updated_at=datetime.fromtimestamp(spec_dir.stat().st_mtime),
        )


@dataclass
class AppSettings:
    """Application-wide settings."""
    theme: str = "dark"
    color_theme: str = "default"
    default_model: str = "sonnet"
    language: str = "en"
    notifications: NotificationSettings = field(default_factory=lambda: {
        "on_task_complete": True,
        "on_task_failed": True,
        "on_review_needed": True,
        "sound": False,
    })
    onboarding_completed: bool = False

    @classmethod
    def load(cls, config_path: Optional[Path] = None) -> "AppSettings":
        """Load settings from config file or environment."""
        settings = cls()

        # Try loading from config file
        if config_path and config_path.exists():
            try:
                with open(config_path, "r") as f:
                    data = json.load(f)
                    settings.theme = data.get("theme", settings.theme)
                    settings.color_theme = data.get("colorTheme", settings.color_theme)
                    settings.default_model = data.get("defaultModel", settings.default_model)
                    settings.language = data.get("language", settings.language)
                    settings.onboarding_completed = data.get("onboardingCompleted", False)
            except Exception:
                pass

        return settings

    def save(self, config_path: Path) -> bool:
        """Save settings to config file."""
        try:
            config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(config_path, "w") as f:
                json.dump({
                    "theme": self.theme,
                    "colorTheme": self.color_theme,
                    "defaultModel": self.default_model,
                    "language": self.language,
                    "onboardingCompleted": self.onboarding_completed,
                    "notifications": self.notifications,
                }, f, indent=2)
            return True
        except Exception:
            return False


class BackendClient:
    """
    Client for communicating with the Auto Claude backend.

    Provides methods for:
    - Project discovery and management
    - Task/spec loading and operations
    - Settings persistence
    - Running backend processes

    Example:
        client = BackendClient()
        projects = client.list_projects()
        tasks = client.get_tasks(projects[0].id)
    """

    def __init__(
        self,
        config_dir: Optional[Path] = None,
        backend_path: Optional[Path] = None,
    ):
        """Initialize the backend client.

        Args:
            config_dir: Directory for app configuration (default: ~/.auto-claude-tui)
            backend_path: Path to backend directory (default: auto-detect)
        """
        self._config_dir = config_dir or Path.home() / ".auto-claude-tui"
        self._backend_path = backend_path or self._find_backend_path()
        self._projects_file = self._config_dir / "projects.json"
        self._settings_file = self._config_dir / "settings.json"
        self._running_processes: Dict[str, subprocess.Popen] = {}

        # Ensure config directory exists
        self._config_dir.mkdir(parents=True, exist_ok=True)

    def _find_backend_path(self) -> Optional[Path]:
        """Find the backend directory path."""
        # Check if we're in the auto-claude repo
        current = Path(__file__).parent
        for _ in range(5):  # Go up max 5 levels
            backend = current / "apps" / "backend"
            if backend.exists() and (backend / "run.py").exists():
                return backend
            current = current.parent
        return None

    # ========================================
    # Project Management
    # ========================================

    def list_projects(self) -> List[Project]:
        """Get all registered projects.

        Returns:
            List of Project instances
        """
        projects: List[Project] = []

        # Load from projects.json
        if self._projects_file.exists():
            try:
                with open(self._projects_file, "r") as f:
                    data = json.load(f)
                    for project_data in data.get("projects", []):
                        project_path = Path(project_data.get("path", ""))
                        if project_path.exists():
                            project = Project.from_path(project_path)
                            if project:
                                projects.append(project)
            except Exception:
                pass

        return projects

    def add_project(self, project_path: str) -> Optional[Project]:
        """Add a project by path.

        Args:
            project_path: Path to project directory

        Returns:
            Project instance if successful, None otherwise
        """
        path = Path(project_path)
        if not path.exists():
            return None

        # Initialize .auto-claude if needed
        auto_claude_dir = path / ".auto-claude"
        if not auto_claude_dir.exists():
            auto_claude_dir.mkdir(parents=True)
            (auto_claude_dir / "specs").mkdir(exist_ok=True)

        project = Project.from_path(path)
        if not project:
            return None

        # Add to projects.json
        projects_data: Dict[str, Any] = {"projects": []}
        if self._projects_file.exists():
            try:
                with open(self._projects_file, "r") as f:
                    projects_data = json.load(f)
            except Exception:
                pass

        # Check if already exists
        existing_paths = [p.get("path") for p in projects_data.get("projects", [])]
        if str(path.resolve()) not in existing_paths:
            projects_data["projects"].append({
                "path": str(path.resolve()),
                "name": project.name,
                "addedAt": datetime.now().isoformat(),
            })

            try:
                with open(self._projects_file, "w") as f:
                    json.dump(projects_data, f, indent=2)
            except Exception:
                pass

        return project

    def remove_project(self, project_id: str) -> bool:
        """Remove a project from the registry (doesn't delete files).

        Args:
            project_id: Project ID to remove

        Returns:
            True if successful
        """
        if not self._projects_file.exists():
            return False

        try:
            with open(self._projects_file, "r") as f:
                data = json.load(f)

            # Find and remove project
            projects = data.get("projects", [])
            data["projects"] = [
                p for p in projects
                if str(Path(p.get("path", "")).resolve()).replace("/", "_").replace("\\", "_") != project_id
            ]

            with open(self._projects_file, "w") as f:
                json.dump(data, f, indent=2)

            return True
        except Exception:
            return False

    # ========================================
    # Task/Spec Management
    # ========================================

    def get_tasks(self, project_id: str) -> List[Task]:
        """Get all tasks for a project.

        Args:
            project_id: Project ID

        Returns:
            List of Task instances
        """
        tasks: List[Task] = []

        # Find project path from ID
        project_path = self._get_project_path(project_id)
        if not project_path:
            return tasks

        specs_dir = project_path / ".auto-claude" / "specs"
        if not specs_dir.exists():
            return tasks

        # Load tasks from spec directories
        for spec_dir in sorted(specs_dir.iterdir()):
            if spec_dir.is_dir():
                task = Task.from_spec_dir(spec_dir, project_id)
                if task:
                    tasks.append(task)

        return tasks

    def get_task(self, task_id: str, project_id: str) -> Optional[Task]:
        """Get a specific task.

        Args:
            task_id: Task/spec ID
            project_id: Project ID

        Returns:
            Task instance if found
        """
        project_path = self._get_project_path(project_id)
        if not project_path:
            return None

        spec_dir = project_path / ".auto-claude" / "specs" / task_id
        if not spec_dir.exists():
            return None

        return Task.from_spec_dir(spec_dir, project_id)

    def update_task_status(self, task_id: str, project_id: str, status: TaskStatus) -> bool:
        """Update task status.

        Args:
            task_id: Task/spec ID
            project_id: Project ID
            status: New status

        Returns:
            True if successful
        """
        project_path = self._get_project_path(project_id)
        if not project_path:
            return False

        plan_file = project_path / ".auto-claude" / "specs" / task_id / "implementation_plan.json"
        if not plan_file.exists():
            return False

        try:
            with open(plan_file, "r") as f:
                plan = json.load(f)

            plan["status"] = status
            plan["updated_at"] = datetime.now().isoformat()

            with open(plan_file, "w") as f:
                json.dump(plan, f, indent=2)

            return True
        except Exception:
            return False

    # ========================================
    # Settings
    # ========================================

    def _load_profiles_data(self) -> Optional[Dict[str, Any]]:
        """Load profiles data from config file.

        Returns:
            Dictionary with profiles data or None
        """
        profiles_file = self._config_dir / "profiles.json"
        if profiles_file.exists():
            try:
                with open(profiles_file, "r") as f:
                    return json.load(f)
            except Exception:
                pass
        return None

    def _save_profiles_data(self, data: Dict[str, Any]) -> bool:
        """Save profiles data to config file.

        Args:
            data: Profiles data to save

        Returns:
            True if successful
        """
        profiles_file = self._config_dir / "profiles.json"
        try:
            with open(profiles_file, "w") as f:
                json.dump(data, f, indent=2)
            return True
        except Exception:
            return False

    def get_settings(self) -> AppSettings:
        """Get application settings.

        Returns:
            AppSettings instance
        """
        return AppSettings.load(self._settings_file)

    def save_settings(self, settings: AppSettings) -> bool:
        """Save application settings.

        Args:
            settings: Settings to save

        Returns:
            True if successful
        """
        return settings.save(self._settings_file)

    def update_settings(self, updates: Dict[str, Any]) -> bool:
        """Update specific settings.

        Args:
            updates: Dictionary of settings to update

        Returns:
            True if successful
        """
        settings = self.get_settings()

        for key, value in updates.items():
            if hasattr(settings, key):
                setattr(settings, key, value)

        return self.save_settings(settings)

    # ========================================
    # Backend Process Management
    # ========================================

    def start_task(
        self,
        task_id: str,
        project_id: str,
        options: Optional[Dict[str, Any]] = None,
        on_output: Optional[Callable[[str], None]] = None,
    ) -> bool:
        """Start a task execution.

        Args:
            task_id: Task/spec ID
            project_id: Project ID
            options: Task options (parallel, workers, model, etc.)
            on_output: Callback for process output

        Returns:
            True if task started successfully
        """
        if not self._backend_path:
            return False

        project_path = self._get_project_path(project_id)
        if not project_path:
            return False

        options = options or {}

        # Build command
        cmd = [
            sys.executable,
            str(self._backend_path / "run.py"),
            "--spec", task_id,
            "--project-dir", str(project_path),
            "--auto-continue",
        ]

        if options.get("model"):
            cmd.extend(["--model", options["model"]])
        if options.get("base_branch"):
            cmd.extend(["--base-branch", options["base_branch"]])
        if options.get("skip_qa"):
            cmd.append("--skip-qa")

        # Start process
        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=str(project_path),
            )
            self._running_processes[task_id] = process
            return True
        except Exception:
            return False

    def stop_task(self, task_id: str) -> bool:
        """Stop a running task.

        Args:
            task_id: Task/spec ID

        Returns:
            True if task was stopped
        """
        process = self._running_processes.get(task_id)
        if process:
            try:
                process.terminate()
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
            finally:
                del self._running_processes[task_id]
            return True
        return False

    def is_task_running(self, task_id: str) -> bool:
        """Check if a task is currently running.

        Args:
            task_id: Task/spec ID

        Returns:
            True if task is running
        """
        process = self._running_processes.get(task_id)
        if process:
            return process.poll() is None
        return False

    # ========================================
    # Helpers
    # ========================================

    def _get_project_path(self, project_id: str) -> Optional[Path]:
        """Get project path from ID.

        Args:
            project_id: Project ID

        Returns:
            Path to project directory if found
        """
        if not self._projects_file.exists():
            return None

        try:
            with open(self._projects_file, "r") as f:
                data = json.load(f)

            for project_data in data.get("projects", []):
                path = Path(project_data.get("path", ""))
                path_id = str(path.resolve()).replace("/", "_").replace("\\", "_")
                if path_id == project_id:
                    return path
        except Exception:
            pass

        return None


# Convenience function for quick access
def get_backend_client() -> BackendClient:
    """Get a singleton BackendClient instance.

    Returns:
        BackendClient instance
    """
    if not hasattr(get_backend_client, "_instance"):
        get_backend_client._instance = BackendClient()
    return get_backend_client._instance
