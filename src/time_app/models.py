"""Core data models for Time.

Pure Python (no GUI / no Windows dependencies) so the scheduling logic can be
unit-tested on any platform.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional


class PowerAction(str, Enum):
    """Actions the scheduler can execute.

    New actions can be registered in :data:`ACTION_INFO` without touching the
    scheduling engine.
    """

    SLEEP = "sleep"
    SHUTDOWN = "shutdown"

    @property
    def label(self) -> str:
        return ACTION_INFO[self]["label"]


class ScheduleMode(str, Enum):
    """How a schedule's execution time is derived."""

    CLOCK = "clock"        # at a specific wall-clock time (24h, local)
    COUNTDOWN = "countdown"  # after a duration, tracked on the monotonic clock


#: Registry that makes the action system extensible without engine changes.
#: ``verb`` is used in notifications such as "Scheduled shutdown at 22:30".
ACTION_INFO: dict[PowerAction, dict[str, str]] = {
    PowerAction.SLEEP: {"label": "Sleep", "verb": "sleep"},
    PowerAction.SHUTDOWN: {"label": "Shutdown", "verb": "shutdown"},
}


class ScheduleError(ValueError):
    """Raised when a scheduling request is invalid."""


def _validate_duration(hours: int, minutes: int, seconds: int) -> int:
    if hours < 0 or minutes < 0 or seconds < 0:
        raise ScheduleError("Duration components cannot be negative.")
    total = hours * 3600 + minutes * 60 + seconds
    if total <= 0:
        raise ScheduleError("Duration must be greater than zero.")
    if hours > 24:
        raise ScheduleError("Hours must be 24 or fewer.")
    if minutes > 59 or seconds > 59:
        raise ScheduleError("Minutes and seconds must be between 0 and 59.")
    return total


def _validate_clock_time(hour: int, minute: int) -> None:
    if not (0 <= hour <= 23):
        raise ScheduleError("Hour must be between 0 and 23.")
    if not (0 <= minute <= 59):
        raise ScheduleError("Minute must be between 0 and 59.")


@dataclass(frozen=True)
class Schedule:
    """One active (or persisted) scheduled power action.

    All datetimes are naive *local* times (``datetime.now()`` semantics) so
    that clock-time scheduling follows the machine's wall clock, including
    timezone and DST changes, without conversion surprises.
    """

    mode: ScheduleMode
    action: PowerAction
    execution_time: datetime
    created_at: datetime
    duration_seconds: Optional[int] = None  # original countdown length
    schedule_id: str = field(default_factory=lambda: uuid.uuid4().hex)

    def remaining_seconds(self, now: datetime) -> float:
        return (self.execution_time - now).total_seconds()

    @property
    def label(self) -> str:
        return self.action.label


@dataclass(frozen=True)
class ClockRequest:
    """User request: run ``action`` at the next local HH:MM."""

    action: PowerAction
    hour: int
    minute: int


@dataclass(frozen=True)
class CountdownRequest:
    """User request: run ``action`` after hours/minutes/seconds."""

    action: PowerAction
    hours: int = 0
    minutes: int = 0
    seconds: int = 0


def next_occurrence(now: datetime, hour: int, minute: int) -> datetime:
    """Return the next local wall-clock time equal to HH:MM:00.

    If ``HH:MM`` is later today it is today; otherwise (already passed, or
    exactly now) it is tomorrow.  Examples with ``now = 2026-01-01 23:00``:

    - 07:00 -> 2026-01-02 07:00
    - 23:30 -> 2026-01-01 23:30
    - 23:00 -> 2026-01-02 23:00   (exact match counts as "passed")

    DST transitions are handled naturally because we operate on local wall
    time; a target inside a skipped hour fires as soon as the wall clock
    passes it, a target inside a repeated hour fires on its first pass.
    """
    _validate_clock_time(hour, minute)
    candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if candidate <= now:
        candidate += timedelta(days=1)
    return candidate


def build_clock_schedule(request: ClockRequest, now: datetime | None = None) -> Schedule:
    """Create a schedule for a specific 24h clock time."""
    now = now or datetime.now()
    execution = next_occurrence(now, request.hour, request.minute)
    return Schedule(
        mode=ScheduleMode.CLOCK,
        action=request.action,
        execution_time=execution,
        created_at=now,
    )


def build_countdown_schedule(request: CountdownRequest, now: datetime | None = None) -> Schedule:
    """Create a schedule that fires after a duration."""
    now = now or datetime.now()
    total = _validate_duration(request.hours, request.minutes, request.seconds)
    return Schedule(
        mode=ScheduleMode.COUNTDOWN,
        action=request.action,
        execution_time=now + timedelta(seconds=total),
        created_at=now,
        duration_seconds=total,
    )


def build_schedule(request: ClockRequest | CountdownRequest, now: datetime | None = None) -> Schedule:
    if isinstance(request, ClockRequest):
        return build_clock_schedule(request, now)
    return build_countdown_schedule(request, now)
