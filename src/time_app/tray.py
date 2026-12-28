"""System tray integration: icon states, context menu, notifications."""
from __future__ import annotations

from datetime import datetime
from typing import Callable

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from .icons import tray_icon
from .models import PowerAction, Schedule
from .utils import format_duration, format_target

#: Quick-pick countdown entries offered from the tray menu.
QUICK_PRESETS: tuple[tuple[str, int], ...] = (
    ("15 minutes", 15),
    ("30 minutes", 30),
    ("1 hour", 60),
    ("2 hours", 120),
)


class TrayController(QObject):
    """Owns the QSystemTrayIcon and its context menu.

    All behavior is delegated to callables so the controller (the
    application object) decides what to do; this class is pure presentation.
    """

    def __init__(self, *,
                 on_open: Callable[[], None],
                 on_quick_schedule: Callable[[PowerAction, int], None],
                 on_quick_custom: Callable[[PowerAction], None],
                 on_cancel: Callable[[], None],
                 on_show_remaining: Callable[[], None],
                 on_settings: Callable[[], None],
                 on_exit: Callable[[], None],
                 parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._on_open = on_open
        self._on_quick_schedule = on_quick_schedule
        self._on_quick_custom = on_quick_custom

        self._schedule: Schedule | None = None
        self._state = "idle"

        self.icon = QSystemTrayIcon(self)
        self.icon.setIcon(tray_icon("idle"))
        self.icon.setToolTip("Time")
        self.icon.activated.connect(self._on_activated)

        menu = QMenu()
        open_action = menu.addAction("Open Time")
        open_action.triggered.connect(on_open)
        menu.addSeparator()

        for action in PowerAction:
            submenu = menu.addMenu(f"Schedule {action.label}")
            for label, minutes in QUICK_PRESETS:
                item = submenu.addAction(label)
                item.triggered.connect(
                    lambda _=False, a=action, m=minutes: self._on_quick_schedule(a, m))
            custom = submenu.addAction("Custom…")
            custom.triggered.connect(lambda _=False, a=action: self._on_quick_custom(a))

        self._cancel_action = menu.addAction("Cancel Scheduled Action")
        self._cancel_action.setEnabled(False)
        self._cancel_action.triggered.connect(on_cancel)

        self._remaining_action = menu.addAction("Show Remaining Time")
        self._remaining_action.setEnabled(False)
        self._remaining_action.triggered.connect(on_show_remaining)

        menu.addSeparator()
        settings_action = menu.addAction("Settings")
        settings_action.triggered.connect(on_settings)
        exit_action = menu.addAction("Exit")
        exit_action.triggered.connect(on_exit)

        self.icon.setContextMenu(menu)
        self.icon.show()

    # -- activation ------------------------------------------------------------

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger,
                      QSystemTrayIcon.ActivationReason.DoubleClick,
                      QSystemTrayIcon.ActivationReason.MiddleClick):
            self._on_open()

    # -- notifications (sink interface used by Notifier) --------------------------

    def show_message(self, title: str, message: str, kind: str = "info") -> None:
        icon = {
            "warning": QSystemTrayIcon.MessageIcon.Warning,
            "error": QSystemTrayIcon.MessageIcon.Critical,
        }.get(kind, QSystemTrayIcon.MessageIcon.Information)
        self.icon.showMessage(title, message, icon, 5000)

    # -- state ----------------------------------------------------------------

    def set_schedule(self, schedule: Schedule | None,
                     clock_format: str = "24h") -> None:
        """Reflect the (possibly absent) active schedule in menu and tooltip."""
        self._schedule = schedule
        active = schedule is not None
        self._cancel_action.setEnabled(active)
        self._remaining_action.setEnabled(active)
        if active:
            assert schedule is not None
            self._state = "scheduled"
            self.icon.setToolTip(
                f"Time — {schedule.action.label} at "
                f"{format_target(schedule.execution_time, clock_format=clock_format)}")
        else:
            self._state = "idle"
            self.icon.setToolTip("Time")
        self._apply_icon()

    def set_warning(self, active: bool) -> None:
        if active and self._schedule is not None:
            self._state = "warning"
        elif self._schedule is not None:
            self._state = "scheduled"
        else:
            self._state = "idle"
        self._apply_icon()

    def set_error(self) -> None:
        self._state = "error"
        self._apply_icon()

    def set_shutdown_pending(self, schedule: Schedule) -> None:
        """Visual state while the native shutdown countdown is running."""
        self._schedule = schedule
        self._state = "warning"
        self._cancel_action.setEnabled(True)
        self._remaining_action.setEnabled(True)
        self.icon.setToolTip(
            "Time — shutdown in progress (cancel from this menu)")
        self._apply_icon()

    def update_remaining(self, remaining_seconds: float) -> None:
        """Refresh the tooltip countdown (cheap: string only, no icon work)."""
        if self._schedule is None:
            return
        action = self._schedule.action.label
        self.icon.setToolTip(f"Time — {action} in {format_duration(remaining_seconds)}")

    def remaining_summary(self) -> str:
        if self._schedule is None:
            return "No schedule is active."
        remaining = self._schedule.remaining_seconds(datetime.now())
        return (f"{self._schedule.action.label} in "
                f"{format_duration(max(0.0, remaining))}.")

    def _apply_icon(self) -> None:
        self.icon.setIcon(tray_icon(self._state))
