# scripts/make_icon.py
"""Draws assets/lowass.ico (Copper colours): a rounded dark square with a copper microphone and sound waves."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

PAPER, SURFACE, ACCENT, LIGHT = "#202323", "#303635", "#e7ac80", "#f1d6b4"
SIZES = [16, 24, 32, 48, 64, 128, 256]


def draw(size: int = 512) -> Image.Image:
    s = size / 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=int(110 * s), fill=PAPER)
    d.rounded_rectangle((int(18 * s), int(18 * s), size - 1 - int(18 * s), size - 1 - int(18 * s)), radius=int(92 * s),
                        outline=SURFACE, width=max(1, int(8 * s)))
    # microphone capsule, holder arc, stem and base
    d.rounded_rectangle((int(196 * s), int(88 * s), int(316 * s), int(278 * s)), radius=int(60 * s), fill=ACCENT)
    d.arc((int(146 * s), int(150 * s), int(366 * s), int(350 * s)), 0, 180, fill=LIGHT, width=max(2, int(18 * s)))
    d.rectangle((int(247 * s), int(350 * s), int(265 * s), int(402 * s)), fill=LIGHT)
    d.rounded_rectangle((int(190 * s), int(398 * s), int(322 * s), int(418 * s)), radius=int(10 * s), fill=LIGHT)
    # sound waves: arcs around the capsule centre on both sides
    cx, cy = 256, 183
    for k, r in enumerate((150, 190)):
        w = max(2, int((16 - 4 * k) * s))
        box = tuple(int(v * s) for v in (cx - r, cy - r, cx + r, cy + r))
        d.arc(box, -30, 30, fill=ACCENT, width=w)
        d.arc(box, 150, 210, fill=ACCENT, width=w)
    return img


def main() -> int:
    out = Path(__file__).resolve().parent.parent / "assets"
    out.mkdir(exist_ok=True)
    big = draw(512)
    big.save(out / "lowass.png")
    big.save(out / "lowass.ico", sizes=[(n, n) for n in SIZES])
    print(out / "lowass.ico")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
