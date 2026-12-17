"""Draw the Home banner: a measured nickel PDF, G(r), as a row of dots on navy.

Data: content/data/Ni.gr, the measured Ni PDF from the group's own DiffPy-CMI tutorial
(github.com/diffpy/diffpy.cmi, docs/examples/pdf/ch03NiModelling/data/Ni.gr, BSD-3; see content/data/README.md).
Measured data are drawn as dots, never a smoothed line. The tagline itself is HTML text on the page,
filled from the database (groups.yml mission_statement), so it is not in this picture.

    python tools/make_banner.py      -> content/images/banner/pdf-ni.svg
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "content" / "data" / "Ni.gr"
OUT = ROOT / "content" / "images" / "banner" / "pdf-ni.svg"

W, H = 2400, 220          # viewBox; shown with "slice", so a full-width band keeps the middle in view
R0, R1 = 1.6, 30.0        # r range in angstrom
STEP = 0.035              # one dot per STEP angstrom


def main():
    pts = []
    for line in SRC.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        try:
            r, g = float(parts[0]), float(parts[1])
        except ValueError:
            continue                  # header lines
        if R0 <= r <= R1:
            pts.append((r, g))
    keep, nxt = [], R0
    for r, g in pts:
        if r >= nxt:
            keep.append((r, g))
            nxt = r + STEP
    gmax = max(abs(g) for _, g in keep)
    dots = []
    for r, g in keep:
        x = (r - R0) / (R1 - R0) * W
        y = H * 0.55 - g / gmax * H * 0.42
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.1"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">'
           f'<rect width="{W}" height="{H}" fill="#13294b"/>'
           f'<line x1="0" x2="{W}" y1="{H * 0.55:.1f}" y2="{H * 0.55:.1f}" stroke="#8EC5EA" stroke-opacity=".18" stroke-width="1"/>'
           f'<g fill="#8EC5EA" fill-opacity=".55">{"".join(dots)}</g></svg>\n')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg, encoding="utf-8")
    print(f"wrote {OUT} ({len(keep)} dots, {OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
