"""Time — system tray power scheduler. Entry point.

Run from source:  python src/time_app/main.py        (or -m time_app.main)
Frozen by PyInstaller into a windowless Time.exe.
"""
from __future__ import annotations

import sys
from pathlib import Path

_SINGLE_INSTANCE_KEY = "TimeTray.SingleInstance"
_LOCAL_SERVER_NAME = "TimeTray.SingleInstance"


def _signal_existing_instance() -> bool:
    """If another Time is running, ask it to surface and return True."""
    try:
        from PySide6.QtNetwork import QLocalSocket
    except ImportError:  # pragma: no cover - PySide6 always provides it
        return False
    socket = QLocalSocket()
    socket.connectToServer(_LOCAL_SERVER_NAME)
    if not socket.waitForConnected(300):
        return False
    socket.write(b"raise\n")
    socket.flush()
    socket.waitForBytesWritten(300)
    socket.disconnectFromServer()
    return True


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    if "--hidden" in argv:
        argv.remove("--hidden")

    if _signal_existing_instance():
        return 0  # bring the existing instance up instead of starting twice

    from time_app.single_instance import SingleInstance

    lock = SingleInstance(_SINGLE_INSTANCE_KEY)
    if not lock.acquire():
        return 0

    from time_app.application import TimeApp

    app = TimeApp(argv)
    try:
        return app.exec()
    finally:
        lock.release()


if __name__ == "__main__":
    if __package__ in (None, "") and not getattr(sys, "frozen", False):
        # Allow running as a plain script: python src/time_app/main.py
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.exit(main())
