"""Shared helpers: paths, formatting, and Windows startup integration."""
from __future__ import annotations

import os
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

APP_NAME = "Time"
APP_DIR_NAME = "Time"  # %APPDATA%\\Time\\ per project requirements
TAGLINE = "Schedule your power. Reclaim your time."

# Allow tests and portable setups to relocate the config directory.
_CONFIG_DIR_ENV = "TIME_CONFIG_DIR"


def config_dir() -> Path:
    """Return the per-user configuration directory (%APPDATA%\\Time)."""
    override = os.environ.get(_CONFIG_DIR_ENV)
    if override:
        path = Path(override)
    elif sys.platform == "win32":
        base = os.environ.get("APPDATA")
        if not base:  # practically unreachable on Windows; keep a safe fallback
            base = str(Path.home() / "AppData" / "Roaming")
        path = Path(base) / APP_DIR_NAME
    else:
        # Development / test machines that are not Windows.
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
        path = Path(base) / "time"
    path.mkdir(parents=True, exist_ok=True)
    return path


def resource_path(relative: str) -> Path:
    """Resolve a bundled resource (works frozen and from source)."""
    if getattr(sys, "frozen", False):  # PyInstaller onefile
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        return base / relative
    # src/time_app/utils.py -> repo root
    return Path(__file__).resolve().parents[2] / relative


# ---------------------------------------------------------------------------
# Time / duration formatting
# ---------------------------------------------------------------------------

def format_duration(seconds: float) -> str:
    """Compact human duration: '1h 05m 10s', '5m', '1m 05s', '45s'."""
    seconds = max(0, int(round(seconds)))
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}h {minutes:02d}m {secs:02d}s"
    if minutes:
        return f"{minutes}m {secs:02d}s" if secs else f"{minutes}m"
    return f"{secs}s"


def format_approx(seconds: float) -> str:
    """Approximate spoken duration for notifications: 'about 5 minutes'."""
    seconds = max(0, int(round(seconds)))
    if seconds < 60:
        return f"{seconds} seconds"
    minutes = round(seconds / 60)
    if minutes == 1:
        return "1 minute"
    if minutes < 60:
        return f"{minutes} minutes"
    hours = round(minutes / 60)
    return "1 hour" if hours == 1 else f"{hours} hours"


def format_time(dt: datetime, clock_format: str = "24h") -> str:
    """Format a time of day honoring the 12h/24h preference."""
    if clock_format == "12h":
        return dt.strftime("%I:%M %p").lstrip("0")
    return dt.strftime("%H:%M")


def format_date(dt: datetime) -> str:
    return dt.strftime("%a, %d %b %Y")


def format_target(execution_time: datetime, now: datetime | None = None,
                  clock_format: str = "24h") -> str:
    """'Today at 22:30' / 'Tomorrow at 07:00' / 'Mon, 04 Jan 2027 at 06:15'."""
    now = now or datetime.now()
    day = execution_time.date()
    if day == now.date():
        prefix = "Today"
    elif day == (now + timedelta(days=1)).date():
        prefix = "Tomorrow"
    else:
        prefix = execution_time.strftime("%a, %d %b %Y")
    return f"{prefix} at {format_time(execution_time, clock_format)}"


# ---------------------------------------------------------------------------
# Warning interval parsing ("5m, 1m, 10s")
# ---------------------------------------------------------------------------

_INTERVAL_TOKEN = re.compile(r"^(\d+)\s*(h|m|s)?$", re.IGNORECASE)
_UNIT_SECONDS = {"": 1, "s": 1, "m": 60, "h": 3600}
MAX_INTERVALS = 5
MAX_INTERVAL_SECONDS = 24 * 3600


def parse_intervals(text: str) -> tuple[int, ...]:
    """Parse a user-supplied interval list like ``"5m, 1m, 10s"``.

    Accepts plain seconds (``"300"``) or unit suffixes (h/m/s).  Returns
    normalized intervals (deduplicated, largest first).  Raises
    ``ValueError`` on any invalid token.
    """
    tokens = [t for t in re.split(r"[,;\s]+", text.strip()) if t]
    if not tokens:
        raise ValueError("Enter at least one interval.")
    if len(tokens) > MAX_INTERVALS:
        raise ValueError(f"At most {MAX_INTERVALS} intervals are allowed.")
    values = []
    for token in tokens:
        match = _INTERVAL_TOKEN.match(token)
        if not match:
            raise ValueError(f"'{token}' is not a valid interval (use e.g. 5m, 1m, 10s).")
        value = int(match.group(1)) * _UNIT_SECONDS[match.group(2) or ""]
        if value < 1 or value > MAX_INTERVAL_SECONDS:
            raise ValueError(f"'{token}' is out of range (1s to 24h).")
        values.append(value)
    return tuple(sorted(set(values), reverse=True))


def format_intervals(intervals) -> str:
    """Inverse of :func:`parse_intervals`: (300, 60, 10) -> '5m, 1m, 10s'."""
    parts = []
    for value in sorted(intervals, reverse=True):
        if value % 3600 == 0:
            parts.append(f"{value // 3600}h")
        elif value % 60 == 0:
            parts.append(f"{value // 60}m")
        else:
            parts.append(f"{value}s")
    return ", ".join(parts)


# ---------------------------------------------------------------------------
# Windows "start with Windows" (current-user Run key; never needs admin rights)
# ---------------------------------------------------------------------------

_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_VALUE_NAME = APP_NAME


def _startup_command() -> str | None:
    """Command line registered for startup, or None if not applicable."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    # Development: launch via the source entry point.
    main = Path(__file__).resolve().parents[1] / "main.py"
    if not main.exists():
        return None
    return f'"{sys.executable}" "{main}" --hidden'


def set_run_on_startup(enabled: bool) -> bool:
    """Add or remove the current-user startup entry. Returns success."""
    if sys.platform != "win32":
        return False
    try:
        import winreg  # noqa: PLC0415 (Windows only import)
    except ImportError:
        return False
    command = _startup_command()
    if enabled and command is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0,
                           winreg.KEY_SET_VALUE) as key:
            if enabled:
                winreg.SetValueEx(key, _RUN_VALUE_NAME, 0, winreg.REG_SZ, command)
            else:
                try:
                    winreg.DeleteValue(key, _RUN_VALUE_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


def is_run_on_startup_set() -> bool:
    """Return True if a startup entry for Time exists (best-effort)."""
    if sys.platform != "win32":
        return False
    try:
        import winreg  # noqa: PLC0415
    except ImportError:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0,
                           winreg.KEY_QUERY_VALUE) as key:
            winreg.QueryValueEx(key, _RUN_VALUE_NAME, 0, None)
            return True
    except OSError:
        return False
