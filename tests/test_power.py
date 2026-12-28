"""Tests for the ctypes Windows power layer.

Everything is faked: the test suite must never suspend or shut down the
machine it runs on (CI runs on shared Windows runners!).
"""
from types import SimpleNamespace

import pytest

from time_app.power_manager import (ERROR_NOT_ALL_ASSIGNED, PowerError,
                                    PowerManager, WindowsPowerBackend,
                                    _Dlls, SHUTDOWN_DIALOG_TIMEOUT)


class FakeFunc:
    def __init__(self, retval=1):
        self.retval = retval
        self.calls = []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return self.retval


def make_dlls(*, last_error=0, open_token=1, lookup=1, adjust=1,
              initiate=1, abort=1, suspend=1):
    kernel32 = SimpleNamespace(
        GetCurrentProcess=FakeFunc(-1),
        CloseHandle=FakeFunc(1),
        GetLastError=FakeFunc(last_error),
    )
    advapi32 = SimpleNamespace(
        OpenProcessToken=FakeFunc(open_token),
        LookupPrivilegeValueW=FakeFunc(lookup),
        AdjustTokenPrivileges=FakeFunc(adjust),
        InitiateSystemShutdownW=FakeFunc(initiate),
        AbortSystemShutdownW=FakeFunc(abort),
    )
    powrprof = SimpleNamespace(SetSuspendState=FakeFunc(suspend))
    return _Dlls(kernel32, advapi32, powrprof)


class TestWindowsPowerBackend:
    def test_suspend_calls_setsuspendstate_not_hibernate(self):
        dlls = make_dlls()
        WindowsPowerBackend(dlls).suspend()
        args = dlls.powrprof.SetSuspendState.calls[0][0]
        # Hibernate=False, ForceCritical=False, DisableWakeEvent=False
        assert args == (False, False, False)

    def test_suspend_failure_raises_power_error(self):
        dlls = make_dlls(suspend=0, last_error=21)
        with pytest.raises(PowerError):
            WindowsPowerBackend(dlls).suspend()

    def test_initiate_shutdown_sequence(self):
        dlls = make_dlls()
        WindowsPowerBackend(dlls).initiate_shutdown("msg", 15)
        # privilege acquired first
        assert dlls.advapi32.OpenProcessToken.calls
        assert dlls.advapi32.LookupPrivilegeValueW.calls
        assert dlls.advapi32.AdjustTokenPrivileges.calls
        args = dlls.advapi32.InitiateSystemShutdownW.calls[0][0]
        assert args[0] is None          # local machine
        assert args[1] == "msg"
        assert args[2] == 15
        assert args[3] is False         # do not force apps closed
        assert args[4] is False         # do not reboot

    def test_initiate_shutdown_refused(self):
        dlls = make_dlls(initiate=0, last_error=1190)
        with pytest.raises(PowerError):
            WindowsPowerBackend(dlls).initiate_shutdown("msg", 15)

    def test_open_process_token_failure(self):
        dlls = make_dlls(open_token=0, last_error=5)
        with pytest.raises(PowerError):
            WindowsPowerBackend(dlls).initiate_shutdown("msg", 15)
        assert not dlls.advapi32.InitiateSystemShutdownW.calls

    def test_privilege_not_assigned(self):
        # AdjustTokenPrivileges "succeeds" but GetLastError says
        # ERROR_NOT_ALL_ASSIGNED -> must be treated as failure.
        dlls = make_dlls(adjust=1, last_error=ERROR_NOT_ALL_ASSIGNED)
        with pytest.raises(PowerError):
            WindowsPowerBackend(dlls).initiate_shutdown("msg", 15)

    def test_abort_shutdown_sequence(self):
        dlls = make_dlls()
        WindowsPowerBackend(dlls).abort_shutdown()
        assert dlls.advapi32.AbortSystemShutdownW.calls

    def test_lookup_privilege_failure(self):
        dlls = make_dlls(lookup=0, last_error=1722)
        with pytest.raises(PowerError):
            WindowsPowerBackend(dlls).abort_shutdown()

    def test_ctypes_signatures_configured(self):
        # The real DLL bundle must set argtypes for 64-bit safety.  On
        # non-Windows test hosts we assert the LUID type resolves (either
        # from wintypes or the portable fallback).
        from time_app.power_manager import LUID_t

        assert LUID_t is not None
        assert SHUTDOWN_DIALOG_TIMEOUT >= 5


class TestPowerManager:
    def test_suspend_delegates(self, fake_backend):
        PowerManager(fake_backend).suspend()
        assert fake_backend.calls == [("suspend",)]

    def test_initiate_sets_flag(self, fake_backend):
        manager = PowerManager(fake_backend)
        assert manager.shutdown_initiated is False
        manager.initiate_shutdown("bye", 15)
        assert manager.shutdown_initiated is True
        assert fake_backend.calls == [("shutdown", "bye", 15)]

    def test_cancel_requires_our_own_shutdown(self, fake_backend):
        manager = PowerManager(fake_backend)
        # A shutdown we did NOT initiate must never be aborted.
        assert manager.cancel_system_shutdown() is False
        assert fake_backend.calls == []

    def test_cancel_after_initiate(self, fake_backend):
        manager = PowerManager(fake_backend)
        manager.initiate_shutdown("bye", 15)
        assert manager.cancel_system_shutdown() is True
        assert fake_backend.calls == [("shutdown", "bye", 15), ("abort",)]
        assert manager.shutdown_initiated is False

    def test_cancel_failure_propagates(self):
        from conftest import FakePowerBackend

        manager = PowerManager(FakePowerBackend(fail_abort=True))
        manager.initiate_shutdown("bye", 15)
        with pytest.raises(PowerError):
            manager.cancel_system_shutdown()
        # flag stays set: the shutdown may still be running
        assert manager.shutdown_initiated is True

    def test_clear_flag(self, fake_backend):
        manager = PowerManager(fake_backend)
        manager.initiate_shutdown("bye", 15)
        manager.clear_shutdown_flag()
        assert manager.shutdown_initiated is False
        assert manager.cancel_system_shutdown() is False

    def test_error_surface_from_backend(self):
        from conftest import FakePowerBackend

        manager = PowerManager(FakePowerBackend(fail_suspend=True))
        with pytest.raises(PowerError):
            manager.suspend()
