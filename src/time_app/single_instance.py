"""Single-instance enforcement.

On Windows a named mutex is used (the kernel releases it automatically if the
process dies, so a crashed instance can never leave a stale lock).  On other
platforms - used for development and tests - an ``fcntl`` file lock provides
the same guarantees.
"""
from __future__ import annotations

import ctypes
import sys
from pathlib import Path


class SingleInstance:
    """Guards against a second running instance.

    >>> si = SingleInstance("TimeTray.SingleInstance")
    >>> if not si.acquire():
    ...     raise SystemExit("already running")
    """

    def __init__(self, key: str, lock_dir: Path | None = None):
        self._key = key
        self._lock_dir = lock_dir
        self._handle: int | None = None        # Windows mutex handle
        self._lock_file = None                 # POSIX lock file object
        self._acquired = False

    @property
    def acquired(self) -> bool:
        return self._acquired

    def acquire(self) -> bool:
        """Try to become the single instance.  True on success."""
        if self._acquired:
            return True
        if sys.platform == "win32":
            return self._acquire_windows()
        return self._acquire_posix()

    def release(self) -> None:
        if not self._acquired:
            return
        if self._handle is not None:
            ctypes.windll.kernel32.CloseHandle(self._handle)
            self._handle = None
        if self._lock_file is not None:
            try:
                import fcntl  # noqa: PLC0415

                fcntl.flock(self._lock_file, fcntl.LOCK_UN)
            except OSError:
                pass
            path = Path(self._lock_file.name)
            self._lock_file.close()
            try:
                path.unlink()
            except OSError:
                pass
            self._lock_file = None
        self._acquired = False

    # -- platform implementations --------------------------------------------

    def _acquire_windows(self) -> bool:
        ERROR_ALREADY_EXISTS = 183
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.CreateMutexW(None, False, f"Local\\{self._key}")
        if not handle:  # creation failure - treat as "cannot run"
            return False
        if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
            kernel32.CloseHandle(handle)
            return False
        self._handle = handle
        self._acquired = True
        return True

    def _acquire_posix(self) -> bool:
        import fcntl  # noqa: PLC0415

        directory = self._lock_dir or (Path.home() / ".cache")
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f".{self._key}.lock"
        fh = open(path, "w")
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return False
        self._lock_file = fh
        self._acquired = True
        return True

    # -- context manager -------------------------------------------------------

    def __enter__(self) -> "SingleInstance":
        if not self.acquire():
            raise RuntimeError(f"Another instance is already running ({self._key}).")
        return self

    def __exit__(self, *exc_info) -> None:
        self.release()
