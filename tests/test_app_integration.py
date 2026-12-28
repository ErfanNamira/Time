"""End-to-end application flow tests on the offscreen Qt platform.

The real TimeApp controller is exercised with:
* faked power operations (never touches the OS),
* auto-confirmed dialogs,
* a recording notification sink,
* an isolated config directory.
"""
from datetime import datetime, timedelta

import pytest

from time_app.models import CountdownRequest, PowerAction, build_schedule
from time_app.power_manager import PowerManager, SHUTDOWN_DIALOG_TIMEOUT
from time_app.scheduler import write_state

pytest.importorskip("PySide6")


@pytest.fixture
def app(time_app, monkeypatch, sink, fake_backend):
    """Per-test reset: isolated dialogs, notifications and power backend."""
    from time_app.ui import dialogs

    monkeypatch.setattr(dialogs, "confirm_schedule", lambda *a, **k: True)
    monkeypatch.setattr(dialogs, "confirm_replace", lambda *a, **k: True)
    monkeypatch.setattr(dialogs, "confirm_restore", lambda *a, **k: True)
    monkeypatch.setattr(time_app, "power", PowerManager(fake_backend))
    time_app.notifier.attach(sink)
    time_app.engine.cancel()
    write_state(time_app.settings_manager.path.parent, None)
    time_app._pending_prefs = {}
    return time_app


class TestScheduleLifecycle:
    def test_start_countdown_schedule(self, app, sink):
        app.start_schedule(CountdownRequest(PowerAction.SLEEP, minutes=30))
        schedule = app.engine.schedule
        assert schedule is not None
        assert schedule.action is PowerAction.SLEEP
        assert schedule.duration_seconds == 1800
        assert any("Sleep scheduled" in t for t in sink.titles())
        # persisted for restart recovery
        from time_app.scheduler import read_state
        assert read_state(app.settings_manager.path.parent) is not None

    def test_cancel_notifies_and_clears(self, app, sink):
        app.start_schedule(CountdownRequest(PowerAction.SHUTDOWN, minutes=5))
        app.user_cancel()
        assert app.engine.active is False
        from time_app.scheduler import read_state
        assert read_state(app.settings_manager.path.parent) is None
        assert any("cancelled" in t.lower() for t in sink.titles())

    def test_replacement_flow(self, app, monkeypatch):
        from time_app.ui import dialogs

        declined = iter([False])  # user declines the first replacement prompt
        monkeypatch.setattr(dialogs, "confirm_replace",
                            lambda *a, **k: next(declined))
        app.start_schedule(CountdownRequest(PowerAction.SLEEP, minutes=30))
        first = app.engine.schedule
        app.start_schedule(CountdownRequest(PowerAction.SHUTDOWN, minutes=5))
        assert app.engine.schedule is first  # kept the original

    def test_confirmation_declined(self, app, monkeypatch):
        from time_app.ui import dialogs

        monkeypatch.setattr(dialogs, "confirm_schedule", lambda *a, **k: False)
        app.start_schedule(CountdownRequest(PowerAction.SLEEP, minutes=30))
        assert app.engine.active is False

    def test_invalid_request_notifies_error(self, app, sink):
        app.start_schedule(CountdownRequest(PowerAction.SLEEP, hours=30))
        assert app.engine.active is False
        assert any("Invalid" in t for t in sink.titles())

    def test_quick_schedule_from_tray(self, app):
        app._quick_schedule(PowerAction.SHUTDOWN, 15)
        schedule = app.engine.schedule
        assert schedule is not None
        assert schedule.action is PowerAction.SHUTDOWN
        assert schedule.duration_seconds == 900


class TestExecution:
    def test_execute_shutdown(self, app, fake_backend, sink):
        app.start_schedule(CountdownRequest(PowerAction.SHUTDOWN, seconds=1))
        app.engine.cancel()  # avoid the real timer path
        schedule = build_schedule(CountdownRequest(PowerAction.SHUTDOWN,
                                                   seconds=1))
        app._on_engine_event(
            type("E", (), {"is_execute": True, "is_warning": False,
                           "is_missed": False, "schedule": schedule})())
        assert fake_backend.calls == [("shutdown",
                                       fake_backend.calls[0][1],
                                       SHUTDOWN_DIALOG_TIMEOUT)]
        assert app.power.shutdown_initiated is True
        assert any("Shutting down" in t for t in sink.titles())

    def test_execute_sleep(self, app, fake_backend):
        schedule = build_schedule(CountdownRequest(PowerAction.SLEEP,
                                                   seconds=1))
        event = type("E", (), {"is_execute": True, "is_warning": False,
                               "is_missed": False, "schedule": schedule})()
        app._on_engine_event(event)
        assert fake_backend.calls == [("suspend",)]

    def test_execute_failure_notifies_error(self, app, sink):
        from conftest import FakePowerBackend

        app.power = PowerManager(FakePowerBackend(fail_shutdown=True))
        schedule = build_schedule(CountdownRequest(PowerAction.SHUTDOWN,
                                                   seconds=1))
        event = type("E", (), {"is_execute": True, "is_warning": False,
                               "is_missed": False, "schedule": schedule})()
        app._on_engine_event(event)
        assert any("failed" in t for t in sink.titles())

    def test_warning_event_notifies_and_marks_tray(self, app, sink):
        schedule = build_schedule(CountdownRequest(PowerAction.SLEEP,
                                                   minutes=30))
        app.engine.arm(schedule)
        event = type("E", (), {"is_execute": False, "is_warning": True,
                               "is_missed": False, "schedule": schedule,
                               "interval": 300})()
        app._on_engine_event(event)
        assert any("5 minutes" in t for t in sink.titles())

    def test_cancel_aborts_own_shutdown(self, app, fake_backend, sink):
        app.power.initiate_shutdown("bye", 15)
        app.user_cancel()
        assert ("abort",) in fake_backend.calls
        assert app.power.shutdown_initiated is False

    def test_cancel_never_aborts_foreign_shutdown(self, app, fake_backend):
        # shutdown not initiated by us (flag never set) -> no abort call
        app.user_cancel()
        assert fake_backend.calls == []


class TestRestartRecovery:
    def test_pending_future_schedule_offered_for_restore(self, app):
        from time_app.scheduler import read_state

        app.start_schedule(CountdownRequest(PowerAction.SHUTDOWN, minutes=30))
        # simulate an app restart: the engine starts empty, state is on disk
        app.engine.cancel()
        assert read_state(app.settings_manager.path.parent).action is \
            PowerAction.SHUTDOWN
        app._restore_pending_schedule()
        assert app.engine.schedule is not None

    def test_expired_schedule_reported_missed_not_executed(self, app, sink,
                                                           fake_backend):
        # Created an hour ago for a 30-minute countdown: expired half an
        # hour ago (e.g. the machine was off/asleep at that moment).
        past = datetime.now() - timedelta(minutes=60)
        expired = build_schedule(CountdownRequest(PowerAction.SHUTDOWN,
                                                  minutes=30), now=past)
        assert expired.execution_time < datetime.now()
        write_state(app.settings_manager.path.parent, expired)
        app._restore_pending_schedule()
        assert app.engine.active is False          # never silently executes
        assert fake_backend.calls == []            # no power call at all
        assert any("missed" in t.lower() for t in sink.titles())
        from time_app.scheduler import read_state
        assert read_state(app.settings_manager.path.parent) is None

    def test_restore_declined_discards_state(self, app, monkeypatch):
        from time_app.scheduler import read_state
        from time_app.ui import dialogs

        monkeypatch.setattr(dialogs, "confirm_restore", lambda *a, **k: False)
        app.start_schedule(CountdownRequest(PowerAction.SLEEP, minutes=30))
        app.engine.cancel()
        app._restore_pending_schedule()
        assert app.engine.active is False
        assert read_state(app.settings_manager.path.parent) is None




class TestEngineEventMissed:
    def test_missed_event_clears_and_notifies(self, app, sink):
        schedule = build_schedule(CountdownRequest(PowerAction.SLEEP,
                                                   minutes=30))
        app.engine.arm(schedule)
        event = type("E", (), {"is_execute": False, "is_warning": False,
                               "is_missed": True, "schedule": schedule})()
        app._on_engine_event(event)
        assert app.engine.active is False
        assert any("missed" in t.lower() for t in sink.titles())
