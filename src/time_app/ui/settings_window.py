"""Dedicated settings dialog."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel,
    QLineEdit, QVBoxLayout,
)

from ..settings import Settings
from ..utils import format_intervals, parse_intervals


class SettingsWindow(QDialog):
    """Edit every persisted preference; validation happens on accept."""

    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.setWindowTitle("Settings")
        self.setMinimumWidth(420)
        self._result_settings: Settings | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        settings = controller.settings

        form = QFormLayout()
        form.setSpacing(10)

        self.startup_check = QCheckBox("Start Time with Windows")
        self.startup_check.setChecked(settings.run_on_startup)
        form.addRow(self.startup_check)

        self.tray_check = QCheckBox("Minimize to tray when closing the window")
        self.tray_check.setChecked(settings.minimize_to_tray)
        form.addRow(self.tray_check)

        self.notifications_check = QCheckBox("Show desktop notifications")
        self.notifications_check.setChecked(settings.show_notifications)
        form.addRow(self.notifications_check)

        self.warnings_check = QCheckBox("Warn before a scheduled execution")
        self.warnings_check.setChecked(settings.warn_before_execution)
        form.addRow(self.warnings_check)

        self.intervals_edit = QLineEdit(format_intervals(settings.warning_intervals))
        self.intervals_edit.setToolTip(
            "Comma-separated lead times before execution, e.g. 5m, 1m, 10s")
        form.addRow("Warning intervals", self.intervals_edit)

        self.clock_combo = QComboBox()
        self.clock_combo.addItem("24-hour clock", "24h")
        self.clock_combo.addItem("12-hour clock", "12h")
        index = self.clock_combo.findData(settings.clock_format)
        self.clock_combo.setCurrentIndex(index if index >= 0 else 0)
        form.addRow("Clock format", self.clock_combo)

        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Match Windows", "system")
        self.theme_combo.addItem("Light", "light")
        self.theme_combo.addItem("Dark", "dark")
        index = self.theme_combo.findData(settings.theme)
        self.theme_combo.setCurrentIndex(index if index >= 0 else 0)
        form.addRow("Theme", self.theme_combo)

        self.remember_mode_check = QCheckBox("Remember last scheduling mode")
        self.remember_mode_check.setChecked(settings.remember_last_mode)
        form.addRow(self.remember_mode_check)

        self.remember_action_check = QCheckBox("Remember last power action")
        self.remember_action_check.setChecked(settings.remember_last_action)
        form.addRow(self.remember_action_check)

        layout.addLayout(form)

        self.error_label = QLabel("")
        self.error_label.setObjectName("errorLabel")
        self.error_label.setWordWrap(True)
        layout.addWidget(self.error_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _validate(self) -> Settings | None:
        intervals_text = self.intervals_edit.text()
        try:
            intervals = parse_intervals(intervals_text)
        except ValueError as exc:
            self.error_label.setText(str(exc))
            return None
        if self.warnings_check.isChecked() and not intervals:
            self.error_label.setText("Enter at least one warning interval.")
            return None
        settings = self.controller.settings
        return settings.__class__(
            run_on_startup=self.startup_check.isChecked(),
            minimize_to_tray=self.tray_check.isChecked(),
            show_notifications=self.notifications_check.isChecked(),
            warn_before_execution=self.warnings_check.isChecked(),
            warning_intervals=intervals,
            clock_format=self.clock_combo.currentData(),
            theme=self.theme_combo.currentData(),
            remember_last_mode=self.remember_mode_check.isChecked(),
            remember_last_action=self.remember_action_check.isChecked(),
            last_mode=settings.last_mode,
            last_action=settings.last_action,
        )

    def _on_accept(self) -> None:
        settings = self._validate()
        if settings is None:
            return
        self._result_settings = settings
        self.accept()

    # -- accessors ---------------------------------------------------------------

    @property
    def result_settings(self) -> Settings | None:
        return self._result_settings
