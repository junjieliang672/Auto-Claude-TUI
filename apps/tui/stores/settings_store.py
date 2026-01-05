"""
Settings Store - State management for application settings.

This module provides the SettingsStore class which manages:
- Application settings (theme, language, etc.)
- API profiles for custom endpoints
- Settings persistence
- Profile management (CRUD operations)

Equivalent to: apps/frontend/src/renderer/stores/settings-store.ts
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from textual.reactive import reactive
from textual.widget import Widget

from utils.backend import AppSettings, get_backend_client


# Type definitions matching frontend types
ColorTheme = str  # 'default' | 'dusk' | 'lime' | 'ocean' | 'retro' | 'neo' | 'forest'
ThinkingLevel = str  # 'none' | 'low' | 'medium' | 'high' | 'ultrathink'
ModelTypeShort = str  # 'haiku' | 'sonnet' | 'opus'
ConnectionErrorType = str  # 'auth' | 'network' | 'endpoint' | 'timeout' | 'not_supported' | 'unknown'


@dataclass
class ModelMapping:
    """Model mappings for API profile."""
    default: Optional[str] = None
    haiku: Optional[str] = None
    sonnet: Optional[str] = None
    opus: Optional[str] = None


@dataclass
class APIProfile:
    """
    Represents a custom API endpoint configuration.

    Users can configure custom Anthropic-compatible API endpoints with profiles.
    Each profile contains name, base URL, API key, and optional model mappings.
    """
    id: str  # UUID v4
    name: str  # User-friendly name
    base_url: str  # API endpoint URL
    api_key: str  # Full API key
    models: Optional[ModelMapping] = None
    created_at: int = 0  # Unix timestamp (ms)
    updated_at: int = 0  # Unix timestamp (ms)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        result = {
            "id": self.id,
            "name": self.name,
            "baseUrl": self.base_url,
            "apiKey": self.api_key,
            "createdAt": self.created_at,
            "updatedAt": self.updated_at,
        }
        if self.models:
            result["models"] = {
                "default": self.models.default,
                "haiku": self.models.haiku,
                "sonnet": self.models.sonnet,
                "opus": self.models.opus,
            }
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "APIProfile":
        """Create APIProfile from dictionary."""
        models = None
        if data.get("models"):
            models = ModelMapping(
                default=data["models"].get("default"),
                haiku=data["models"].get("haiku"),
                sonnet=data["models"].get("sonnet"),
                opus=data["models"].get("opus"),
            )
        return cls(
            id=data["id"],
            name=data["name"],
            base_url=data.get("baseUrl", ""),
            api_key=data.get("apiKey", ""),
            models=models,
            created_at=data.get("createdAt", 0),
            updated_at=data.get("updatedAt", 0),
        )


@dataclass
class ProfileFormData:
    """Form data type for creating/editing profiles."""
    name: str
    base_url: str
    api_key: str
    models: Optional[ModelMapping] = None


@dataclass
class TestConnectionResult:
    """Test connection result."""
    success: bool
    error_type: Optional[ConnectionErrorType] = None
    message: str = ""


@dataclass
class ModelInfo:
    """Model information from /v1/models endpoint."""
    id: str  # Model ID
    display_name: str  # Human-readable name


# Default app settings (matching frontend constants)
DEFAULT_APP_SETTINGS = AppSettings(
    theme="system",
    color_theme="default",
    default_model="opus",
    language="en",
    onboarding_completed=False,
)


class SettingsStore(Widget):
    """
    Manages application settings state - equivalent to settings-store.ts.

    This store handles:
    - Application-wide settings (theme, language, model, etc.)
    - API profiles for custom endpoints
    - Settings persistence via backend client
    - Profile CRUD operations

    Uses Textual's reactive attributes for automatic UI updates.

    Example:
        store = SettingsStore()
        store.load_settings()
        store.update_settings(theme="dark", language="fr")
        store.save_profile(ProfileFormData(name="My API", base_url="...", api_key="..."))
    """

    # Reactive attributes for settings state
    settings: AppSettings = reactive(lambda: DEFAULT_APP_SETTINGS, init=False)
    is_loading: bool = reactive(True, init=False)  # Start as true since we load settings on init
    error: Optional[str] = reactive(None, init=False)

    # API Profile state
    profiles: List[APIProfile] = reactive(list, init=False)
    active_profile_id: Optional[str] = reactive(None, init=False)
    profiles_loading: bool = reactive(False, init=False)
    profiles_error: Optional[str] = reactive(None, init=False)

    # Test connection state
    is_testing_connection: bool = reactive(False, init=False)
    test_connection_result: Optional[TestConnectionResult] = reactive(None, init=False)

    # Model discovery state
    models_loading: bool = reactive(False, init=False)
    models_error: Optional[str] = reactive(None, init=False)
    discovered_models: Dict[str, List[ModelInfo]] = reactive(dict, init=False)

    def __init__(
        self,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ) -> None:
        """Initialize the settings store.

        Args:
            name: Widget name
            id: Widget ID
            classes: CSS classes
        """
        super().__init__(name=name, id=id, classes=classes)
        # Initialize reactive values properly
        self.settings = AppSettings()
        self.profiles = []
        self.discovered_models = {}

    # ========================================
    # Core Settings Actions
    # ========================================

    def set_settings(self, settings: AppSettings) -> None:
        """Set the complete settings object.

        Args:
            settings: AppSettings instance
        """
        self.settings = settings

    def update_settings(self, **updates) -> None:
        """Update specific settings attributes.

        Args:
            **updates: Settings attributes to update
        """
        # Create a new settings object with updates
        current = self.settings
        new_settings = AppSettings(
            theme=updates.get("theme", current.theme),
            color_theme=updates.get("color_theme", current.color_theme),
            default_model=updates.get("default_model", current.default_model),
            language=updates.get("language", current.language),
            notifications=updates.get("notifications", current.notifications),
            onboarding_completed=updates.get("onboarding_completed", current.onboarding_completed),
        )
        self.settings = new_settings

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
    # Profile Actions
    # ========================================

    def set_profiles(self, profiles: List[APIProfile], active_profile_id: Optional[str] = None) -> None:
        """Set the profiles list and active profile.

        Args:
            profiles: List of APIProfile instances
            active_profile_id: ID of active profile
        """
        self.profiles = list(profiles)
        self.active_profile_id = active_profile_id

    def set_profiles_loading(self, loading: bool) -> None:
        """Set the profiles loading state.

        Args:
            loading: Whether loading is in progress
        """
        self.profiles_loading = loading

    def set_profiles_error(self, error: Optional[str]) -> None:
        """Set the profiles error message.

        Args:
            error: Error message or None to clear
        """
        self.profiles_error = error

    def add_profile(self, profile: APIProfile) -> None:
        """Add a profile to the list.

        Args:
            profile: APIProfile instance to add
        """
        self.profiles = [*self.profiles, profile]

    def update_profile(self, profile_id: str, **updates) -> None:
        """Update a profile's attributes.

        Args:
            profile_id: ID of profile to update
            **updates: Attributes to update
        """
        new_profiles = []
        for p in self.profiles:
            if p.id == profile_id:
                # Create updated profile
                new_profiles.append(APIProfile(
                    id=p.id,
                    name=updates.get("name", p.name),
                    base_url=updates.get("base_url", p.base_url),
                    api_key=updates.get("api_key", p.api_key),
                    models=updates.get("models", p.models),
                    created_at=p.created_at,
                    updated_at=updates.get("updated_at", p.updated_at),
                ))
            else:
                new_profiles.append(p)
        self.profiles = new_profiles

    def remove_profile(self, profile_id: str) -> None:
        """Remove a profile from the list.

        Args:
            profile_id: ID of profile to remove
        """
        self.profiles = [p for p in self.profiles if p.id != profile_id]

        # Clear active profile if it was removed
        if self.active_profile_id == profile_id:
            self.active_profile_id = None

    def set_active_profile_id(self, profile_id: Optional[str]) -> None:
        """Set the active profile.

        Args:
            profile_id: ID of profile to make active, or None
        """
        self.active_profile_id = profile_id

    # ========================================
    # Test Connection State
    # ========================================

    def set_testing_connection(self, testing: bool) -> None:
        """Set the testing connection state.

        Args:
            testing: Whether connection test is in progress
        """
        self.is_testing_connection = testing

    def set_test_connection_result(self, result: Optional[TestConnectionResult]) -> None:
        """Set the test connection result.

        Args:
            result: TestConnectionResult or None to clear
        """
        self.test_connection_result = result

    # ========================================
    # Model Discovery State
    # ========================================

    def set_models_loading(self, loading: bool) -> None:
        """Set the models loading state.

        Args:
            loading: Whether model discovery is in progress
        """
        self.models_loading = loading

    def set_models_error(self, error: Optional[str]) -> None:
        """Set the models error message.

        Args:
            error: Error message or None to clear
        """
        self.models_error = error

    def cache_discovered_models(self, cache_key: str, models: List[ModelInfo]) -> None:
        """Cache discovered models for a specific endpoint.

        Args:
            cache_key: Cache key (usually baseUrl::apiKey_suffix)
            models: List of ModelInfo instances
        """
        new_cache = dict(self.discovered_models)
        new_cache[cache_key] = models
        self.discovered_models = new_cache

    def get_cached_models(self, cache_key: str) -> Optional[List[ModelInfo]]:
        """Get cached models for a specific endpoint.

        Args:
            cache_key: Cache key to look up

        Returns:
            List of ModelInfo or None if not cached
        """
        return self.discovered_models.get(cache_key)

    # ========================================
    # Selectors (Computed Properties)
    # ========================================

    def get_settings(self) -> AppSettings:
        """Get the current settings object.

        Returns:
            The current AppSettings instance
        """
        return self.settings

    def get_active_profile(self) -> Optional[APIProfile]:
        """Get the currently active profile.

        Returns:
            Active APIProfile instance or None
        """
        if not self.active_profile_id:
            return None
        return next(
            (p for p in self.profiles if p.id == self.active_profile_id),
            None
        )

    def get_profile_by_id(self, profile_id: str) -> Optional[APIProfile]:
        """Get a profile by ID.

        Args:
            profile_id: Profile ID to find

        Returns:
            APIProfile instance or None
        """
        return next((p for p in self.profiles if p.id == profile_id), None)

    @property
    def theme(self) -> str:
        """Get current theme setting."""
        return self.settings.theme

    def set_theme(self, theme: str) -> bool:
        """Set the theme and persist to backend.

        This method updates the theme setting and saves it to persistent storage.
        Valid theme values are "dark", "light", or "system".

        Args:
            theme: The theme mode to set ("dark", "light", or "system")

        Returns:
            True if the theme was successfully set and persisted
        """
        valid_themes = {"dark", "light", "system"}
        if theme not in valid_themes:
            self.set_error(f"Invalid theme: {theme}. Must be one of: {valid_themes}")
            return False

        return self.persist_settings(theme=theme)

    @property
    def color_theme(self) -> str:
        """Get current color theme setting."""
        return self.settings.color_theme

    @property
    def language(self) -> str:
        """Get current language setting."""
        return self.settings.language

    @property
    def default_model(self) -> str:
        """Get current default model setting."""
        return self.settings.default_model

    @property
    def onboarding_completed(self) -> bool:
        """Check if onboarding is completed."""
        return self.settings.onboarding_completed

    # ========================================
    # Watchers (Side Effects)
    # ========================================

    def watch_settings(self, old_value: AppSettings, new_value: AppSettings) -> None:
        """React to settings changes.

        Args:
            old_value: Previous settings
            new_value: New settings
        """
        try:
            self.log.info(f"Settings updated: theme={new_value.theme}, lang={new_value.language}")
        except Exception:
            # May fail during init if no active app context
            pass

    def watch_active_profile_id(
        self, old_value: Optional[str], new_value: Optional[str]
    ) -> None:
        """React to active profile changes.

        Args:
            old_value: Previous active profile ID
            new_value: New active profile ID
        """
        try:
            self.log.info(f"Active profile changed: {old_value} -> {new_value}")
        except Exception:
            # May fail during init if no active app context
            pass

    def watch_profiles(
        self, old_value: List[APIProfile], new_value: List[APIProfile]
    ) -> None:
        """React to profiles list changes.

        Args:
            old_value: Previous profiles list
            new_value: New profiles list
        """
        try:
            self.log.info(f"Profiles updated: {len(old_value)} -> {len(new_value)}")
        except Exception:
            # May fail during init if no active app context
            pass

    # ========================================
    # Backend Integration - Settings
    # ========================================

    def load_settings(self) -> None:
        """Load settings from backend.

        This is a synchronous method that should be called from
        an async context using run_worker or similar.
        """
        self.set_loading(True)
        self.set_error(None)

        try:
            client = get_backend_client()
            settings = client.get_settings()

            # Apply migration for onboarding flag if needed
            settings = self._migrate_onboarding_completed(settings)

            self.set_settings(settings)

        except Exception as e:
            self.set_error(str(e))
        finally:
            self.set_loading(False)

    def save_settings(self) -> bool:
        """Save current settings to backend.

        Returns:
            True if successful
        """
        try:
            client = get_backend_client()
            return client.save_settings(self.settings)
        except Exception as e:
            self.set_error(str(e))
            return False

    def persist_settings(self, **updates) -> bool:
        """Update settings and persist to backend.

        Args:
            **updates: Settings attributes to update

        Returns:
            True if successful
        """
        # Update local state first
        self.update_settings(**updates)

        # Then persist
        return self.save_settings()

    def _migrate_onboarding_completed(self, settings: AppSettings) -> AppSettings:
        """Migrate onboarding completed flag for existing users.

        Existing users (with tokens or projects configured) should have
        onboarding_completed set to true to skip the onboarding wizard.

        Args:
            settings: Settings to potentially migrate

        Returns:
            Migrated settings
        """
        # Only migrate if onboarding_completed is False (default)
        # and there are signs of an existing user
        # For TUI, we'll check if settings have been customized
        if not settings.onboarding_completed:
            # Check for signs of an existing user
            has_custom_model = settings.default_model != DEFAULT_APP_SETTINGS.default_model
            has_custom_theme = settings.theme != DEFAULT_APP_SETTINGS.theme

            if has_custom_model or has_custom_theme:
                settings.onboarding_completed = True

        return settings

    # ========================================
    # Backend Integration - Profiles
    # ========================================

    def load_profiles(self) -> None:
        """Load API profiles from backend.

        This is a synchronous method that should be called from
        an async context using run_worker or similar.
        """
        self.set_profiles_loading(True)
        self.set_profiles_error(None)

        try:
            client = get_backend_client()
            # Load profiles from config file
            profiles_data = client._load_profiles_data()

            if profiles_data:
                profiles = [
                    APIProfile.from_dict(p) for p in profiles_data.get("profiles", [])
                ]
                active_id = profiles_data.get("activeProfileId")
                self.set_profiles(profiles, active_id)

        except Exception as e:
            self.set_profiles_error(str(e))
        finally:
            self.set_profiles_loading(False)

    def save_profile(self, form_data: ProfileFormData) -> bool:
        """Save a new profile.

        Args:
            form_data: Profile form data

        Returns:
            True if successful
        """
        self.set_profiles_loading(True)
        self.set_profiles_error(None)

        try:
            import time
            import uuid

            # Create new profile
            profile = APIProfile(
                id=str(uuid.uuid4()),
                name=form_data.name,
                base_url=form_data.base_url,
                api_key=form_data.api_key,
                models=form_data.models,
                created_at=int(time.time() * 1000),
                updated_at=int(time.time() * 1000),
            )

            # Add to local state
            self.add_profile(profile)

            # Auto-activate first profile
            if len(self.profiles) == 1:
                self.active_profile_id = profile.id

            # Persist to backend
            self._persist_profiles()

            return True

        except Exception as e:
            self.set_profiles_error(str(e))
            return False
        finally:
            self.set_profiles_loading(False)

    def update_profile_data(self, profile: APIProfile) -> bool:
        """Update an existing profile.

        Args:
            profile: Updated profile data

        Returns:
            True if successful
        """
        self.set_profiles_loading(True)
        self.set_profiles_error(None)

        try:
            import time

            # Update in local state
            self.update_profile(
                profile.id,
                name=profile.name,
                base_url=profile.base_url,
                api_key=profile.api_key,
                models=profile.models,
                updated_at=int(time.time() * 1000),
            )

            # Persist to backend
            self._persist_profiles()

            return True

        except Exception as e:
            self.set_profiles_error(str(e))
            return False
        finally:
            self.set_profiles_loading(False)

    def delete_profile(self, profile_id: str) -> bool:
        """Delete a profile.

        Args:
            profile_id: ID of profile to delete

        Returns:
            True if successful
        """
        self.set_profiles_loading(True)
        self.set_profiles_error(None)

        try:
            # Remove from local state
            self.remove_profile(profile_id)

            # Persist to backend
            self._persist_profiles()

            return True

        except Exception as e:
            self.set_profiles_error(str(e))
            return False
        finally:
            self.set_profiles_loading(False)

    def set_active_profile(self, profile_id: Optional[str]) -> bool:
        """Set the active profile.

        Args:
            profile_id: ID of profile to make active, or None

        Returns:
            True if successful
        """
        self.set_profiles_loading(True)
        self.set_profiles_error(None)

        try:
            # Update local state
            self.set_active_profile_id(profile_id)

            # Persist to backend
            self._persist_profiles()

            return True

        except Exception as e:
            self.set_profiles_error(str(e))
            return False
        finally:
            self.set_profiles_loading(False)

    def _persist_profiles(self) -> None:
        """Persist profiles to backend storage."""
        client = get_backend_client()
        profiles_data = {
            "profiles": [p.to_dict() for p in self.profiles],
            "activeProfileId": self.active_profile_id,
            "version": 1,
        }
        client._save_profiles_data(profiles_data)

    # ========================================
    # Connection Testing
    # ========================================

    def test_connection(self, base_url: str, api_key: str) -> TestConnectionResult:
        """Test connection to an API endpoint.

        This is a synchronous method that makes an HTTP request
        to validate the API credentials.

        Args:
            base_url: API base URL to test
            api_key: API key to test

        Returns:
            TestConnectionResult with success/failure info
        """
        self.set_testing_connection(True)
        self.set_test_connection_result(None)

        try:
            import urllib.request
            import urllib.error
            import json

            # Test the connection by making a simple API call
            url = f"{base_url.rstrip('/')}/v1/models"
            req = urllib.request.Request(
                url,
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                },
            )

            try:
                with urllib.request.urlopen(req, timeout=10) as response:
                    if response.status == 200:
                        result = TestConnectionResult(
                            success=True,
                            message="Connection successful",
                        )
                    else:
                        result = TestConnectionResult(
                            success=False,
                            error_type="endpoint",
                            message=f"Unexpected status: {response.status}",
                        )
            except urllib.error.HTTPError as e:
                if e.code == 401:
                    result = TestConnectionResult(
                        success=False,
                        error_type="auth",
                        message="Invalid API key",
                    )
                elif e.code == 404:
                    result = TestConnectionResult(
                        success=False,
                        error_type="endpoint",
                        message="API endpoint not found",
                    )
                else:
                    result = TestConnectionResult(
                        success=False,
                        error_type="endpoint",
                        message=f"HTTP error: {e.code}",
                    )
            except urllib.error.URLError as e:
                result = TestConnectionResult(
                    success=False,
                    error_type="network",
                    message=f"Network error: {e.reason}",
                )

            self.set_test_connection_result(result)
            return result

        except Exception as e:
            result = TestConnectionResult(
                success=False,
                error_type="unknown",
                message=str(e),
            )
            self.set_test_connection_result(result)
            return result
        finally:
            self.set_testing_connection(False)

    # ========================================
    # Model Discovery
    # ========================================

    def discover_models(self, base_url: str, api_key: str) -> Optional[List[ModelInfo]]:
        """Discover available models from an API endpoint.

        This is a synchronous method that makes an HTTP request
        to fetch available models.

        Args:
            base_url: API base URL
            api_key: API key

        Returns:
            List of ModelInfo or None on error
        """
        # Generate cache key
        cache_key = f"{base_url}::{api_key[-4:]}"

        # Check cache first
        cached = self.get_cached_models(cache_key)
        if cached:
            return cached

        self.set_models_loading(True)
        self.set_models_error(None)

        try:
            import urllib.request
            import urllib.error
            import json

            url = f"{base_url.rstrip('/')}/v1/models"
            req = urllib.request.Request(
                url,
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                },
            )

            with urllib.request.urlopen(req, timeout=15) as response:
                data = json.loads(response.read().decode())

                models = []
                for model_data in data.get("data", []):
                    model_id = model_data.get("id", "")
                    display_name = model_data.get("display_name", model_id)
                    models.append(ModelInfo(id=model_id, display_name=display_name))

                # Cache the results
                self.cache_discovered_models(cache_key, models)
                return models

        except Exception as e:
            self.set_models_error(str(e))
            return None
        finally:
            self.set_models_loading(False)
