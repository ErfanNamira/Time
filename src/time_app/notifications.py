"""Notification dispatch.

The :class:`Notifier` is pure logic (honors the ``show_notifications``
setting and formats messages) and delegates display to a tray provider with
a ``show_message(title, message, kind)`` method.  That keeps notification
behavior unit-testable without a GUI.
"""
from __future__ import annotations

from typing import Protocol

from .models import PowerAction, Schedule
from .utils import format_approx, format_time, format_target


class TrayMessageSink(Protocol):
    def show_message(self, title: str, message: str, kind: str = "info") -> None: ...


class Notifier:
    """Formats and routes user notifications."""

    def __init__(self, sink: TrayMessageSink | None):
        self._sink = sink
        self.enabled = True  # mirrored from Settings.show_notifications

    def attach(self, sink: TrayMessageSink) -> None:
        """Bind (or rebind) the presentation sink, e.g. once the tray exists."""
        self._sink = sink

    # -- low level -------------------------------------------------------------

    def _show(self, title: str, message: str, kind: str = "info") -> None:
        if not self.enabled or self._sink is None:
            return
        try:
            self._sink.show_message(title, message, kind)
        except Exception:  # noqa: BLE001 - notifications must never crash the app
            pass

    def info(self, title: str, message: str) -> None:
        self._show(title, message, "info")

    def warning(self, title: str, message: str) -> None:
        self._show(title, message, "warning")

    def error(self, title: str, message: str) -> None:
        self._show(title, message, "error")

    # -- domain notifications ----------------------------------------------------

    def scheduled(self, schedule: Schedule, clock_format: str = "24h") -> None:
        action = schedule.action.label
        if schedule.mode.value == "clock":
            when = format_target(schedule.execution_time, clock_format=clock_format)
            self.info(f"{action} scheduled", f"{action} scheduled for {when}.")
        else:
            if schedule.duration_seconds:
                self.info(f"{action} scheduled",
                          f"{action} scheduled in {format_approx(schedule.duration_seconds)}.")
            else:
                when = format_time(schedule.execution_time, clock_format)
                self.info(f"{action} scheduled", f"{action} scheduled at {when}.")

    def upcoming(self, schedule: Schedule, seconds_left: int) -> None:
        action = schedule.action.label
        verb = "shut down" if schedule.action is PowerAction.SHUTDOWN else "go to sleep"
        self.warning(f"{action} in {format_approx(seconds_left)}",
                     f"Your computer will {verb} in {format_approx(seconds_left)}.")

    def cancelled(self, schedule: Schedule | None = None) -> None:
        if schedule is not None:
            self.info("Schedule cancelled",
                      f"Scheduled {schedule.action.label.lower()} was cancelled.")
        else:
            self.info("Schedule cancelled", "The scheduled action was cancelled.")

    def missed(self, schedule: Schedule) -> None:
        when = format_target(schedule.execution_time)
        self.warning("Schedule missed",
                     f"The {schedule.action.label.lower()} scheduled for {when} "
                     "was missed - the computer was off or asleep at that time. "
                     "Nothing was executed.")

    def operation_failed(self, action: PowerAction, reason: str) -> None:
        self.error(f"{action.label} failed", reason)
