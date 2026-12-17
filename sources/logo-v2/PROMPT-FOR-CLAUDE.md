Integrate the approved Billinge Group logo into the existing website. Inspect the project and its framework, then implement and test the change in the working tree. Leave deployment to me.

Use the supplied assets directly. The SVG files are the source of truth. Preserve the exact contours, asymmetric waveform, color, spacing, timing and transparent background. Do not trace or redesign the mark.

- Replace the existing large homepage hero mark with assets/BG-animated.svg as an external img. Play it once on initial load and let it settle. Avoid remounting on scroll, hover or resize. Keep the existing group name, affiliation, layout and typography.
- In the dark navigation bar use assets/BG-white.svg, static, next to the existing wordmark. For static use on light backgrounds use assets/BG.svg. Replace existing instances only. Preserve the rest of the site's branding.
- For the hero, use a picture element with a source for (prefers-reduced-motion: reduce) pointing at BG.svg before the animated img. Preserve the current display width with height auto and intrinsic width 648 and height 316. Use empty alt text beside a visible group name. Give a standalone logo link an accessible name.
- Serve the SVG files unchanged as image/svg+xml from the public directory. Keep them out of any optimizer that strips animate, style, or path data. Enable Brotli or gzip where the project supports it. The GIF is for review only.
- Check desktop and mobile in a real browser. Reload and verify one smooth upward sweep, fixed corners, no clipping, no layout shift, and a stationary final frame after 1.5 seconds. Compare with BG.svg. Test reduced motion and the dark header. Run the project’s build and relevant tests. Report changed files and anything you could not verify.

If you need to regenerate, run python build.py with Python 3 and NumPy in the extracted folder. It writes all three SVGs. Optional python build.py --preview also needs Pillow and Inkscape. Read preview.html for a minimal integration example.

Geometry and motion to preserve

The 648 × 316 viewBox contains two 316 × 316 base shapes separated by 16 units on center x=324. All eight exterior corner arcs have radius 52. Keep the letter counters, G opening and traveling seam. The seam is intentionally asymmetric. The waveform reaches its largest final peak at y=158. The rounded corners stay fixed. The staggered peaks move upward and taper near the ends. The generator samples 76 poses over 1.5 seconds. For normalized time t, the remaining travel is 760 × [0.58(1−t)³ + 0.42(1−(8t−t⁸)/7)]. The last pose matches the static asset. No additional easing, opacity effects or looping.
