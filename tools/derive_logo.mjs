// Derive the site's logo from Kyle's approved package, changing ONLY the seam half-width (everything else verbatim).
//
//   node tools/derive_logo.mjs            (then: python -I tools/make_favicons.py; python build.py)
//
// Reads  sources/logo/BG-Claude-final/BG-logo.svg + BG-animation.js   (Kyle's package, never edited)
// Writes sources/logo/site/BG-logo.svg + BG-animation.js              (what logo.py and make_favicons.py use)
// The static seam path is recomputed with the package's own seamPath(1) at the new half-width. As a check it first
// recomputes it at the package's half-width (9) and requires it to match the approved literal path.
//
// HALF_WIDTH: the seam's half-opening in viewBox units (central gap = 2x). Package: 9.
//   2026-12-16 Kyle: "make the waveform a little thicker" -> 11; then, seeing it on the site, "i meant the line itself" (still too thin) -> 14;
//   then, in the main session, "keep 22" (the 22-unit gap) -> 11.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const HALF_WIDTH = 11;
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const src = path.join(root, 'sources/logo/BG-Claude-final'), out = path.join(root, 'sources/logo/site');
const svg = fs.readFileSync(path.join(src, 'BG-logo.svg'), 'utf8');
const js = fs.readFileSync(path.join(src, 'BG-animation.js'), 'utf8');
const KEY = 'const width=9+Math.max';
if (js.split(KEY).length !== 2) throw new Error('BG-animation.js changed: half-width line not found once');
const withWidth = hw => js.replace(KEY, `const width=${hw}+Math.max`);
const seamPath = hw => new Function(withWidth(hw) + '\nreturn seamPath;')()(1);
const nums = d => d.match(/-?\d+(\.\d+)?/g).map(Number);
const literal = svg.match(/<path id="bg-seam" fill="black" d="([^"]+)"/)[1];

const a = nums(seamPath(9)), b = nums(literal);
const err = a.length === b.length ? Math.max(...a.map((v, i) => Math.abs(v - b[i]))) : Infinity;
if (!(err < 1e-5)) throw new Error(`package math at half-width 9 does not reproduce the approved path (max diff ${err})`);

const d = seamPath(HALF_WIDTH).replace(/-?\d+(\.\d+)?(e-?\d+)?/g, m => Number(m).toFixed(6));
fs.mkdirSync(out, {recursive: true});
fs.writeFileSync(path.join(out, 'BG-logo.svg'), svg.replace(literal, d));
fs.writeFileSync(path.join(out, 'BG-animation.js'),
  `// Derived by tools/derive_logo.mjs from sources/logo/BG-Claude-final/BG-animation.js: seam half-width ${HALF_WIDTH} (package: 9).\n` +
  withWidth(HALF_WIDTH));
console.log(`approved path reproduced at half-width 9 (max diff ${err.toExponential(1)}); wrote ${path.relative(root, out)}/ at half-width ${HALF_WIDTH}`);
