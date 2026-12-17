# Final BG logo handoff

Start by giving Claude PROMPT-FOR-CLAUDE.md and the rest of this folder. This package supersedes earlier BG kits.

Files:
- BG-logo.svg — approved static vector, transparent, no raster content or fonts.
- BG-logo.png — static visual reference on white.
- BG-preview.html — self-contained playable vector animation; open in a browser and press Replay.
- BG-animation.js — dependency-free waveform and animation source.
- rebuild-svg.mjs — optional dependency-free Node generator; run `node rebuild-svg.mjs` to write BG-rebuilt.svg using the waveform equations.
- PROMPT-FOR-CLAUDE.md — implementation request and design constraints.

## Exact geometry

The SVG viewBox is 0 0 760 440. The untransformed outer rectangle is x=60, y=65, width=640, height=300, rx=65. It is displayed inside `translate(23.75 0) scale(.9375 1)`, producing an overall nominal 600 × 300 footprint, centered at x=380. Both nominal letter halves share the same size and outer rounding. The shared waveform changes their local facing contours; the shapes are not typographic glyphs. Letter holes are explicitly encoded in the SVG mask.

For each y, u=(y−65)/300, dist=max(0,min(y−65,365−y)).
Half-gap w=9+max(0,55−sqrt(max(0,65²−max(0,65−dist)²))).
Center x=380+waveform(u,t) × min(1,dist/45).
The two edges are x−w and x+w. The 65-unit circular corner relief retains rounded inner corners; the 10-unit overlap brings the letters together. The central horizontal gap is 18 units (16.875 after scaling); this is horizontal separation, not constant perpendicular stroke width.

## Waveform and playback

Time t is seconds, clamped to [0,1]. Easing e=1−(1−t)³. Moving coordinate z=mod(u−0.056635−2.4(1−e),1). The phase puts the largest final bend at u=0.5, y=215.

Base profile:
15 exp(−((z−.27)/.064)²) − 40 exp(−((z−.44)/.076)²) + 25 exp(−((z−.60)/.065)²) − 17 exp(−((z−.74)/.055)²) + 5 sin(19z).

Additional unequal peaks fill quiet stretches during motion; their exact formula is in BG-animation.js. The additional contribution fades with (1−e). Overall amplitude is (1.5−.4e). A stationary smoothstep envelope tapers the signal at the ends: a=clamp(min(u,1−u)/.24,0,1); envelope=a²(3−2a). All of this matches the approved motion model. This is a stylized PDF-inspired signal, not measured scientific data.

The mask uses smooth cubic interpolation through 901 points per edge. SVG remains resolution-independent; the contour approximation has no raster pixel limit. At 1000 ms playback restores the exact literal path from BG-logo.svg, guaranteeing the final appearance matches the approved vector.

The SVG is script-free and can be used with an img element for static display. For animation, inline it and call playBG() after the DOM is ready. Browser animation respects reduced-motion settings. No network, fonts, or third-party libraries are required.
