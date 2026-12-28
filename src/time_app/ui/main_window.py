"""The main scheduling window."""
from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QTime, QTimer, Qt
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton,
    QRadioButton, QSizePolicy, QSpinBox, QStackedWidget, QTimeEdit, QToolButton,
    QVBoxLayout, QWidget,
)

from ..models import ClockRequest, CountdownRequest, PowerAction, Schedule, ScheduleMode
from ..utils import TAGLINE, format_date, format_duration, format_target

_COUNTDOWN_PRESETS = (("15m", 0, 15), ("30m", 0, 30), ("1h", 1, 0), ("2h", 2, 0))


class MainWindow(QMainWindow):
    """Compact scheduling interface.

    The controller (``TimeApp``) is passed in and must expose:
    ``start_schedule(request)``, ``cancel_schedule()``, ``open_settings()``,
    ``settings`` (Settings), ``active_schedule()`` and ``remaining_seconds()``.
    """

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.setWindowTitle("Time")
        self.setWindowFlags(self.windowFlags())
        self.setMinimumWidth(400)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        root.addWidget(self._build_header())
        root.addWidget(self._build_schedule_card())
        root.addWidget(self._build_status_card())
        root.addStretch(1)
        root.addWidget(self._build_buttons())

        # 1 Hz refresh, but only while the window is actually visible.
        self._ui_timer = QTimer(self)
        self._ui_timer.setInterval(1000)
        self._ui_timer.timeout.connect(self._on_tick)

        self._load_preferences()
        self.update_state(controller.active_schedule())
        self._on_tick()

    # ------------------------------------------------------------------ header

    def _build_header(self) -> QWidget:
        box = QHBoxLayout()
        left = QVBoxLayout()
        title = QLabel("Time")
        title.setObjectName("headerTitle")
        tagline = QLabel(TAGLINE)
        tagline.setObjectName("headerTagline")
        left.addWidget(title)
        left.addWidget(tagline)
        left.addStretch(1)

        right = QVBoxLayout()
        right.setAlignment(Qt.AlignRight)
        self._clock_label = QLabel("--:--:--")
        self._clock_label.setObjectName("clockLabel")
        self._clock_label.setAlignment(Qt.AlignRight)
        self._date_label = QLabel("")
        self._date_label.setObjectName("dateLabel")
        self._date_label.setAlignment(Qt.AlignRight)
        right.addWidget(self._clock_label)
        right.addWidget(self._date_label)

        box.addLayout(left)
        box.addStretch(1)
        box.addLayout(right)
        holder = QWidget()
        holder.setLayout(box)
        return holder

    # ------------------------------------------------------------ schedule card

    def _card(self) -> tuple[QFrame, QVBoxLayout]:
        frame = QFrame()
        frame.setObjectName("card")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(10)
        return frame, layout

    def _build_schedule_card(self) -> QWidget:
        frame, layout = self._card()
        title = QLabel("SCHEDULE")
        title.setObjectName("cardTitle")
        layout.addWidget(title)

        # Segmented mode switch
        mode_row = QHBoxLayout()
        self._btn_clock = QToolButton()
        self._btn_clock.setObjectName("segment")
        self._btn_clock.setText("At a specific time")
        self._btn_clock.setCheckable(True)
        self._btn_clock.setCursor(Qt.PointingHandCursor)
        self._btn_countdown = QToolButton()
        self._btn_countdown.setObjectName("segment")
        self._btn_countdown.setText("Countdown")
        self._btn_countdown.setCheckable(True)
        self._btn_countdown.setCursor(Qt.PointingHandCursor)
        self._mode_group = QButtonGroup(self)
        self._mode_group.setExclusive(True)
        self._mode_group.addButton(self._btn_clock, 0)
        self._mode_group.addButton(self._btn_countdown, 1)
        self._mode_group.idClicked.connect(self._on_mode_changed)
        mode_row.addWidget(self._btn_clock)
        mode_row.addWidget(self._btn_countdown)
        mode_row.addStretch(1)
        layout.addLayout(mode_row)

        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_clock_page())
        self._stack.addWidget(self._build_countdown_page())
        layout.addWidget(self._stack)

        # Action selection
        action_row = QHBoxLayout()
        action_row.addWidget(QLabel("Action:"))
        self._radio_sleep = QRadioButton("Sleep")
        self._radio_shutdown = QRadioButton("Shutdown")
        self._action_group = QButtonGroup(self)
        self._action_group.setExclusive(True)
        self._action_group.addButton(self._radio_sleep, 0)
        self._action_group.addButton(self._radio_shutdown, 1)
        self._action_group.idClicked.connect(self._remember_preferences)
        action_row.addWidget(self._radio_sleep)
        action_row.addWidget(self._radio_shutdown)
        action_row.addStretch(1)
        layout.addLayout(action_row)
        return frame

    def _build_clock_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        row = QHBoxLayout()
        row.addWidget(QLabel("Time (24-hour):"))
        self._time_edit = QTimeEdit()
        self._time_edit.setDisplayFormat("HH:mm")
        self._time_edit.setTime(QTime(22, 30))
        self._time_edit.timeChanged.connect(self._on_inputs_changed)
        row.addWidget(self._time_edit)
        row.addStretch(1)
        layout.addLayout(row)

        self._clock_hint = QLabel("")
        self._clock_hint.setObjectName("hintLabel")
        layout.addWidget(self._clock_hint)
        return page

    def _build_countdown_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        row = QHBoxLayout()
        row.addWidget(QLabel("Duration:"))
        self._spin_hours = self._spin(0, 24, "h")
        self._spin_minutes = self._spin(0, 59, "m")
        self._spin_seconds = self._spin(0, 59, "s")
        for spin in (self._spin_hours, self._spin_minutes, self._spin_seconds):
            spin.valueChanged.connect(self._on_inputs_changed)
            row.addWidget(spin)
        row.addStretch(1)
        layout.addLayout(row)

        presets = QHBoxLayout()
        for label, hours, minutes in _COUNTDOWN_PRESETS:
            btn = QPushButton(label)
            btn.setObjectName("preset")
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFlat(True)
            btn.clicked.connect(lambda _=False, h=hours, m=minutes:
                                self._apply_preset(h, m))
            presets.addWidget(btn)
        presets.addStretch(1)
        layout.addLayout(presets)

        self._countdown_hint = QLabel("")
        self._countdown_hint.setObjectName("hintLabel")
        layout.addWidget(self._countdown_hint)
        return page

    @staticmethod
    def _spin(low: int, high: int, suffix: str) -> QSpinBox:
        spin = QSpinBox()
        spin.setRange(low, high)
        spin.setSuffix(f" {suffix}")
        spin.setMinimumWidth(78)
        return spin

    # -------------------------------------------------------------- status card

    def _build_status_card(self) -> QWidget:
        frame, layout = self._card()
        title_row = QHBoxLayout()
        title = QLabel("STATUS")
        title.setObjectName("cardTitle")
        title_row.addWidget(title)
        title_row.addStretch(1)
        self._status_chip = QLabel("Inactive")
        self._status_chip.setObjectName("statusChip")
        self._set_chip_state("inactive")
        title_row.addWidget(self._status_chip)
        layout.addLayout(title_row)

        self._action_value = QLabel("—")
        self._execution_value = QLabel("—")
        self._remaining_value = QLabel("—")
        layout.addWidget(self._info_row("Action", self._action_value))
        layout.addWidget(self._info_row("Executes at", self._execution_value))
        layout.addWidget(self._info_row("Remaining", self._remaining_value))
        return frame

    @staticmethod
    def _info_row(name: str, value: QLabel) -> QWidget:
        row = QHBoxLayout()
        key = QLabel(name)
        key.setObjectName("hintLabel")
        row.addWidget(key, 1)
        value.setObjectName("infoValue")
        value.setAlignment(Qt.AlignRight)
        row.addWidget(value, 2)
        holder = QWidget()
        holder.setLayout(row)
        return holder

    # ------------------------------------------------------------------ buttons

    def _build_buttons(self) -> QWidget:
        row = QHBoxLayout()
        self._start_button = QPushButton("Start Schedule")
        self._start_button.setObjectName("primary")
        self._start_button.setDefault(True)
        self._start_button.clicked.connect(self._on_start)
        self._cancel_button = QPushButton("Cancel Schedule")
        self._cancel_button.setObjectName("danger")
        self._cancel_button.clicked.connect(self.controller.user_cancel)
        settings_button = QPushButton("Settings")
        settings_button.clicked.connect(self.controller.open_settings)
        self._cancel_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        for w in (self._start_button, self._cancel_button, settings_button):
            row.addWidget(w)
        holder = QWidget()
        holder.setLayout(row)
        return holder

    # ----------------------------------------------------------------- helpers

    def _set_chip_state(self, state: str) -> None:
        chip = self._status_chip
        chip.setProperty("state", state)
        text = {"inactive": "Inactive", "active": "Scheduled",
                "warning": "Warning"}.get(state, state.title())
        chip.setText(text)
        chip.style().unpolish(chip)
        chip.style().polish(chip)

    def current_action(self) -> PowerAction:
        return (PowerAction.SHUTDOWN if self._radio_shutdown.isChecked()
                else PowerAction.SLEEP)

    def current_mode(self) -> ScheduleMode:
        return (ScheduleMode.CLOCK if self._btn_clock.isChecked()
                else ScheduleMode.COUNTDOWN)

    def _duration_seconds(self) -> int:
        return (self._spin_hours.value() * 3600
                + self._spin_minutes.value() * 60
                + self._spin_seconds.value())

    def _build_request(self) -> ClockRequest | CountdownRequest:
        if self.current_mode() is ScheduleMode.CLOCK:
            time = self._time_edit.time()
            return ClockRequest(action=self.current_action(),
                                hour=time.hour(), minute=time.minute())
        return CountdownRequest(action=self.current_action(),
                                hours=self._spin_hours.value(),
                                minutes=self._spin_minutes.value(),
                                seconds=self._spin_seconds.value())

    def _on_mode_changed(self, index: int) -> None:
        self._stack.setCurrentIndex(index)
        self._remember_preferences()
        self._on_inputs_changed()

    def _apply_preset(self, hours: int, minutes: int) -> None:
        self._spin_hours.setValue(hours)
        self._spin_minutes.setValue(minutes)
        self._spin_seconds.setValue(0)
        self._remember_preferences()
        self._on_inputs_changed()

    def _on_inputs_changed(self) -> None:
        self._remember_preferences()
        now = datetime.now()
        if self.current_mode() is ScheduleMode.CLOCK:
            time = self._time_edit.time()
            from ..models import next_occurrence
            target = next_occurrence(now, time.hour(), time.minute())
            self._clock_hint.setText(f"Scheduled for {format_target(target, now)}")
        else:
            total = self._duration_seconds()
            self._start_button.setEnabled(total > 0)
            if total:
                target = datetime.fromtimestamp(now.timestamp() + total)
                self._countdown_hint.setText(
                    f"Total {format_duration(total)} — executes "
                    f"{format_target(target, now)}")
            else:
                self._countdown_hint.setText("Set a duration greater than zero.")

    # -- state pushed from the controller ----------------------------------------

    def update_state(self, schedule: Schedule | None) -> None:
        active = schedule is not None
        self._cancel_button.setEnabled(active)
        if active:
            assert schedule is not None
            clock_format = self.controller.settings.clock_format
            self._set_chip_state("active")
            self._action_value.setText(schedule.action.label)
            self._execution_value.setText(
                format_target(schedule.execution_time, clock_format=clock_format))
        else:
            self._set_chip_state("inactive")
            self._action_value.setText("—")
            self._execution_value.setText("—")
            self._remaining_value.setText("—")

    def set_warning(self, active: bool) -> None:
        if active:
            self._set_chip_state("warning")

    def set_action(self, action: PowerAction) -> None:
        """Preselect a power action (used by the tray 'Custom…' entries)."""
        self._radio_shutdown.setChecked(action is PowerAction.SHUTDOWN)
        self._radio_sleep.setChecked(action is PowerAction.SLEEP)

    # -- clock / countdown refresh (window visible only) ---------------------------

    def _on_tick(self) -> None:
        now = datetime.now()
        clock_format = self.controller.settings.clock_format
        self._clock_label.setText(now.strftime("%H:%M:%S")
                                  if clock_format == "24h"
                                  else now.strftime("%I:%M:%S %p").lstrip("0"))
        self._date_label.setText(format_date(now))
        schedule = self.controller.active_schedule()
        if schedule is not None:
            remaining = max(0.0, self.controller.remaining_seconds() or 0.0)
            self._remaining_value.setText(format_duration(remaining))
            soonest = self.controller.warning_threshold()
            self._set_chip_state("warning" if remaining <= soonest else "active")

    def _on_start(self) -> None:
        request = self._build_request()
        self.controller.start_schedule(request)

    def _load_preferences(self) -> None:
        settings = self.controller.settings
        mode = ScheduleMode.CLOCK
        if settings.remember_last_mode and settings.last_mode:
            try:
                mode = ScheduleMode(settings.last_mode)
            except ValueError:
                pass
        self._btn_clock.setChecked(mode is ScheduleMode.CLOCK)
        self._btn_countdown.setChecked(mode is ScheduleMode.COUNTDOWN)
        self._stack.setCurrentIndex(0 if mode is ScheduleMode.CLOCK else 1)

        action = PowerAction.SLEEP
        if settings.remember_last_action and settings.last_action:
            try:
                action = PowerAction(settings.last_action)
            except ValueError:
                pass
        self._radio_sleep.setChecked(action is PowerAction.SLEEP)
        self._radio_shutdown.setChecked(action is PowerAction.SHUTDOWN)

    def _remember_preferences(self) -> None:
        settings = self.controller.settings
        updates = {}
        if settings.remember_last_mode:
            updates["last_mode"] = self.current_mode().value
        if settings.remember_last_action:
            updates["last_action"] = self.current_action().value
        if updates:
            self.controller.update_settings(**updates)

    # -- show/hide: timer discipline ----------------------------------------------

    def showEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        super().showEvent(event)
        self._ui_timer.start()
        self._on_tick()

    def hideEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        super().hideEvent(event)
        self._ui_timer.stop()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        # Default behavior: minimize to the tray instead of quitting.
        if self.controller.handle_close():
            event.ignore()
            self.hide()
        else:
            event.accept()
