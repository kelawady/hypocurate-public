"""The figure tool (Stage A, A9; owner, 2026-11-27). Code measures; the Figure Reader interprets; the overlay check can
only veto (CLAUDE.md rule 2).

- `pixels.py`: the measuring code, on image arrays only (numpy, scipy): the plot frame, the axis calibration from
  tick positions, the tint model that gives each pixel to a curve colour, linking pixels into tracks by continuity,
  dash styles, and reading a curve at an x. Re-written from the owner's reference extractor (CS329Z HW2,
  `figure-reading-reference/solve.sh`), whose methods it follows; the thresholds are its, tuned on four synthetic
  charts, and are stated where they are used.
- `figure_worker.py`: the input and output of images (pymupdf to render a figure's crop, Pillow to load and draw), run
  in the parse environment like the PDF worker, never imported by the package.
"""
