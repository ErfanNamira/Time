"""Tray icon rendering.

Icons are drawn once per state with QPainter and cached - the app never
regenerates them on a timer.  Each state shares the same composition (dark
disc, state-colored ring with clock notches, power glyph) so the family is
instantly recognizable at 16 px.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QIcon, QPainter, QPen, QPixmap

from .utils import resource_path

_BG = QColor("#16202F")
_FG = QColor("#F2F5FA")

#: Ring color per visual state.
STATE_RING = {
    "idle": "#7D8FA6",
    "scheduled": "#3B82F6",
    "warning": "#F59E0B",
    "error": "#EF4444",
}

VALID_STATES = tuple(STATE_KEYS := STATE_RING.keys())


def _render_state_pixmap(state: str, size: int = 64) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing)
    try:
        c = size / 2.0
        ring_r = size * 0.400
        ring_w = size * 0.075

        # Background disc
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(_BG))
        painter.drawEllipse(QRectF(size * 0.02, size * 0.02, size * 0.96, size * 0.96))

        # State ring
        ring = QColor(STATE_RING.get(state, STATE_RING["idle"]))
        painter.setPen(QPen(ring, ring_w))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QRectF(c - ring_r, c - ring_r, 2 * ring_r, 2 * ring_r))

        # Clock notches at 12 / 3 / 6 / 9 (punched in background color)
        painter.setPen(QPen(_BG, ring_w))
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            painter.drawLine(
                int(c + dx * (ring_r - ring_w)),
                int(c + dy * (ring_r - ring_w)),
                int(c + dx * (ring_r + ring_w)),
                int(c + dy * (ring_r + ring_w)),
            )

        # Power glyph: circle with a gap at the top + a vertical stroke
        glyph_r = size * 0.215
        painter.setPen(QPen(_FG, size * 0.075))
        painter.drawArc(QRectF(c - glyph_r, c - glyph_r, 2 * glyph_r, 2 * glyph_r),
                        120 * 16, 300 * 16)
        painter.drawLine(int(c), int(c + glyph_r * 0.85),
                         int(c), int(c - glyph_r * 1.35))

        # Active marker: a dot riding the ring at 12 o'clock
        if state in ("scheduled", "warning", "error"):
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(_FG))
            dot = size * 0.055
            painter.drawEllipse(QRectF(c - dot, c - ring_r - dot, 2 * dot, 2 * dot))
    finally:
        painter.end()
    return pm


@lru_cache(maxsize=8)
def tray_icon(state: str) -> QIcon:
    """Cached QIcon for a tray state ('idle', 'scheduled', 'warning', 'error')."""
    return QIcon(_render_state_pixmap(state))


def app_icon() -> QIcon:
    """The application icon from bundled assets, with a drawn fallback."""
    for name in ("assets/icon.ico", "assets/icon.png"):
        path = resource_path(name)
        if isinstance(path, Path) and path.exists():
            icon = QIcon(str(path))
            if not icon.isNull():
                return icon
    return tray_icon("idle")  # fallback when assets are unavailable
