# Nickel G(r) used for the logo's wavy gap

- `ni.gr`: measured pair distribution function of nickel powder, neutron, Qmax 27 /Å, r = 0.01–100 Å
  (NPDF at Los Alamos, run npdf_03315, 300 K; header in the file). The standard example data set of the group's own
  DiffPy software.
- Source: https://raw.githubusercontent.com/diffpy/diffpy.srfit/main/docs/examples/data/ni-q27r100-neutron.gr
  (repository `diffpy/diffpy.srfit`, BSD 3-Clause licence). Fetched 2026-12-16.
- sha256 `7393491dbecae2d2853e1cd75150075091dbfbd4a43be9fe2c81cf5068226dec`
- Read by `logo.py` at build time: a window of G(r) is the white gap between B and G, and on the home page the trace
  slides through the gap and slows to a stop on that window.
