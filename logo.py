"""The Billinge Group logo: Kyle's hand-approved BG monogram with a pair-distribution-function seam (2026-12-16).

Source of truth: sources/logo/BG-Claude-final/ (read its PROMPT-FOR-CLAUDE.md and README.md; never edit those files).
The site uses sources/logo/site/, derived from it by tools/derive_logo.mjs with ONE change, a thicker seam
(half-width 14, not 9; Kyle 2026-12-16 asked twice for a thicker line):
  BG-logo.svg       the approved static vector with the seam path recomputed by the package's own math
  BG-animation.js   the 1 s seam motion (waveform equations + playBG); inlined verbatim on the home page
The earlier generated logo (fcc G(r) cut by this module) is in archive/2026-12-16_generated-logo/.

build.py calls:
  hero_svg()    home page <!-- logo -->: the approved SVG inline + BG-animation.js; plays once on load, ends on the
                literal approved path, no motion with prefers-reduced-motion, final logo without JavaScript
  static_svg()  site/images/bg-logo.svg, the header mark (an <img>, so its IDs cannot clash with the hero's)
  check()       one build-log line; fails the build if the approved files changed shape
Only one inline instance per page: BG-animation.js finds the seam by its id (#bg-seam) and the mask by #bg-cutouts.
Favicons (site/images/icons/) come from tools/make_favicons.py; rerun it if BG-logo.svg changes.

Where the motion is configured (BG-animation.js; change the seam width with HALF_WIDTH in tools/derive_logo.mjs):
  duration 1 s       playBG(): t = (now - start) / 1000
  seam half-width    seamPoint(): width = 14 + corner relief (central opening 28 viewBox units; package 9 / 18)
  final phase        waveform(): z = mod(u - .056635 - 2.4*(1 - e), 1)   (puts the main peak at y = 215)
"""
import re
from pathlib import Path

PKG = Path(__file__).resolve().parent / "sources/logo/site"  # derived from BG-Claude-final
SVG = (PKG / "BG-logo.svg").read_text(encoding="utf-8").strip()
JS = (PKG / "BG-animation.js").read_text(encoding="utf-8").strip()
FINAL_PATH = re.search(r'<path id="bg-seam" fill="black" d="([^"]+)"', SVG).group(1)


def static_svg():
    return SVG + "\n"


def check():
    assert 'viewBox="0 0 760 440"' in SVG and SVG.count('id="bg-seam"') == 1 and "#06172c" in SVG
    hw = re.search(r"const width=([\d.]+)\+Math\.max", JS)  # half-width, set by tools/derive_logo.mjs HALF_WIDTH
    assert "/1000" in JS and hw and ".056635" in JS
    return f"logo: BG-logo.svg (seam path {len(FINAL_PATH):,} chars) + BG-animation.js, 1 s once, seam half-width {hw.group(1)}, from sources/logo/{PKG.name}/"


def hero_svg():
    svg = SVG.replace('<svg xmlns="http://www.w3.org/2000/svg" ', '<svg xmlns="http://www.w3.org/2000/svg" class="bg-logo" id="bg-logo" ', 1)
    svg = svg.replace(">BG monogram with centered PDF-like seam</title>", ">Billinge Group logo</title>", 1)
    assert FINAL_PATH in svg and 'id="bg-logo"' in svg
    return (svg + "\n<script>/* BG-animation.js from sources/logo/site (logo.py), verbatim; runs once, right after the SVG */\n"
            "(function () {\n" + JS + "\nplayBG(document.getElementById(\"bg-logo\"));\n})();\n</script>")


if __name__ == "__main__":
    print(check())
