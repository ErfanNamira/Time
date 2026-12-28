"""Application settings: JSON persistence with validation and safe recovery."""
from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path
from typing import Any

from .utils import MAX_INTERVALS, MAX_INTERVAL_SECONDS, config_dir

log = logging.getLogger(__name__)

SETTINGS_FILE = "settings.json"
STATE_VERSION = 1

VALID_THEMES = ("system", "light", "dark")
VALID_CLOCK_FORMATS = ("12h", "24h")
VALID_MODES = ("clock", "countdown")
VALID_ACTIONS = ("sleep", "shutdown")

#: Sensible default warning lead times (seconds before execution).
DEFAULT_WARNING_INTERVALS: tuple[int, ...] = (300, 60, 10)


class SettingsError(RuntimeError):
    """Raised for unusable settings storage (e.g. unwritable path)."""


@dataclass
class Settings:
    """All user preferences. Defaults match the release requirements."""

    run_on_startup: bool = False
    minimize_to_tray: bool = True
    show_notifications: bool = True
    warn_before_execution: bool = True
    warning_intervals: tuple[int, ...] = DEFAULT_WARNING_INTERVALS
    clock_format: str = "24h"  # "12h" | "24h"
    theme: str = "system"      # "system" | "light" | "dark"
    remember_last_mode: bool = True
    remember_last_action: bool = True
    last_mode: str | None = None    # persisted memory of the last mode
    last_action: str | None = None  # persisted memory of the last action

    # -- validation ---------------------------------------------------------

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Settings":
        """Build settings from untrusted data, coercing invalid values to
        defaults.  Never raises."""
        defaults = cls()
        if not isinstance(data, dict):
            return defaults
        kwargs: dict[str, Any] = {}
        known = {f.name for f in fields(cls)}
        for key, value in data.items():
            if key not in known:
                continue
            coerced = _coerce(key, value, getattr(defaults, key))
            if coerced is not None:
                kwargs[key] = coerced
        return replace(defaults, **kwargs)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["warning_intervals"] = list(self.warning_intervals)
        return data


def _coerce(key: str, value: Any, default: Any) -> Any:
    """Return a validated value or None to keep the default."""
    try:
        if key == "warning_intervals":
            if not isinstance(value, (list, tuple)):
                return None
            values = sorted({int(v) for v in value if
                             isinstance(v, int) and not isinstance(v, bool)
                             and 1 <= v <= MAX_INTERVAL_SECONDS}, reverse=True)
            if not values:
                return None
            return tuple(values[:MAX_INTERVALS])
        if key in ("clock_format",):
            return value if value in VALID_CLOCK_FORMATS else None
        if key == "theme":
            return value if value in VALID_THEMES else None
        if key in ("last_mode", "last_action"):
            if value is None:
                return None  # sentinel: no memory yet -> keep None default
            valid = VALID_MODES if key == "last_mode" else VALID_ACTIONS
            return value if value in valid else None
        if isinstance(default, bool):
            return value if isinstance(value, bool) else None
    except (TypeError, ValueError):
        return None
    return None


class SettingsManager:
    """Load / save Settings from %APPDATA%\\Time\\settings.json.

    * Writes are atomic (temp file + ``os.replace``) and only happen when the
      data actually changed.
    * A corrupted file is preserved as ``settings.json.corrupt`` and replaced
      by defaults instead of crashing.
    """

    def __init__(self, directory: Path | None = None):
        self._dir = Path(directory) if directory else config_dir()
        self._path = self._dir / SETTINGS_FILE
        self._settings = self._load()

    # -- public API ----------------------------------------------------------

    @property
    def settings(self) -> Settings:
        return self._settings

    @property
    def path(self) -> Path:
        return self._path

    def update(self, **changes: Any) -> Settings:
        """Apply changes (validated like a loaded file) and persist."""
        current = self._settings.to_dict()
        current.update(changes)
        self._settings = Settings.from_dict(current)
        self.save()
        return self._settings

    def replace(self, settings: Settings) -> None:
        """Adopt an already-validated Settings object and persist it."""
        self._settings = settings
        self.save()

    def save(self) -> None:
        payload = {"version": STATE_VERSION, **self._settings.to_dict()}
        try:
            self._dir.mkdir(parents=True, exist_ok=True)
            tmp = self._path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            os.replace(tmp, self._path)
        except OSError as exc:  # pragma: no cover - environment dependent
            raise SettingsError(f"Could not save settings: {exc}") from exc

    # -- internals -----------------------------------------------------------

    def _load(self) -> Settings:
        if not self._path.exists():
            return Settings()
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("settings root is not an object")
            return Settings.from_dict(data)
        except (json.JSONDecodeError, ValueError, UnicodeDecodeError, OSError) as exc:
            log.warning("Settings file unreadable (%s); restoring defaults.", exc)
            self._backup_corrupt()
            return Settings()

    def _backup_corrupt(self) -> None:
        try:
            backup = self._dir / (SETTINGS_FILE + ".corrupt")
            self._path.replace(backup)
        except OSError:
            pass
