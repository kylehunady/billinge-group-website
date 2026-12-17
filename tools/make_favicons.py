"""Favicons from the site logo (sources/logo/site/BG-logo.svg, see tools/derive_logo.mjs); rerun if that SVG changes.

    python -I tools/make_favicons.py

Writes content/images/icons/ (build.py copies it to site/images/icons/; template.html links them):
  favicon.svg           the approved SVG with only its viewBox squared around the letters (design untouched)
  favicon-32.png        32 px, transparent, for browsers without SVG favicons
  apple-touch-icon.png  180 px on white (iOS paints transparency black), letters with a margin
PNGs: Pillow draws the SVG's own rectangles, ellipse and seam polygon at 8x and scales down (no SVG renderer needed).
"""
import re
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SVG = (ROOT / "sources/logo/site/BG-logo.svg").read_text(encoding="utf-8").strip()
OUT = ROOT / "content/images/icons"
NAVY = (0x06, 0x17, 0x2C)     # #06172c, the logo ink
# letters span x 80-680, y 65-365 of the 760 x 440 viewBox, centred on (380, 215)
TIGHT = "70 -95 620 620"      # favicon: letters nearly edge to edge
LOOSE = "0 -165 760 760"      # touch icon: the original 760 width, centred, with room around the letters


def square(viewbox):
    assert SVG.count('viewBox="0 0 760 440"') == 1
    return SVG.replace('viewBox="0 0 760 440"', f'viewBox="{viewbox}"', 1)


def render(viewbox, px, background, dest, ss=8):
    """Rasterise the SVG's mask (white field, black counters, white G bar, black seam) inside its rounded rectangle."""
    vx, vy, side = (float(v) for v in viewbox.split()[:3])
    k = px * ss / side                    # pixels per unit, in the group's own units (before its x-scale .9375)
    x0 = (vx - 23.75) / 0.9375            # left edge of the view in those units
    W, H = round(side / 0.9375 * k), px * ss

    def box(x, y, w, h):
        return [((x - x0) * k, (y - vy) * k), ((x + w - x0) * k, (y + h - vy) * k)]

    mask = Image.new("L", (W, H), 0)
    m = ImageDraw.Draw(mask)
    defs = SVG.split("<mask", 1)[1].split("</mask>", 1)[0]
    for tag, a in re.findall(r"<(rect|ellipse|path)([^>]*)/>", defs):
        at = dict(re.findall(r'(\w+)="([^"]*)"', a))
        fill = 255 if at.get("fill") == "white" else 0
        if tag == "rect":
            x, y, w, h = (float(at.get(n, 0)) for n in ("x", "y", "width", "height"))
            m.rounded_rectangle(box(x, y, w, h), radius=float(at.get("rx", 0)) * k, fill=fill)
        elif tag == "ellipse":
            cx, cy, rx, ry = (float(at[n]) for n in ("cx", "cy", "rx", "ry"))
            m.ellipse(box(cx - rx, cy - ry, 2 * rx, 2 * ry), fill=fill)
        else:  # the seam: the end point of every cubic segment (0.35 units apart) is close enough for an icon
            pts = [tuple(float(v) for v in re.findall(r"-?[0-9.]+", seg)[-2:]) for seg in re.findall(r"[MLC][^MLCZ]+", at["d"])]
            m.polygon([((x - x0) * k, (y - vy) * k) for x, y in pts], fill=fill)
    body = Image.new("L", (W, H), 0)
    ImageDraw.Draw(body).rounded_rectangle(box(60, 65, 640, 300), radius=65 * k, fill=255)
    alpha = Image.composite(mask, body, body)          # mask, but only inside the outer rounded rectangle
    alpha = alpha.resize((px, px), Image.LANCZOS)      # undoes the supersampling and applies the x-scale together
    ink = Image.new("RGBA", (px, px), NAVY + (0,))
    ink.putalpha(alpha)
    out = Image.new("RGBA", (px, px), background)
    out.alpha_composite(ink)
    out.save(dest, optimize=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "favicon.svg").write_text(square(TIGHT) + "\n", encoding="utf-8")
    render(TIGHT, 32, (255, 255, 255, 0), OUT / "favicon-32.png")
    render(LOOSE, 180, (255, 255, 255, 255), OUT / "apple-touch-icon.png")
    for f in sorted(OUT.iterdir()):
        print(f"{f.relative_to(ROOT)}  {f.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
