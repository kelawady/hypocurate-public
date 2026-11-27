# Stage A, A9: diagnosis of three test-paper failures (separate from the test numbers)

Version 2026-11-27 v1. The owner accepted the A9 results as measured and asked for a diagnosis only, reported apart
from the test numbers: no fix, no re-read, no change to the frozen figure tool or the frozen text-only reader. Every
fix named here is on the Stage B list (items 14-16 of `docs/sprint2/post_pilot_list.md`) as a version 2, and its
results are never mixed with the Stage A test numbers. This diagnosis used only saved outputs and saved images (the
crops, the numbered-mark files and the saved readings); no model was called.

## 1. Paper 25, Fig. 8: ten values wrong. Cause: calibration (a cut-off right axis), read on the wrong axis

The figure shows spall strength (black, left axis, GPa) and reacceleration (red, right axis, 10⁹ m s⁻²) against
peak stress σH, for two sample types; arrows point each series to its axis. The locator's box for the figure ended
before the right-hand axis, so the crop has no right axis to calibrate. `plots.read_plot` places a series the Figure
Reader puts on the right axis on that axis only when a right axis was fitted, and otherwise on the left axis. So the
four red series' markers were read on the left (σsp, GPa) scale, and the left axis's title mapped them to spall
strength.

- **Reading:** correct. Each black marker's spall strength is within 0.04 GPa of the paper's stated value (7 values).
- **Matching:** correct. Each marker was matched by its x value (σH) to the right shot; the ten wrong values sit on
  the right records.
- **Calibration and field mapping:** wrong. The ten red markers are reaccelerations read as spall strength on the
  wrong axis (values 0.14-1.65 against stated spall strengths of 2.13-2.40 GPa).

Version 2 fix (Stage B item 16): a series on a right-hand axis that was not calibrated is not read (or the crop is
widened to the axis), never put on the left axis.

## 2. The five failed figures: the axis fit's missing refusal

Paper 10 Fig. 4, Paper 25 Figs. 2c, 2f and 2i, and Paper 26 Fig. 10 (all data plots) ended with "TypeError: expected
1D vector for x". `pixels.fit_axis` looks for the pair of labels the other labels agree with. When every label of an
axis snapped to the same pixel position, no pair has two different positions, the best set stays `None`, and indexing
with `None` turns the positions into a two-dimensional array that `numpy.polyfit` rejects. Reproduced exactly with
three labels at one position. In three of the five figures the x axis had only 1 to 3 tick candidates (Paper 10 Fig. 4
and Paper 26 Fig. 10: one each), so several labels snapping to one candidate fits. Which axis failed in each figure is
UNVERIFIED: the Figure Reader's tick answers were not saved with the failure.

Version 2 fix (Stage B item 16): `fit_axis` refuses such an axis, so the figure ends as "no calibration", not as an
error.

## 3. Papers 1 and 2: the densities. Cause: the papers print the unit "kg/m3"

The text reader did not misread a unit. Both papers print their density with the unit "kg/m3" and a value of grams per
cubic centimetre size: Paper 1 "10.472 ± 0.005 kg/m3" (27 records), Paper 2 "8.904 (0.005) kg/m3" (19 records). The
reader quoted the text as printed, the quote was found in the paper's text layer (the ± sign comes through as "6" or
"(" in the font), and code converted the printed unit literally (kg/m³ to g/cm³, divided by 1,000), giving 0.0105 and
0.0089 g/cm³. Checked in the text layer, not on the page image. These are the paper's errors, carried faithfully; a
plausible range for density in the profile (Stage B item 14) would flag both values. Where they went: the formula pass
used them for the elastic moduli from the sound speeds (Paper 1 twice, Paper 2 once), but the only value it added to
the records was Poisson's ratio, which does not depend on density (27 records of Paper 1); spall strength and strain
rate, the test's variables, are not affected. In the figure pass they enter only the plain-formula values kept apart
from the test ("figure_plain_formula"), where they make every spall strength on those papers about 1,000 times too
small.
