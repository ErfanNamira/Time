"""Event-driven scheduling engine and schedule persistence.

Design notes
------------
* Pure Python (no Qt): the GUI layer drives :meth:`ScheduleEngine.tick` from a
  QTimer that is re-armed with the *exact* delay needed for the next
  interesting moment (execution, or the next warning).  Idle cost is zero; an
  active schedule wakes the process at most once per minute.
* Countdown schedules are anchored to the monotonic clock so system clock
  changes never drift them.
* Clock schedules are evaluated against the local wall clock on every tick,
  so user clock/timezone changes and DST transitions are followed naturally.
* If the machine is asleep (or the app is not running) when the deadline
  passes, the schedule is reported *missed* instead of silently executing
  after the fact (unless it is within a short grace window, e.g. waking from
  sleep a few seconds late).
"""
from __future__ import annotations

import json
import logging
import os
import time as _time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable, Optional

from .models import PowerAction, Schedule, ScheduleMode

log = logging.getLogger(__name__)

#: How late (seconds) a schedule may fire after a sleep/wake gap.
MISSED_GRACE_SECONDS = 60.0
#: Upper bound for a single wait; keeps clock-mode schedules correct across
#: clock changes and bounds wake-from-sleep lateness.
MAX_TICK_SECONDS = 60.0
MIN_TICK_SECONDS = 0.05

STATE_FILE = "schedule.json"
STATE_VERSION = 1


@dataclass(frozen=True)
class EngineEvent:
    """Something the engine wants the application to react to."""

    kind: str  # "warning" | "execute" | "missed"
    schedule: Schedule
    interval: Optional[int] = None  # seconds-before-execution for warnings

    @property
    def is_execute(self) -> bool:
        return self.kind == "execute"

    @property
    def is_warning(self) -> bool:
        return self.kind == "warning"

    @property
    def is_missed(self) -> bool:
        return self.kind == "missed"


class ScheduleEngine:
    """Holds at most one active schedule and computes due events.

    All "now"/"mono" parameters are injectable so tests can simulate time.
    The engine is deliberately callback-based rather than thread-based: no
    background threads, no busy loops, fully deterministic behavior inside
    a single-threaded GUI event loop (which also removes cancel/execute race
    conditions).
    """

    def __init__(self, on_event: Callable[[EngineEvent], None]):
        self._on_event = on_event
        self._schedule: Schedule | None = None
        self._mono_deadline: float | None = None
        self._warned: frozenset[int] = frozenset()

    # -- state ----------------------------------------------------------------

    @property
    def schedule(self) -> Schedule | None:
        return self._schedule

    @property
    def active(self) -> bool:
        return self._schedule is not None

    def warned_intervals(self) -> frozenset[int]:
        return self._warned

    def arm(self, schedule: Schedule, now: datetime | None = None,
            mono: float | None = None) -> None:
        """Activate ``schedule`` (replacing any previous one)."""
        now = now or datetime.now()
        mono = _time.monotonic() if mono is None else mono
        if schedule.execution_time <= now:
            raise ValueError("Schedule execution time is not in the future.")
        self._schedule = schedule
        self._warned = frozenset()
        if schedule.mode is ScheduleMode.COUNTDOWN:
            # Anchor to the monotonic clock: wall-clock changes must not
            # drift a duration-based schedule.
            self._mono_deadline = mono + schedule.remaining_seconds(now)
        else:
            self._mono_deadline = None

    def cancel(self) -> bool:
        """Deactivate the active schedule.  True if there was one."""
        if self._schedule is None:
            return False
        self._clear()
        return True

    def _clear(self) -> None:
        self._schedule = None
        self._mono_deadline = None
        self._warned = frozenset()

    # -- time computation -------------------------------------------------------

    def remaining_seconds(self, now: datetime | None = None,
                           mono: float | None = None) -> float | None:
        """Seconds until execution (countdown: monotonic; clock: wall time)."""
        if self._schedule is None:
            return None
        if self._mono_deadline is not None:
            mono = _time.monotonic() if mono is None else mono
            return self._mono_deadline - mono
        now = datetime.now() if now is None else now
        return self._schedule.remaining_seconds(now)

    # -- engine ticks ------------------------------------------------------------

    def tick(self, now: datetime | None = None, mono: float | None = None,
             warning_intervals: Iterable[int] = (300, 60, 10),
             warnings_enabled: bool = True) -> None:
        """Evaluate the active schedule and emit due events (once each)."""
        schedule = self._schedule
        if schedule is None:
            return
        remaining = self.remaining_seconds(now, mono)
        if remaining is None:  # pragma: no cover - defensive
            return
        if remaining <= 0:
            self._clear()
            if remaining >= -MISSED_GRACE_SECONDS:
                self._on_event(EngineEvent("execute", schedule))
            else:
                log.info("Schedule %s missed (deadline passed by %.0fs).",
                         schedule.schedule_id, -remaining)
                self._on_event(EngineEvent("missed", schedule))
            return
        if not warnings_enabled:
            return
        for interval in sorted(set(warning_intervals), reverse=True):
            if interval <= 0 or interval in self._warned:
                continue
            if remaining <= interval:
                self._warned = self._warned | {interval}
                self._on_event(EngineEvent("warning", schedule, interval))

    def next_delay(self, now: datetime | None = None, mono: float | None = None,
                   warning_intervals: Iterable[int] = (300, 60, 10),
                   warnings_enabled: bool = True) -> float | None:
        """Seconds until the engine must be ticked again (None when idle)."""
        if self._schedule is None:
            return None
        remaining = self.remaining_seconds(now, mono)
        if remaining is None:  # pragma: no cover - defensive
            return None
        if remaining <= 0:
            return 0.0
        delay = min(remaining, MAX_TICK_SECONDS)
        if warnings_enabled:
            for interval in warning_intervals:
                if interval <= 0 or interval in self._warned:
                    continue
                delay = min(delay, max(remaining - interval, 0.0))
        return max(delay, MIN_TICK_SECONDS)


# ---------------------------------------------------------------------------
# Persistence: enough state to offer "restore" after a restart and to detect
# interrupted schedules.  Expired schedules are NEVER auto-executed on load.
# ---------------------------------------------------------------------------

def schedule_to_state(schedule: Schedule) -> dict:
    return {
        "version": STATE_VERSION,
        "id": schedule.schedule_id,
        "mode": schedule.mode.value,
        "action": schedule.action.value,
        "execution_time": schedule.execution_time.isoformat(),
        "created_at": schedule.created_at.isoformat(),
        "duration_seconds": schedule.duration_seconds,
    }


def schedule_from_state(data: dict) -> Schedule | None:
    """Validate persisted state; return None for anything unusable."""
    if not isinstance(data, dict) or data.get("version") != STATE_VERSION:
        return None
    try:
        mode = ScheduleMode(data["mode"])
        action = PowerAction(data["action"])
        execution = datetime.fromisoformat(data["execution_time"])
        created = datetime.fromisoformat(data["created_at"])
        duration = data.get("duration_seconds")
        if duration is not None:
            duration = int(duration)
        if execution <= created:
            return None
        return Schedule(mode=mode, action=action, execution_time=execution,
                        created_at=created, duration_seconds=duration,
                        schedule_id=str(data.get("id") or ""))
    except (KeyError, TypeError, ValueError):
        return None


def state_path(directory: Path) -> Path:
    return Path(directory) / STATE_FILE


def write_state(directory: Path, schedule: Schedule) -> None:
    """Atomically persist the active schedule (or clear it if None)."""
    path = state_path(directory)
    if schedule is None:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        except OSError:  # pragma: no cover - environment dependent
            log.warning("Could not remove schedule state file: %s", path)
        return
    try:
        directory.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(schedule_to_state(schedule)), encoding="utf-8")
        os.replace(tmp, path)
    except OSError as exc:  # pragma: no cover - environment dependent
        log.warning("Could not persist schedule state: %s", exc)


def read_state(directory: Path) -> Schedule | None:
    """Load a persisted schedule.  Missing or corrupt state yields None.

    A corrupt file is preserved as ``schedule.json.corrupt``.
    """
    path = state_path(directory)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        schedule = schedule_from_state(data)
        if schedule is None:
            raise ValueError("invalid schedule state")
        return schedule
    except (json.JSONDecodeError, ValueError, TypeError, OSError) as exc:
        log.warning("Discarding unreadable schedule state (%s).", exc)
        try:
            path.replace(path.with_suffix(".json.corrupt"))
        except OSError:  # pragma: no cover - environment dependent
            pass
        return None
