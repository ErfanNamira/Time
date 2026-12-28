"""Shared fixtures for the Time test suite.

Windows power operations are ALWAYS mocked here - CI must never shut down
or suspend the runner.  Qt tests run on the offscreen platform.
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Make "time_app" importable regardless of how pytest was invoked.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

# Headless Qt for UI tests (must happen before importing PySide6).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from time_app.power_manager import PowerError  # noqa: E402


class FakeClock:
    """Deterministic wall + monotonic clock for engine tests."""

    def __init__(self, start: datetime | None = None, mono: float = 1000.0):
        self.now = start or datetime(2026, 1, 1, 10, 0, 0)
        self.mono = mono

    def advance(self, seconds: float) -> None:
        self.now = self.now + timedelta(seconds=seconds)
        self.mono += seconds

    @property
    def wall(self) -> datetime:
        return self.now


class RecordingSink:
    """Notification sink that records messages for assertions."""

    def __init__(self):
        self.messages: list[tuple[str, str, str]] = []

    def show_message(self, title: str, message: str, kind: str = "info") -> None:
        self.messages.append((title, message, kind))

    def titles(self) -> list[str]:
        return [title for title, _, _ in self.messages]


class FakePowerBackend:
    """Records power calls; can be configured to fail. Never touches the OS."""

    def __init__(self, fail_suspend=False, fail_shutdown=False, fail_abort=False):
        self.fail_suspend = fail_suspend
        self.fail_shutdown = fail_shutdown
        self.fail_abort = fail_abort
        self.calls: list[tuple] = []

    def suspend(self) -> None:
        self.calls.append(("suspend",))
        if self.fail_suspend:
            raise PowerError("Windows refused the sleep request.", 21)

    def initiate_shutdown(self, message: str, timeout: int) -> None:
        self.calls.append(("shutdown", message, timeout))
        if self.fail_shutdown:
            raise PowerError("Windows refused the shutdown request.", 1190)

    def abort_shutdown(self) -> None:
        self.calls.append(("abort",))
        if self.fail_abort:
            raise PowerError("Could not cancel the shutdown.", 1191)


@pytest.fixture
def fake_clock():
    return FakeClock()


@pytest.fixture
def sink():
    return RecordingSink()


@pytest.fixture
def fake_backend():
    return FakePowerBackend()


@pytest.fixture(scope="session")
def time_app(tmp_path_factory):
    """One QApplication/TimeApp per process (a Qt requirement).

    Runs on the offscreen platform with an isolated config directory and a
    real controller: dialogs/notifications/power are faked per-test by the
    ``app`` fixture in test_app_integration.py.
    """
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    config_dir = tmp_path_factory.mktemp("config")
    os.environ["TIME_CONFIG_DIR"] = str(config_dir)
    from time_app.application import TimeApp
    from time_app.scheduler import write_state

    app = TimeApp([])
    app.notifier.enabled = True
    yield app
    write_state(config_dir, None)
