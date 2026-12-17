"""Favicons from the static logo (content/images/brand/BG.svg, logo v2); rerun if that SVG changes.

    python -I tools/make_favicons.py

Writes content/images/icons/ (build.py copies it to site/images/icons/; template.html links them):
  favicon.svg           BG.svg with its viewBox squared around the letters, plus a prefers-color-scheme rule: dark letters
                        on a light browser tab, white letters on a dark one (Chrome, Edge, Firefox read SVG favicons)
  favicon-32.png        32 px fallback (Safari, old browsers), which cannot switch: white letters on a navy rounded
                        square, readable on light and dark tab bars alike
  apple-touch-icon.png  180 px on white (iOS paints transparency black), letters with a margin
PNGs: the SVG's one path (M H V L C Q A Z, absolute and relative, even-odd fill) is flattened to polygons and drawn
with Pillow at 8x, then scaled down; no SVG renderer needed.
"""
import math
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SVG = (ROOT / "content/images/brand/BG.svg").read_text(encoding="utf-8").strip()
OUT = ROOT / "content/images/icons"
VIEWBOX = 'viewBox="0 0 648 316"'
INK = tuple(int(re.search(r'fill="#([0-9a-fA-F]{6})"', SVG).group(1)[i:i + 2], 16) for i in (0, 2, 4))
TIGHT = "-10 -176 668 668"     # favicon: the 648 x 316 letters nearly edge to edge, centred
LOOSE = "-56 -222 760 760"     # touch icon: room around the letters


NAVY = (0x13, 0x29, 0x4B)      # the site's navy (style.css --navy)
SCHEME = "<style>path{fill:#%02x%02x%02x}@media (prefers-color-scheme:dark){path{fill:#fff}}</style>" % INK


def square(viewbox, scheme=False):
    assert SVG.count(VIEWBOX) == 1
    out = SVG.replace(VIEWBOX, f'viewBox="{viewbox}"', 1)
    return out.replace("<path", SCHEME + "<path", 1) if scheme else out


def arc(p0, rx, ry, phi, large, sweep, p1, n=24):
    """Points along an SVG elliptical arc (endpoint form, SVG 1.1 implementation notes F.6.5)."""
    (x1, y1), (x2, y2) = p0, p1
    if rx == 0 or ry == 0:
        return [p1]
    c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    xp, yp = c * dx + s * dy, -s * dx + c * dy
    rx, ry = abs(rx), abs(ry)
    lam = xp ** 2 / rx ** 2 + yp ** 2 / ry ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = max(0.0, rx ** 2 * ry ** 2 - rx ** 2 * yp ** 2 - ry ** 2 * xp ** 2)
    k = math.sqrt(num / (rx ** 2 * yp ** 2 + ry ** 2 * xp ** 2)) * (-1 if large == sweep else 1)
    cxp, cyp = k * rx * yp / ry, -k * ry * xp / rx
    cx, cy = c * cxp - s * cyp + (x1 + x2) / 2, s * cxp + c * cyp + (y1 + y2) / 2
    ang = lambda ux, uy: math.atan2(uy, ux)
    t1 = ang((xp - cxp) / rx, (yp - cyp) / ry)
    dt = ang((-xp - cxp) / rx, (-yp - cyp) / ry) - t1
    if sweep and dt < 0:
        dt += 2 * math.pi
    elif not sweep and dt > 0:
        dt -= 2 * math.pi
    pts = []
    for i in range(1, n + 1):
        t = t1 + dt * i / n
        pts.append((cx + rx * math.cos(t) * c - ry * math.sin(t) * s, cy + rx * math.cos(t) * s + ry * math.sin(t) * c))
    return pts


def subpaths(d, n=8):
    """Flatten path data into closed polygons (one list of points per subpath)."""
    toks = re.findall(r"[MmZzLlHhVvCcQqAa]|-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?", d)
    out, cur, pos, start, i, cmd = [], [], (0.0, 0.0), (0.0, 0.0), 0, None
    size = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "Q": 4, "A": 7, "Z": 0}

    def num():
        nonlocal i
        i += 1
        return float(toks[i - 1])

    while i < len(toks):
        if toks[i].isalpha():
            cmd, i = toks[i], i + 1
        C, rel = cmd.upper(), cmd.islower()
        ox, oy = pos if rel else (0.0, 0.0)
        if C == "Z":
            if cur:
                out.append(cur)
            cur, pos = [], start
            continue
        a = [num() for _ in range(size[C])]
        if C == "M":
            if cur:
                out.append(cur)
            pos = start = (ox + a[0], oy + a[1])
            cur = [pos]
            cmd = "l" if rel else "L"            # extra pairs after M are line-tos
        elif C == "L":
            pos = (ox + a[0], oy + a[1]); cur.append(pos)
        elif C == "H":
            pos = ((pos[0] if rel else 0) + a[0], pos[1]); cur.append(pos)
        elif C == "V":
            pos = (pos[0], (pos[1] if rel else 0) + a[0]); cur.append(pos)
        elif C in "CQ":
            ctrl = [(ox + a[j], oy + a[j + 1]) for j in range(0, len(a), 2)]
            p = [pos] + ctrl
            for k in range(1, n + 1):
                t = k / n
                if C == "C":
                    cur.append(tuple((1 - t) ** 3 * p[0][j] + 3 * (1 - t) ** 2 * t * p[1][j] + 3 * (1 - t) * t * t * p[2][j] + t ** 3 * p[3][j] for j in (0, 1)))
                else:
                    cur.append(tuple((1 - t) ** 2 * p[0][j] + 2 * (1 - t) * t * p[1][j] + t * t * p[2][j] for j in (0, 1)))
            pos = ctrl[-1]
        elif C == "A":
            end = (ox + a[5], oy + a[6])
            cur += arc(pos, a[0], a[1], a[2], int(a[3]), int(a[4]), end)
            pos = end
    if cur:
        out.append(cur)
    return out


def render(viewbox, px, background, dest, ss=8, ink=INK, tile=None):
    """tile: colour of a rounded square drawn under the letters (corner 22%, the logo's own), on a transparent canvas."""
    vx, vy, side = (float(v) for v in viewbox.split()[:3])
    k, W = px * ss / side, px * ss
    alpha = Image.new("L", (W, W), 0)
    for d in re.findall(r' d="([^"]+)"', SVG):
        for poly in subpaths(d):
            layer = Image.new("L", (W, W), 0)
            ImageDraw.Draw(layer).polygon([((x - vx) * k, (y - vy) * k) for x, y in poly], fill=255)
            alpha = ImageChops.difference(alpha, layer)   # even-odd: each subpath toggles coverage
    alpha = alpha.resize((px, px), Image.LANCZOS)
    letters = Image.new("RGBA", (px, px), ink + (0,))
    letters.putalpha(alpha)
    out = Image.new("RGBA", (px, px), background)
    if tile:
        big = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        ImageDraw.Draw(big).rounded_rectangle([0, 0, W - 1, W - 1], radius=int(W * .22), fill=tile + (255,))
        out.alpha_composite(big.resize((px, px), Image.LANCZOS))
    out.alpha_composite(letters)
    out.save(dest, optimize=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "favicon.svg").write_text(square(TIGHT, scheme=True) + "\n", encoding="utf-8")
    render(LOOSE, 32, (255, 255, 255, 0), OUT / "favicon-32.png", ink=(255, 255, 255), tile=NAVY)
    render(LOOSE, 180, (255, 255, 255, 255), OUT / "apple-touch-icon.png")
    for f in sorted(OUT.iterdir()):
        print(f"{f.relative_to(ROOT)}  {f.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
