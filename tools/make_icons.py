"""Generate the Time application icon assets (PNG + ICO).

Dev-time tool only - the shipped app draws its tray icons at runtime with
QPainter (src/time_app/icons.py) and needs no Pillow.

Usage:  python tools/make_icons.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SIZE = 1024

# Palette matches the runtime tray icons (dark disc, blue ring, white glyph).
BG = (22, 32, 47, 255)          # #16202F
RING_TOP = (74, 131, 240, 255)  # #4A83F0
RING_BOTTOM = (47, 111, 237, 255)  # #2F6FED
FG = (242, 245, 250, 255)       # #F2F5FA


def draw_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def box(radius: float) -> list[int]:
        return [round(size / 2 - radius), round(size / 2 - radius),
                round(size / 2 + radius), round(size / 2 + radius)]

    ring_r = size * 0.40
    ring_w = round(size * 0.075)

    # Background disc
    pad = round(size * 0.02)
    d.ellipse([pad, pad, size - pad, size - pad], fill=BG)

    # Ring: two arcs so the top half reads slightly brighter
    ring_box = box(ring_r)
    # PIL angles: 0 deg = 3 o'clock, y grows downward.
    # Top half (270..90) lighter, bottom half darker.
    d.arc(ring_box, start=270, end=90, fill=RING_TOP, width=ring_w)
    d.arc(ring_box, start=90, end=270, fill=RING_BOTTOM, width=ring_w)

    # Clock notches at 12 / 3 / 6 / 9, punched in background color
    notch = ring_w * 0.6
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        d.line(
            [round(size / 2 + dx * (ring_r - notch)),
             round(size / 2 + dy * (ring_r - notch)),
             round(size / 2 + dx * (ring_r + notch)),
             round(size / 2 + dy * (ring_r + notch))],
            fill=BG, width=ring_w)

    # Power glyph: circle with a gap at the top + a vertical stroke
    glyph_r = size * 0.215
    gw = round(size * 0.075)
    # Gap centered at 12 o'clock (270 deg), ~60 deg wide.
    d.arc(box(glyph_r), start=300, end=240, fill=FG, width=gw)
    d.line([round(size / 2), round(size / 2 + glyph_r * 0.85),
            round(size / 2), round(size / 2 - glyph_r * 1.35)],
           fill=FG, width=gw)

    return img


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    master = draw_icon(SIZE)
    master.save(ASSETS / "icon.png")
    master.save(
        ASSETS / "icon.ico",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
               (128, 128), (256, 256)],
    )
    print(f"Wrote {ASSETS / 'icon.png'} and {ASSETS / 'icon.ico'}")


if __name__ == "__main__":
    main()
