"""Regenerate the group logo SVGs (BG.svg, BG-white.svg, BG-animated.svg).

    python make_logo.py            # writes the three SVGs next to this file
    python make_logo.py --check    # writes nothing; says whether the SVGs here match what this script makes

Needs only NumPy. After changing the logo, run `python tools/make_favicons.py` (needs Pillow) from the repo root to
redraw content/images/icons/.

The logo is two rounded blocks, "B" and "G", split by a wavy seam. The seam is a trace drawn by a round pen of
half-width SEAM_HALF_WIDTH following a smooth curve through the control points WAVE. The animation (Home page) slides
the trace up past the seam over DURATION, in FRAMES + 1 poses; the last pose is the still logo (BG.svg).
Every number below is part of the approved design: change one and the SVGs (and their sha256 in README.md) change.
"""
from pathlib import Path

import numpy as np

# ---- Tuning knobs ------------------------------------------------------------------------------------------------
# Control points of the seam wave: (position along the trace, sideways offset). Points with position < 0 sweep past
# during the animation; the window from about 0 to 316 is what the still logo shows (the big peak at 126..205).
# The run-up carries three "echoes" of that final peak (troughs at -655, -430, -215).
WAVE = [[-830, 21], [-801, -38], [-777, 18], [-749, -26], [-725, 25], [-687, 26], [-655, -62], [-608, 0],
        [-594, -40], [-566, 26], [-541, -29], [-516, 20], [-493, -49], [-462, 30], [-430, -56], [-383, 0],
        [-364, 23], [-332, -55], [-300, 25], [-277, -18], [-247, 22], [-215, -66], [-168, 0], [-141, 16],
        [-108, -54], [-77, 23], [-55, -32], [-32, 24], [-8, -41], [15, 22], [33, -18], [53, 0], [72, -16],
        [86, 19], [104, -30], [126, 30], [158, -68], [205, 0], [400, 0]]
TRAVEL = 760              # how far (in logo units) the trace slides up during the animation
FRAMES = 75               # animation steps (FRAMES + 1 poses, the last one = the still logo)
DURATION = "1.5s"         # animation length (SMIL, plays once and freezes on the last pose)
WAVE_FADE = 45            # the moving wave fades out over this many units before the corner zone (52 in from
                          # top and bottom); 20 until 2026-12-17, Kyle picked 45. Does not change the still logo.
SEAM_HALF_WIDTH = 8       # half-thickness of the seam (the gap between B and G is twice this)
SEAM_X = 324              # horizontal centre of the seam (the logo is 648 x 316)
NAVY = "#061b33"          # logo colour; BG-white.svg uses white
# -------------------------------------------------------------------------------------------------------------------

HERE = Path(__file__).resolve().parent
P = np.array(WAVE)


def signal(y):
    """Sideways offset of the wave at positions y: half-cosine steps between neighbouring control points."""
    i = np.searchsorted(P[:, 0], y) - 1
    a, b = P[i].T
    c, d = P[i + 1].T
    return b + (d - b) * (.5 - .5 * np.cos(np.pi * (y - a) / (c - a)))


def ease(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)


def path(t):
    """SVG path data for both blocks at animation time t (0 = start, 1 = end = the still logo)."""
    h = TRAVEL * (0.58 * (1 - t) ** 3 + 0.42 * (1 - (8 * t - t ** 8) / 7))     # how far the wave still has to travel
    y = np.arange(0, 316.1, .25)
    e = np.minimum(y, 316 - y)
    w = ease((e - 52) / WAVE_FADE)                                     # the wave fades out near the rounded corners
    q = y - h
    x = SEAM_X + w * signal(q) + (ease((e - 21) / 51) - w) * np.where(y >= 53, signal(y), 0)
    Y = np.arange(0, 317, 2)
    a = np.arange(-4 * SEAM_HALF_WIDTH, 4 * SEAM_HALF_WIDTH + 1)
    z = x[np.clip(Y[:, None] * 4 + a, 0, len(x) - 1)]
    r = np.sqrt(SEAM_HALF_WIDTH * SEAM_HALF_WIDTH - (a / 4) ** 2)  # round pen
    edges = []

    def seam(v, side):
        v = np.convolve(np.pad(v, (2, 2), mode='edge'), [.04, .18, .56, .18, .04], 'valid')[26:133].round(1)
        if side == 1:
            v = v[::-1]
        v[0] = v[-1] = SEAM_X + SEAM_HALF_WIDTH * side
        edges.append(v)
        # Shape-preserving cubic Hermite tangents, vertical at the arc joins
        slopes = np.diff(v)
        m = np.zeros(len(v))
        for j, (a, b) in enumerate(zip(slopes, slopes[1:]), 1):
            if a * b > 0:
                m[j] = 2 * a * b / (a + b)
        step = -side * 2
        ys = (52 if side == -1 else 264) + step * np.arange(len(v))
        return 'C' + ' '.join(f'{v[j] + m[j] / 3:.2f} {ys[j] + step / 3:.3f} {v[j + 1] - m[j + 1] / 3:.2f} '
                              f'{ys[j] + 2 * step / 3:.3f} {v[j + 1]:.1f} {ys[j + 1]}' for j in range(len(slopes)))

    left = seam((z - r).min(1), -1)
    right = seam((z + r).max(1), 1)
    assert min(edges[1][::-1] - edges[0]) > 15.8, "seam too thin somewhere"
    assert min(edges[0]) > 226 and max(edges[1]) < 401, "wave runs into the letters"
    return ('M52 0H264A52 52 0 0 1 316 52' + left +
            'A52 52 0 0 1 264 316H52A52 52 0 0 1 0 264V52A52 52 0 0 1 52 0Z '
            'M103 64H194a32 32 0 0 1 0 64H103Z M103 188H194a32 32 0 0 1 0 64H103Z '
            'M384 0H596A52 52 0 0 1 648 52V115H562a86 86 0 1 0 7 72H470q-7 0-7-7v-42q0-7 7-7H648V264A52 52 0 0 1 596 316'
            'H384A52 52 0 0 1 332 264' + right + 'A52 52 0 0 1 384 0Z')


def build():
    """Return {filename: svg text} for the three logo files."""
    poses = [path(i / FRAMES) for i in range(FRAMES + 1)]
    assert all(d.count('A52 52 0 0 1 ') == 8 for d in poses)
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" fill="{NAVY}" viewBox="0 0 648 316">'
            '<title>Billinge Group</title>')
    still = head + '<path fill-rule="evenodd" d="' + poses[-1] + '"/></svg>'
    animated = (head + '<style>@media(prefers-reduced-motion:reduce){#run{display:none}#rest{display:inline}}</style>'
                '<path id="rest" display="none" fill-rule="evenodd" d="' + poses[-1] + '"/>'
                '<path id="run" fill-rule="evenodd" d="' + poses[-1] + '">'
                f'<animate attributeName="d" dur="{DURATION}" fill="freeze" values="' + ';'.join(poses) + '"/>'
                '</path></svg>')
    return {'BG.svg': still, 'BG-white.svg': still.replace(NAVY, '#ffffff'), 'BG-animated.svg': animated}


if __name__ == '__main__':
    import sys
    bad = 0
    for name, text in build().items():
        if '--check' in sys.argv:
            same = (HERE / name).exists() and (HERE / name).read_text(encoding='utf-8') == text
            print(name, 'identical' if same else 'DIFFERS')
            bad += not same
        else:
            (HERE / name).write_bytes(text.encode())
            print('wrote', name)
    sys.exit(bad)
