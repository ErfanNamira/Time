"""Confirmation and information dialogs.

Kept as small helpers so the flow stays identical whether a schedule is
started from the main window or from a tray quick action.
"""
from __future__ import annotations

from PySide6.QtWidgets import QMessageBox, QWidget

from ..models import PowerAction, Schedule
from ..utils import format_approx, format_duration, format_target

_YES = QMessageBox.StandardButton.Yes
_NO = QMessageBox.StandardButton.No
_OK = QMessageBox.StandardButton.Ok


def _action_notes(schedule: Schedule) -> str:
    if schedule.action is PowerAction.SHUTDOWN:
        return (
            "Windows will show a short shutdown screen and close your "
            "applications normally. You can cancel from Time until the very "
            "end of that countdown."
        )
    return (
        "The computer will enter Windows sleep mode. Once it is asleep, "
        "Time cannot run - cancel before the scheduled moment if you change "
        "your mind."
    )


def confirm_schedule(parent: QWidget | None, schedule: Schedule,
                      clock_format: str = "24h") -> bool:
    """Final confirmation before a schedule is armed."""
    remaining = max(0.0, schedule.remaining_seconds(schedule.created_at))
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle(f"Scheduled {schedule.action.label.lower()}")
    box.setText(f"Schedule {schedule.action.label.lower()} "
                f"{format_target(schedule.execution_time, clock_format=clock_format)}?")
    box.setInformativeText(
        f"Time remaining: {format_duration(remaining)} "
        f"(about {format_approx(remaining)}).\n\n{_action_notes(schedule)}")
    box.setStandardButtons(_YES | _NO)
    box.setDefaultButton(_YES)
    return box.exec() == _YES


def confirm_replace(parent: QWidget | None, existing: Schedule,
                    clock_format: str = "24h") -> bool:
    """Ask whether an active schedule should be replaced."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle("Replace schedule?")
    box.setText("A schedule is already active.")
    box.setInformativeText(
        f"Active: {existing.action.label} "
        f"{format_target(existing.execution_time, clock_format=clock_format)}. "
        "Start a new one and cancel the existing schedule?")
    box.setStandardButtons(_YES | _NO)
    box.setDefaultButton(_NO)
    return box.exec() == _YES


def confirm_exit(parent: QWidget | None, existing: Schedule,
                  clock_format: str = "24h") -> bool:
    """Ask before exiting while a schedule is active."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle("Schedule still active")
    box.setText("Exit Time anyway?")
    box.setInformativeText(
        f"{existing.action.label} is scheduled "
        f"{format_target(existing.execution_time, clock_format=clock_format)}. "
        "If you exit, it will not run (you can restore it the next time you "
        "start Time).")
    box.setStandardButtons(_YES | _NO)
    box.setDefaultButton(_NO)
    return box.exec() == _YES


def confirm_restore(parent: QWidget | None, schedule: Schedule,
                     clock_format: str = "24h") -> bool:
    """Offer to restore a schedule found on disk at startup."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle("Restore schedule?")
    box.setText(f"Restore the pending {schedule.action.label.lower()} schedule?")
    box.setInformativeText(
        "Time was closed while this schedule was active:\n\n"
        f"Action: {schedule.action.label}\n"
        f"Time: {format_target(schedule.execution_time, clock_format=clock_format)}\n\n"
        "Restore it, or discard it?")
    restore = box.addButton("Restore", QMessageBox.ButtonRole.AcceptRole)
    box.addButton("Discard", QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(restore)
    box.exec()
    return box.clickedButton() is restore


def confirm_shutdown_pending(parent: QWidget | None) -> bool:
    """Confirm aborting the running shutdown countdown when the app exits."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle("Shutdown in progress")
    box.setText("Time initiated a shutdown that is still counting down.")
    box.setInformativeText(
        "If you exit Time now, the countdown will be cancelled so your "
        "work is not interrupted. Exit anyway?")
    box.setStandardButtons(_YES | _NO)
    box.setDefaultButton(_YES)
    return box.exec() == _YES
