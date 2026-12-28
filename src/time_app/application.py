"""Application controller wiring everything together.

TimeApp owns the scheduler engine (pure logic), the tray presentation, the
main/settings windows, notifications, persistence and native power actions.
The engine is driven by a single QTimer that is re-armed with exactly the
delay to the next interesting moment, so an active schedule wakes the
process at most once a minute and an idle schedule never does.
"""
from __future__ import annotations

import logging
from datetime import datetime

from PySide6.QtCore import QCoreApplication, QTimer
from PySide6.QtNetwork import QLocalServer
from PySide6.QtWidgets import QApplication

from . import __version__
from .icons import app_icon
from .models import (ClockRequest, CountdownRequest, PowerAction, Schedule,
                     ScheduleError, build_schedule)
from .notifications import Notifier
from .power_manager import PowerManager, PowerError, SHUTDOWN_DIALOG_TIMEOUT
from .scheduler import (EngineEvent, ScheduleEngine, read_state, write_state)
from .settings import Settings, SettingsManager
from .tray import TrayController
from .ui import dialogs
from .ui.main_window import MainWindow
from .ui.settings_window import SettingsWindow
from .ui.styles import apply_theme, connect_theme_changes
from .utils import config_dir, format_duration, set_run_on_startup

log = logging.getLogger(__name__)

_LOCAL_SERVER_NAME = "TimeTray.SingleInstance"


class TimeApp(QApplication):
    """The whole application; also acts as the controller for all UI."""

    def __init__(self, argv=None):
        super().__init__(argv if argv is not None else [])
        QCoreApplication.setApplicationName("Time")
        QCoreApplication.setApplicationVersion(__version__)
        QCoreApplication.setOrganizationName("Time")
        self.setWindowIcon(app_icon())
        self.setQuitOnLastWindowClosed(False)  # tray keeps the app alive

        # -- core services -----------------------------------------------------
        self.settings_manager = SettingsManager()
        self.settings = self.settings_manager.settings
        self.power = PowerManager()
        self.notifier = Notifier(None)
        self.engine = ScheduleEngine(self._on_engine_event)

        self._driver = QTimer(self)
        self._driver.setSingleShot(True)
        self._driver.timeout.connect(self._engine_tick)

        # -- tray + windows -------------------------------------------------------
        self.tray = TrayController(
            on_open=self.show_main_window,
            on_quick_schedule=self._quick_schedule,
            on_quick_custom=self._quick_custom,
            on_cancel=self.user_cancel,
            on_show_remaining=self._show_remaining,
            on_settings=self.open_settings,
            on_exit=self.exit_app,
            parent=self,
        )
        self.notifier.attach(self.tray)

        self._main_window: MainWindow | None = None
        self._settings_window: SettingsWindow | None = None
        self._pending_pref_write = QTimer(self)
        self._pending_pref_write.setSingleShot(True)
        self._pending_pref_write.setInterval(800)  # debounce pref writes
        self._pending_prefs: dict = {}
        self._pending_pref_write.timeout.connect(self._flush_prefs)

        apply_theme(self, self.settings.theme)
        if self.settings.theme == "system":
            connect_theme_changes(self, lambda: apply_theme(self, "system"))

        self._startup_sync()
        self._setup_local_server()
        self._restore_pending_schedule()
        self._schedule_next_tick()
        self.aboutToQuit.connect(self._on_about_to_quit)

    # ------------------------------------------------------------ schedule API

    def active_schedule(self) -> Schedule | None:
        return self.engine.schedule

    def remaining_seconds(self) -> float | None:
        return self.engine.remaining_seconds()

    def warning_threshold(self) -> float:
        """Largest configured warning lead time (0 when warnings are off)."""
        if not self.settings.warn_before_execution:
            return 0.0
        return max(self.settings.warning_intervals, default=0)

    def start_schedule(self, request: ClockRequest | CountdownRequest) -> None:
        """Validate + confirm + arm a schedule (replacing any active one)."""
        try:
            schedule = build_schedule(request)
        except ScheduleError as exc:
            self.notifier.error("Invalid schedule", str(exc))
            return
        clock_format = self.settings.clock_format
        if self.engine.active:
            existing = self.engine.schedule
            if not dialogs.confirm_replace(self._main_window, existing, clock_format):
                return
        if not dialogs.confirm_schedule(self._main_window, schedule, clock_format):
            return
        self._arm(schedule)

    def user_cancel(self) -> None:
        """User-initiated cancellation (window, tray menu, warnings)."""
        schedule = self.engine.schedule
        if schedule is None and not self.power.shutdown_initiated:
            return
        if self.power.shutdown_initiated:
            try:
                self.power.cancel_system_shutdown()
                self.notifier.info("Shutdown cancelled",
                                   "The shutdown countdown was cancelled.")
            except PowerError as exc:
                self.notifier.error("Could not cancel shutdown", str(exc))
        self.engine.cancel()
        write_state(config_dir(), None)
        self._after_schedule_change()
        if schedule is not None:
            self.notifier.cancelled(schedule)

    # -- internal scheduling ----------------------------------------------------

    def _quick_schedule(self, action: PowerAction, minutes: int) -> None:
        self.start_schedule(CountdownRequest(action=action, minutes=minutes))

    def _quick_custom(self, action: PowerAction) -> None:
        self.show_main_window()
        if self._main_window is not None:
            self._main_window.set_action(action)

    def _arm(self, schedule: Schedule) -> None:
        self.engine.arm(schedule)
        write_state(config_dir(), schedule)
        self.notifier.scheduled(schedule, self.settings.clock_format)
        self._after_schedule_change()
        self._schedule_next_tick()

    def _after_schedule_change(self) -> None:
        schedule = self.engine.schedule
        self.tray.set_schedule(schedule, self.settings.clock_format)
        if self._main_window is not None:
            self._main_window.update_state(schedule)

    def _engine_tick(self) -> None:
        try:
            self.engine.tick(
                warning_intervals=self.settings.warning_intervals,
                warnings_enabled=self.settings.warn_before_execution)
        except Exception:  # noqa: BLE001 - never lose the driver chain
            log.exception("Engine tick failed")
        remaining = self.engine.remaining_seconds()
        if remaining is not None:
            self.tray.update_remaining(remaining)
        self._schedule_next_tick()

    def _schedule_next_tick(self) -> None:
        delay = self.engine.next_delay(
            warning_intervals=self.settings.warning_intervals,
            warnings_enabled=self.settings.warn_before_execution)
        if delay is None:
            self._driver.stop()
            return
        self._driver.start(max(50, int(delay * 1000)))

    def _on_engine_event(self, event: EngineEvent) -> None:
        if event.is_warning:
            self.notifier.upcoming(event.schedule, event.interval)
            self.tray.set_warning(True)
            if self._main_window is not None:
                self._main_window.set_warning(True)
        elif event.is_execute:
            self._execute(event.schedule)
        elif event.is_missed:
            # Defensive: the engine clears itself, but a missed schedule
            # must never stay armed in any code path.
            self.engine.cancel()
            write_state(config_dir(), None)
            self.notifier.missed(event.schedule)
            self.tray.set_schedule(None)
            if self._main_window is not None:
                self._main_window.update_state(None)

    def _execute(self, schedule: Schedule) -> None:
        # The pending state must never resurrect after a reboot.
        write_state(config_dir(), None)
        try:
            if schedule.action is PowerAction.SLEEP:
                # Cancellation is only possible before this point; once the
                # machine is asleep the app cannot run. Documented in the UI.
                self.power.suspend()
                self._after_schedule_change()
            else:
                self.power.initiate_shutdown(
                    message="Time is shutting down the computer. "
                            "Open Time in the tray to cancel.",
                    timeout=SHUTDOWN_DIALOG_TIMEOUT)
                self.tray.set_shutdown_pending(schedule)
                self.notifier.warning(
                    "Shutting down",
                    f"Windows will power off in {SHUTDOWN_DIALOG_TIMEOUT} "
                    "seconds. Cancel from Time's tray menu to abort.")
        except PowerError as exc:
            self.notifier.operation_failed(schedule.action, str(exc))
            self.tray.set_error()
            if self._main_window is not None:
                self._main_window.update_state(None)

    # -- restart recovery ---------------------------------------------------------

    def _restore_pending_schedule(self) -> None:
        schedule = read_state(config_dir())
        if schedule is None:
            return
        remaining = (schedule.execution_time - datetime.now()).total_seconds()
        if remaining <= 0:
            # Missed while the app/computer was off: report, never execute.
            write_state(config_dir(), None)
            self.notifier.missed(schedule)
            return
        if dialogs.confirm_restore(None, schedule, self.settings.clock_format):
            self.engine.arm(schedule)
            self.notifier.info(
                "Schedule restored",
                f"{schedule.action.label} restored — "
                f"{format_duration(remaining)} remaining.")
            self._after_schedule_change()
            self._schedule_next_tick()
        else:
            write_state(config_dir(), None)

    # -- settings ------------------------------------------------------------------

    def update_settings(self, **changes) -> None:
        """Debounced preference memory (avoids disk writes per spinbox step)."""
        self._pending_prefs.update(changes)
        self._pending_pref_write.start()

    def _flush_prefs(self) -> None:
        if not self._pending_prefs:
            return
        changes, self._pending_prefs = self._pending_prefs, {}
        self.settings = self.settings_manager.update(**changes)

    def apply_settings(self, new_settings: Settings) -> None:
        old = self.settings
        self.settings = new_settings
        self.settings_manager.replace(new_settings)
        self.notifier.enabled = new_settings.show_notifications
        apply_theme(self, new_settings.theme)
        if new_settings.run_on_startup != old.run_on_startup:
            self._startup_sync()
        self._after_schedule_change()

    def _startup_sync(self) -> None:
        if set_run_on_startup(self.settings.run_on_startup) is False:
            if self.settings.run_on_startup:
                log.warning("Could not update the Windows startup entry.")

    # -- windows --------------------------------------------------------------------

    def show_main_window(self) -> None:
        if self._main_window is None:
            self._main_window = MainWindow(self)
        self._main_window.show()
        self._main_window.raise_()
        self._main_window.activateWindow()

    def open_settings(self) -> None:
        self._settings_window = SettingsWindow(self, self._main_window)
        if self._settings_window.exec() and self._settings_window.result_settings:
            self.apply_settings(self._settings_window.result_settings)

    def _show_remaining(self) -> None:
        remaining = self.engine.remaining_seconds()
        if remaining is None:
            self.notifier.info("No schedule", "Nothing is currently scheduled.")
        else:
            schedule = self.engine.schedule
            assert schedule is not None
            self.notifier.info("Remaining time",
                               f"{schedule.action.label} in "
                               f"{format_duration(max(0.0, remaining))}.")

    # -- shutdown / close handling ----------------------------------------------------

    def handle_close(self) -> bool:
        """True when the window close should be intercepted (minimize to tray)."""
        if self.settings.minimize_to_tray:
            return True
        return not self.exit_app()

    def exit_app(self) -> bool:
        """Attempt to exit.  Returns True when quitting should proceed."""
        schedule = self.engine.schedule
        if schedule is not None and not dialogs.confirm_exit(
                self._main_window, schedule, self.settings.clock_format):
            return False
        if self.power.shutdown_initiated:
            # Never leave a shutdown we initiated unattended.
            try:
                self.power.cancel_system_shutdown()
                self.notifier.info("Shutdown cancelled",
                                   "Time exited and cancelled its shutdown.")
            except PowerError:
                pass
        if self.engine.active:
            write_state(config_dir(), self.engine.schedule)
        self.quit()
        return True

    def _on_about_to_quit(self) -> None:
        self._driver.stop()
        if self.engine.active:
            write_state(config_dir(), self.engine.schedule)

    # -- second-instance activation -----------------------------------------------------

    def _setup_local_server(self) -> None:
        QLocalServer.removeServer(_LOCAL_SERVER_NAME)
        self._server = QLocalServer(self)
        if self._server.listen(_LOCAL_SERVER_NAME):
            self._server.newConnection.connect(self._on_local_connection)

    def _on_local_connection(self) -> None:
        connection = self._server.nextPendingConnection()
        if connection is None:
            return
        connection.readyRead.connect(self._on_local_data)
        connection.disconnected.connect(connection.deleteLater)

    def _on_local_data(self) -> None:
        connection = self.sender()
        if connection is not None:
            connection.readAll()
        self.show_main_window()
