"""MainWindow and SettingsWindow behavior tests (offscreen platform)."""
import pytest

from time_app.models import PowerAction, ScheduleMode

pytest.importorskip("PySide6")


@pytest.fixture
def window(time_app, monkeypatch, sink, fake_backend):
    from time_app.power_manager import PowerManager
    from time_app.ui import dialogs

    monkeypatch.setattr(dialogs, "confirm_schedule", lambda *a, **k: True)
    monkeypatch.setattr(dialogs, "confirm_replace", lambda *a, **k: True)
    time_app.power = PowerManager(fake_backend)
    time_app.notifier.attach(sink)
    time_app.engine.cancel()
    time_app.show_main_window()
    return time_app._main_window


class TestMainWindow:
    def test_opens_hidden_components(self, time_app):
        assert time_app._main_window is None
        time_app.show_main_window()
        assert time_app._main_window is not None
        assert time_app._main_window.isVisible()

    def test_default_mode_is_clock_or_remembered(self, window):
        assert window.current_mode() in (ScheduleMode.CLOCK,
                                        ScheduleMode.COUNTDOWN)

    def test_mode_switching_updates_stack(self, window):
        window._btn_countdown.click()
        assert window.current_mode() is ScheduleMode.COUNTDOWN
        assert window._stack.currentIndex() == 1
        window._btn_clock.click()
        assert window.current_mode() is ScheduleMode.CLOCK
        assert window._stack.currentIndex() == 0

    def test_action_selection(self, window):
        window._radio_shutdown.click()
        assert window.current_action() is PowerAction.SHUTDOWN
        window._radio_sleep.click()
        assert window.current_action() is PowerAction.SLEEP

    def test_set_action(self, window):
        window.set_action(PowerAction.SHUTDOWN)
        assert window.current_action() is PowerAction.SHUTDOWN

    def test_countdown_preset_applies_values(self, window):
        window._btn_countdown.click()
        window._apply_preset(1, 0)  # "1h" preset
        assert window._spin_hours.value() == 1
        assert window._duration_seconds() == 3600

    def test_start_disabled_for_zero_duration(self, window):
        window._btn_countdown.click()
        for spin in (window._spin_hours, window._spin_minutes,
                     window._spin_seconds):
            spin.setValue(0)
        assert window._start_button.isEnabled() is False

    def test_start_button_schedules(self, window, time_app):
        window._btn_countdown.click()
        window._apply_preset(0, 15)
        window._radio_sleep.click()
        expected_action = window.current_action()
        window._on_start()
        schedule = time_app.engine.schedule
        assert schedule is not None
        assert schedule.duration_seconds == 900
        assert schedule.action is expected_action

    def test_update_state_active_schedule(self, window, time_app):
        from time_app.models import CountdownRequest
        time_app.start_schedule(CountdownRequest(PowerAction.SHUTDOWN,
                                                 minutes=25))
        window.update_state(time_app.active_schedule())
        assert window._action_value.text() == "Shutdown"
        assert window._cancel_button.isEnabled()
        window.update_state(None)
        assert window._action_value.text() == "—"
        assert not window._cancel_button.isEnabled()

    def test_close_hides_to_tray_by_default(self, window, time_app):
        # minimize_to_tray defaults to True -> close is intercepted
        assert time_app.settings.minimize_to_tray is True
        window.close()
        assert not window.isVisible()
        # the app object itself is still alive (session fixture keeps it)


class TestSettingsWindow:
    def test_builds_and_validates(self, time_app):
        from time_app.ui.settings_window import SettingsWindow

        dialog = SettingsWindow(time_app)
        assert dialog.clock_combo.currentData() == time_app.settings.clock_format
        dialog.intervals_edit.setText("5m, 1m, 10s")
        dialog._on_accept()
        result = dialog.result_settings
        assert result is not None
        assert result.warning_intervals == (300, 60, 10)
        assert result.theme == time_app.settings.theme

    def test_invalid_intervals_block_accept(self, time_app):
        from time_app.ui.settings_window import SettingsWindow

        dialog = SettingsWindow(time_app)
        dialog.intervals_edit.setText("banana")
        dialog._on_accept()
        assert dialog.result_settings is None
        assert "not a valid interval" in dialog.error_label.text()

    def test_apply_settings_updates_app(self, time_app):
        from time_app.ui.settings_window import SettingsWindow

        dialog = SettingsWindow(time_app)
        dialog.intervals_edit.setText("2m, 30s")
        dialog.theme_combo.setCurrentIndex(2)  # dark
        dialog._on_accept()
        time_app.apply_settings(dialog.result_settings)
        assert time_app.settings.theme == "dark"
        assert time_app.settings.warning_intervals == (120, 30)
        assert time_app.settings_manager.settings.theme == "dark"


class TestTrayIconStates:
    def test_icon_states_render(self):
        from time_app.icons import tray_icon

        for state in ("idle", "scheduled", "warning", "error"):
            icon = tray_icon(state)
            assert icon is not None

    def test_invalid_state_falls_back(self):
        from time_app.icons import tray_icon

        assert tray_icon("nonexistent") is not None
