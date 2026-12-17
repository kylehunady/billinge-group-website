"""The Billinge Group logo, version 2 (Kyle 2026-12-16): three SVGs used as external images, copied UNCHANGED.

Kyle's package and binding brief: sources/logo-v2/ (PROMPT-FOR-CLAUDE.md; unpacked/assets/ are the originals, unpacked/
build.py their generator). Their byte-identical copies live in content/images/brand/ (build.py copies content/images/ to
site/images/ as is; no optimizer touches them, so the <animate>, <style> and path data survive):
  BG.svg           static navy mark, for light backgrounds (and the reduced-motion hero)
  BG-white.svg     static white mark, for the dark header (template.html; no CSS filter needed)
  BG-animated.svg  self-animating: one upward sweep of the seam, 1.5 s, SMIL <animate fill="freeze">, no script; it
                   shows its last pose (= BG.svg) by itself under prefers-reduced-motion
To update: copy the new assets into content/images/brand/ unchanged, then python -I tools/make_favicons.py.
The motion and geometry are set in the generator, not here (sources/logo-v2/unpacked/build.py: 76 poses over 1.5 s).
Logo v1 (inline SVG + BG-animation.js) is in archive/2026-12-16_logo-v1/.

build.py calls hero_html() for <!-- logo --> on the home page and check() for the build log.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BRAND = ROOT / "content/images/brand"
ORIGINALS = ROOT / "sources/logo-v2/unpacked/assets"  # not in git; checked only where present


def hero_html():
    """Brief: <picture>, reduced-motion source -> BG.svg, then the animated img; 648 x 316 intrinsic, empty alt
    (the group name is the visible h1 beside it). Width comes from style.css (.bg-logo), height auto."""
    return ('<picture class="bg-logo"><source media="(prefers-reduced-motion: reduce)" srcset="@/images/brand/BG.svg">'
            '<img src="@/images/brand/BG-animated.svg" width="648" height="316" alt=""></picture>')


def check():
    names = ("BG.svg", "BG-white.svg", "BG-animated.svg")
    for n in names:
        assert (BRAND / n).exists(), f"missing content/images/brand/{n}"
        if (ORIGINALS / n).exists():
            assert (BRAND / n).read_bytes() == (ORIGINALS / n).read_bytes(), f"content/images/brand/{n} differs from Kyle's original"
    anim = (BRAND / "BG-animated.svg").read_text(encoding="utf-8")
    assert 'dur="1.5s"' in anim and 'fill="freeze"' in anim and "repeatCount" not in anim
    same = "identical to sources/logo-v2" if all((ORIGINALS / n).exists() for n in names) else "originals not on this machine"
    return f"logo: v2, images/brand/ BG.svg + BG-white.svg + BG-animated.svg (1.5 s, once; {same})"


if __name__ == "__main__":
    print(check())
