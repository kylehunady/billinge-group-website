Please implement this supplied BG logo and its page-load animation on the website. Treat BG-logo.svg as the approved final design; preserve it exactly rather than redesigning or tracing the PNG.

Open BG-preview.html to see the intended one-second motion. BG-animation.js supplies all equations and the playback implementation. Use inline SVG so the mask path can be animated. Play once on page load, ease to a stop, and hold the exact final SVG indefinitely. Do not loop. For reduced motion, show the final SVG immediately.

Preserve these specific design decisions:
- B and G have equal nominal base dimensions and matching rounded outer contours. Keep the existing compact spacing and the rounded corners where the letters meet, at both top and bottom. Do not flatten those inner corners or replace the lettering with a font.
- The white/transparent seam is a stylized atomic pair distribution function G(r), oriented vertically. Keep its irregular peak heights, widths, and spacing. Do not replace it with a regular sine wave, equal-height peaks, or new random noise.
- The main peak in the final frame is centered vertically in the B (y=215 before the horizontal transform). Strongest bends are near the middle, fading to nearly flat ends so the letters retain their shapes.
- Use the latest thicker seam: its central horizontal opening is 18 viewBox units before the horizontal transform. The half-width is 9, plus the supplied circular corner relief. Do not use the older thinner seam from previous versions.
- Preserve navy #06172c and transparent cutouts. Keep the existing viewBox, group transform, masks, and letter openings. Use CSS sizing for responsive scaling.

Use the supplied math directly. Do not change the travel distance, taper, irregularity, amplitude schedule, phase, or easing unless I ask. At completion, restore the literal approved static path (the supplied playback code already does this). Namespace SVG IDs if multiple logo instances appear on a page. Keep all motion inside the seam; the letter openings and outside silhouette remain stationary.

The PNG is only a visual reference. The SVG is authoritative. Return the integrated implementation and briefly explain where the one-second duration, seam thickness, and final phase are configured. Do not introduce animation libraries or dependencies for this effect.
