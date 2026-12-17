# Group logo (BG)

The group's approved logo package (Billinge-Group-Claude.zip, December 2026), copied here **unchanged**: do not edit
or optimize these files (the animation, `<style>` and path data must survive as they are).

| File | Use | sha256 |
|---|---|---|
| `BG.svg` | navy mark for light backgrounds; the Home logo for visitors who turn motion off | 42fb4957ae81007a52e76a4de9ec999023fdd054f5ce781092a0611e216cea1f |
| `BG-white.svg` | white mark in the header (`template.html`) | 05ee25e1277cb4a585102ae4e1bc3c1f8063f457e426991419079e2186be3a6c |
| `BG-animated.svg` | Home band (`content/home.html`): the seam sweeps up once, 1.5 s, SMIL, no script. Variant "1-echoes" (Kyle's pick, 2026-12-17): the run-up carries three echoes of the final big peak; same generator, timing, thickness and final frame (= `BG.svg`) | 69fb7aa67578f51c6152651b55d83df0bd9348fa96fb5f3e2699cbe5042ed1b3 |

`BG-animated.svg` was made by `sources/logo-v2/variants/make_variants.py` (local, not in git; runs the package generator with more big peaks in the run-up; the package original had sha256 ade7f080...).

New logo: replace the three files (same names), then run `python tools/make_favicons.py` (needs Pillow) to redraw
`content/images/icons/`.
