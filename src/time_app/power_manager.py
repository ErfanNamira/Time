"""Native Windows power operations via ctypes.

* Sleep: ``SetSuspendState`` (S3 sleep, *not* hibernation).
* Shutdown: ``InitiateSystemShutdownEx`` with a short native countdown so
  applications can close normally, plus ``AbortSystemShutdown`` for reliable
  cancellation.  Normal users hold ``SeShutdownPrivilege`` by default, so no
  administrator rights are required.

Every Windows API call goes through an injectable ``dlls`` bundle, which
keeps the module fully unit-testable on non-Windows machines (tests inject
fakes; CI never performs a real shutdown).
"""
from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from typing import Protocol

# Windows constants -----------------------------------------------------------
ERROR_ALREADY_EXISTS = 183
ERROR_NOT_ALL_ASSIGNED = 1300
SE_PRIVILEGE_ENABLED = 0x00000002
TOKEN_QUERY = 0x00000008
TOKEN_ADJUST_PRIVILEGES = 0x00000020
SE_SHUTDOWN_NAME = "SeShutdownPrivilege"

#: Seconds the native Windows shutdown dialog counts down before the machine
#: powers off.  During this window the user can still cancel through Time
#: (the app calls AbortSystemShutdown) - a real final safety net.
SHUTDOWN_DIALOG_TIMEOUT = 15


class PowerError(RuntimeError):
    """A native power operation failed (message is user-presentable)."""

    def __init__(self, message: str, code: int | None = None):
        super().__init__(message)
        self.code = code


# --- ctypes structures --------------------------------------------------------

try:  # Windows
    LUID_t = wintypes.LUID
except AttributeError:  # development/test machines (non-Windows)
    class LUID_t(ctypes.Structure):  # noqa: N801
        _fields_ = [("LowPart", wintypes.DWORD),
                    ("HighPart", wintypes.LONG)]


class LUID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("Luid", LUID_t),
        ("Attributes", wintypes.DWORD),
    ]


class TOKEN_PRIVILEGES_1(ctypes.Structure):
    _fields_ = [
        ("PrivilegeCount", wintypes.DWORD),
        ("Privileges", LUID_AND_ATTRIBUTES * 1),
    ]


class _Dlls:
    """Bundle of the Win32 libraries used here (real or faked for tests)."""

    def __init__(self, kernel32, advapi32, powrprof):
        self.kernel32 = kernel32
        self.advapi32 = advapi32
        self.powrprof = powrprof
        self.kernel32.GetLastError.restype = wintypes.DWORD

    def last_error(self) -> int:
        return int(self.kernel32.GetLastError())


def _real_dlls() -> _Dlls:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=False)
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=False)
    powrprof = ctypes.WinDLL("powrprof", use_last_error=False)

    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    advapi32.OpenProcessToken.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    advapi32.LookupPrivilegeValueW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.POINTER(LUID_t)]
    advapi32.LookupPrivilegeValueW.restype = wintypes.BOOL
    advapi32.AdjustTokenPrivileges.argtypes = [
        wintypes.HANDLE, wintypes.BOOL, ctypes.c_void_p, wintypes.DWORD,
        ctypes.c_void_p, ctypes.c_void_p]
    advapi32.AdjustTokenPrivileges.restype = wintypes.BOOL
    advapi32.InitiateSystemShutdownW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
        wintypes.BOOL, wintypes.BOOL]
    advapi32.InitiateSystemShutdownW.restype = wintypes.BOOL
    advapi32.AbortSystemShutdownW.argtypes = [wintypes.LPCWSTR]
    advapi32.AbortSystemShutdownW.restype = wintypes.BOOL

    powrprof.SetSuspendState.argtypes = [wintypes.BOOL, wintypes.BOOL,
                                         wintypes.BOOL]
    powrprof.SetSuspendState.restype = wintypes.BOOL

    return _Dlls(kernel32, advapi32, powrprof)


# --- backends ------------------------------------------------------------------

class PowerBackend(Protocol):
    def suspend(self) -> None: ...
    def initiate_shutdown(self, message: str, timeout: int) -> None: ...
    def abort_shutdown(self) -> None: ...


class WindowsPowerBackend:
    """Real Windows implementation (lazy ``ctypes.WinDLL`` access)."""

    def __init__(self, dlls: _Dlls | None = None):
        self._dlls = dlls

    def _ensure(self) -> _Dlls:
        if self._dlls is None:
            self._dlls = _real_dlls()
        return self._dlls

    # SeShutdownPrivilege ----------------------------------------------------

    def _acquire_shutdown_privilege(self, dlls: _Dlls) -> None:
        kernel32, advapi32 = dlls.kernel32, dlls.advapi32
        token = wintypes.HANDLE()
        if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(),
                                         TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY,
                                         ctypes.byref(token)):
            raise PowerError("Could not open the process token.",
                             dlls.last_error())
        try:
            luid = LUID_t()
            if not advapi32.LookupPrivilegeValueW(
                    None, SE_SHUTDOWN_NAME, ctypes.byref(luid)):
                raise PowerError("Could not look up the shutdown privilege.",
                                 dlls.last_error())
            tp = TOKEN_PRIVILEGES_1()
            tp.PrivilegeCount = 1
            tp.Privileges[0].Luid = luid
            tp.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED
            advapi32.AdjustTokenPrivileges(token, False, ctypes.byref(tp),
                                           0, None, None)
            if dlls.last_error() == ERROR_NOT_ALL_ASSIGNED:
                raise PowerError(
                    "Windows did not grant the shutdown privilege "
                    "(check system policies).", ERROR_NOT_ALL_ASSIGNED)
        finally:
            kernel32.CloseHandle(token)

    # Power operations ---------------------------------------------------------

    def suspend(self) -> None:
        dlls = self._ensure()
        # Hibernate=False -> plain sleep, never hibernation.
        if not dlls.powrprof.SetSuspendState(False, False, False):
            raise PowerError("Windows refused the sleep request.",
                             dlls.last_error())

    def initiate_shutdown(self, message: str, timeout: int) -> None:
        dlls = self._ensure()
        self._acquire_shutdown_privilege(dlls)
        # bForceAppsClosed=False: applications are asked to close normally.
        if not dlls.advapi32.InitiateSystemShutdownW(
                None, message, timeout, False, False):
            raise PowerError("Windows refused the shutdown request.",
                             dlls.last_error())

    def abort_shutdown(self) -> None:
        dlls = self._ensure()
        self._acquire_shutdown_privilege(dlls)
        if not dlls.advapi32.AbortSystemShutdownW(None):
            raise PowerError(
                "Could not cancel the shutdown (it may have already begun).",
                dlls.last_error())


class UnsupportedPowerBackend:
    """Development fallback for non-Windows machines."""

    def suspend(self) -> None:
        raise PowerError("Power actions are only supported on Windows.")

    def initiate_shutdown(self, message: str, timeout: int) -> None:
        raise PowerError("Power actions are only supported on Windows.")

    def abort_shutdown(self) -> None:
        raise PowerError("Power actions are only supported on Windows.")


class PowerManager:
    """High-level facade used by the application.

    Tracks whether *we* initiated a native shutdown countdown so the app
    never cancels a shutdown it did not start.
    """

    def __init__(self, backend: PowerBackend | None = None):
        if backend is not None:
            self._backend = backend
        else:
            self._backend = (WindowsPowerBackend()
                             if sys.platform == "win32"
                             else UnsupportedPowerBackend())
        self._shutdown_initiated = False

    # -- sleep -----------------------------------------------------------------

    def suspend(self) -> None:
        """Enter Windows sleep (S3).  Returns after the system wakes."""
        self._backend.suspend()

    # -- shutdown ----------------------------------------------------------------

    def initiate_shutdown(self, message: str = "Time is shutting down the computer.",
                          timeout: int = SHUTDOWN_DIALOG_TIMEOUT) -> None:
        """Start a cancellable Windows shutdown countdown."""
        self._backend.initiate_shutdown(message, timeout)
        self._shutdown_initiated = True

    def cancel_system_shutdown(self) -> bool:
        """Abort the shutdown countdown - only if Time initiated it."""
        if not self._shutdown_initiated:
            return False
        try:
            self._backend.abort_shutdown()
        except PowerError:
            raise
        self._shutdown_initiated = False
        return True

    @property
    def shutdown_initiated(self) -> bool:
        return self._shutdown_initiated

    def clear_shutdown_flag(self) -> None:
        """Forget our initiated-shutdown bookkeeping (e.g. it completed)."""
        self._shutdown_initiated = False
