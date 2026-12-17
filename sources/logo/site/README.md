# Site version of the BG logo (derived, do not hand-edit)

Written by `node tools/derive_logo.mjs` from Kyle's approved package `../BG-Claude-final/` (left untouched).
Only change: the seam half-width (`HALF_WIDTH` in that script; package 9, now 14 after Kyle on 2026-12-16 (11, then thicker again):
"make the waveform a little thicker"). The static seam path is recomputed with the package's own `seamPath(1)`;
the script first checks that the same math at half-width 9 reproduces the approved path.
`logo.py` (site build) and `tools/make_favicons.py` read these two files.
