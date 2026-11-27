# Stage A, A9: the figure tool, freeze report (development papers only)

Version 2026-11-27 v1. For the owner's approval before the figure tool is frozen and the 22 test papers' figures are
opened. Everything here comes from the 8 development papers (3, 7, 15, 16, 18, 22, 27, 28) and the four synthetic
reference charts; no test paper's figure has been opened. Numbers are aggregates and per-figure counts; per-record
values of the human-curated table are not here (they stay under `~/hc-work`).

## 1. What was developed on

- **The four synthetic reference charts** (step 1): 320 of 320 values within 2% of the axis range (worst 1.30%).
- **Every data plot and velocity trace the locator found in the 8 development papers:** 51 figures (29 data plots,
  22 velocity traces). 38 were read; 7 could not be calibrated (fewer than two tick labels snapped on an axis) and 6
  had no frame code could find. All 51 are in the table in section 3, the unreadable ones included.
- **Scored against the papers' own stated values** (the frozen text-only reading's verified stated or calculated
  values of the same record and field), as the owner asked: **78 figure values compared** (48 plot values, 23
  measured trace pullbacks, 7 readings by eye). The trace reader was also developed on traces whose values are not
  stated (the matched-but-unstated and unmatched ones): every trace figure above, 22 in all.
- **Development rounds:** plots in three rounds; traces in six (the last two live with the overlay inspection and the
  reading by eye), each scored offline on the saved Figure Reader answers between live runs. The final numbers below
  are from one fresh run of the whole figure pass (configuration C) on the 8 papers with the committed code
  (`4dfef9d`); cost $2.83. Stage A ledger after it: $39.59 of $150.

## 2. The method, as it stands

**Calibration (plots and traces alike).** Code finds the frame (a box or an L, light-grey frames on a second try) and
every tick candidate on the edges; the Figure Reader (Opus) says which numbered candidates are ticks and the value
each carries, whether an axis is logarithmic and any multiplier; code snaps each label to a candidate (or the label's
centre) within 1.5% and fits each axis by consensus, so one misread label is outvoted.

**Data plots.** Code finds compact marker blobs and numbers them; the Figure Reader says which numbered markers
belong to which series, whether a series is the paper's own (told the paper's title and authors) and any printed
labels. A second reading at 220 dpi gives each marker's spread. Matching to records follows the owner's rules only
(section 5).

**Velocity traces.** The Figure Reader names each trace (label, colour, line style, whether it is the paper's own),
gives a point on it where it is clear of the others, and reads it by eye. Code:
- groups traces by the plot's actual colour nearest each estimate (black and grey together);
- follows each trace column by column from its anchor (the owner's prototype method): a colour of its own is
  anchored by code (the middle of its longest track); a shared colour, or black and grey, from the Figure Reader's
  point. Solid traces are followed first, each erased once read, then dashed, dash-dot and dotted. A style's gaps
  are allowed; a line crossing the trace is stepped over; a trace's own steep stretch is followed; where a trace
  starts on one already read (they coincided until there), its start is read from that trace and counted as hidden;
- measures: the peak (the highest point of the median-smoothed trace), the first prominent minimum after the rise,
  the pullback (peak minus minimum), the recovery after it, and the unloading slope (a line fitted to the middle 60%
  of the fall).

**Which reading is used** (rule 2):
- code's measurement, unless the overlay inspection vetoes it, and only when the trace rises again after its minimum
  by at least 30% of the pullback (`RECOVERY_SHARE`; developed on Paper 22's Fig. 2 against its Table I: 20 °C and
  607 °C recover, 654 °C does not);
- a trace with no such rise gives **no pullback** ("no recovery", recorded, not replaced);
- when the measurement failed or was vetoed, the Figure Reader's reading by eye, under the tag `figure_by_eye`,
  ranked below measured figure values and never merged with them;
- the reading by eye is also a cross-check: a gap of more than 5% of the axis range in the peak or the minimum flags
  the value, and a flagged measured value is **withheld** with the status "flagged, not used"; the reading by eye is
  not used for it either (the two disagree), and both are kept and counted (owner, 2026-11-27, with the freeze
  approval; like the veto, it only removes a value).

**The overlay inspection.** Each measured trace is drawn as a thin line over the faded figure, one image per trace;
the Figure Reader says whether the line follows the named trace. Its verdict can only veto.

**The figure pass (configuration C).** Additive on the formula pass's reading: each figure value is appended to its
record as a candidate with its figure identifier and measurement record (`check_value` refuses a figure value with
neither). Code's source priority decides (stated > calculated > figure > figure by eye). Every figure value with a
stated value of the same field on its record is compared: both values and the gap are recorded, and a gap above the
profile's 2% tolerance is a disagreement (owner, 2026-11-27).

## 3. Per figure (final run)

"Compared": figure values with a stated value of the same field on the same record. The error is the gap as a share of
the axis range shown (a log axis: in decades). For plots, "found/expected" counts markers; for traces, traces.

| Figure | Kind | Status | Found/expected | Matched: sample ID / label / x | Unmatched | Other source | Values | Compared | Error, median / max (share of axis) | Traces: vetoed / flagged / measured-by eye-no recovery-none |
|---|---|---|---|---|---|---|---|---|---|---|
| P3_fig2b | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0 |
| P3_fig3 | trace | read | 3/3 | 0 / 3 / 0 | 0 | 0 | 3 | 3 | 0.64% / 1.8% | 1 / 0 / 2-1-0-0 |
| P3_fig5 | plot | read | 3/3 | 0 / 3 / 0 | 0 | 0 | 6 | 3 | 0.05% / 0.3% |  |
| P3_fig4 | plot | read | 3/3 | 0 / 0 / 1 | 2 | 0 | 1 | 1 | 0.16% / 0.2% |  |
| P3_fig6 | trace | read | 8/8 | 0 / 6 / 0 | 2 | 0 | 6 | 6 | 0.16% / 2.0% | 2 / 0 / 6-2-0-0 |
| P3_fig7 | plot | read | 8/8 | 0 / 0 / 6 | 2 | 0 | 6 | 6 | 0.34% / 0.8% |  |
| P3_fig8 | plot | read | 14/14 | 0 / 0 / 2 | 6 | 6 | 2 | 2 | 0.42% / 0.5% |  |
| P7_fig1 | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P7_fig2c | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P7_fig5 | trace | read | 4/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  | 0 / 0 / 4-0-0-0 |
| P7_fig6 | plot | read | 8/8 | 0 / 0 / 8 | 0 | 0 | 8 | 0 |  |  |
| P15_fig1a | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P15_fig3 | plot | read | 7/7 | 0 / 0 / 0 | 7 | 0 | 0 | 0 |  |  |
| P15_fig4 | trace | read | 6/6 | 0 / 4 / 0 | 2 | 0 | 4 | 0 |  | 1 / 0 / 5-1-0-0 |
| P15_fig5 | plot | read | 6/6 | 0 / 0 / 6 | 0 | 0 | 6 | 6 | 0.87% / 4.2% |  |
| P15_fig6 | plot | read | 24/28 | 0 / 0 / 1 | 5 | 18 | 1 | 1 | 0.00% / 0.0% |  |
| P15_fig10a | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P15_fig10b | plot | read | 0/12 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P15_fig11a | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P15_fig11b | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P16_fig4 | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0 |
| P16_fig5 | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P16_fig6 | plot | read | 22/33 | 0 / 0 / 0 | 15 | 7 | 0 | 0 |  |  |
| P18_fig4a | trace | read | 3/3 | 3 / 0 / 0 | 0 | 0 | 2 | 0 |  | 0 / 0 / 2-0-1-0 |
| P18_fig4b | trace | read | 3/3 | 3 / 0 / 0 | 0 | 0 | 0 | 0 |  | 1 / 0 / 0-0-2-1 |
| P18_fig4c | trace | read | 3/3 | 3 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 1 / 0-0-3-0 |
| P22_fig2 | trace | read | 2/3 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  | 2 / 1 / 0-2-0-1 |
| P22_fig3 | plot | read | 9/13 | 0 / 0 / 3 | 6 | 0 | 3 | 3 | 0.24% / 0.3% |  |
| P22_fig4 | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0 |
| P22_fig5 | plot | read | 6/8 | 0 / 3 / 0 | 3 | 0 | 3 | 3 | 0.79% / 99.5% |  |
| P22_fig6 | plot | read | 3/8 | 0 / 0 / 0 | 0 | 3 | 0 | 0 |  |  |
| P22_fig7 | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0 |
| P22_fig8 | plot | read | 9/13 | 0 / 0 / 4 | 5 | 0 | 4 | 4 | 0.38% / 1.6% |  |
| P22_fig9 | plot | read | 3/5 | 0 / 2 / 0 | 1 | 0 | 4 | 4 | 0.17% / 1.4% |  |
| P27_fig4 | trace | read | 13/13 | 13 / 0 / 0 | 0 | 0 | 9 | 9 | 0.65% / 1.0% | 2 / 2 / 7-2-4-0 |
| P27_fig5 | trace | read | 5/5 | 5 / 0 / 0 | 0 | 0 | 5 | 5 | 0.28% / 2.8% | 0 / 0 / 5-0-0-0 |
| P27_fig6 | trace | read | 1/1 | 1 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-1-0 |
| P27_fig7 | plot | read | 19/39 | 0 / 0 / 0 | 19 | 0 | 0 | 0 |  |  |
| P27_fig8 | trace | read | 4/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  | 0 / 0 / 0-0-4-0 |
| P27_fig9 | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P27_fig10a | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0 |
| P27_fig10b | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P27_fig11 | trace | read | 5/5 | 5 / 0 / 0 | 0 | 0 | 4 | 4 | 0.34% / 47.0% | 2 / 2 / 2-2-1-0 |
| P27_fig12 | plot | read | 10/10 | 0 / 0 / 0 | 10 | 0 | 0 | 0 |  |  |
| P28_fig3 | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0 |
| P28_fig4a | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0 |
| P28_fig4b | trace | read | 3/7 | 0 / 5 / 0 | 2 | 0 | 0 | 0 |  | 1 / 0 / 0-0-2-5 |
| P28_fig4c | trace | read | 3/3 | 0 / 3 / 0 | 0 | 0 | 3 | 3 | 0.90% / 5.8% | 0 / 0 / 3-0-0-0 |
| P28_fig5 | plot | read | 7/7 | 0 / 0 / 5 | 2 | 0 | 5 | 5 | 0.09% / 0.3% |  |
| P28_fig6 | plot | read | 13/13 | 0 / 0 / 10 | 3 | 0 | 10 | 10 | 0.05% / 0.2% |  |
| P28_fig7 | plot | read | 11/19 | 0 / 0 / 0 | 7 | 4 | 0 | 0 |  |  |

## 4. Accuracy against the papers' stated values

| Values | Compared | Error as a share of the axis: median | Within 1% | Within 2% | Within 5% | Largest | Disagree with the stated value at 2% (at 5%) |
|---|---|---|---|---|---|---|---|
| Plot values | 48 | 0.22% | 42 | 46 | 47 | 99.5% | 2 (1) |
| Trace pullbacks, measured | 23 | 0.64% | 17 | 20 | 21 | 47.0% | 9 (5) |
| Trace pullbacks, by eye | 7 | 0.33% | 6 | 7 | 7 | 1.8% | 2 (1) |
| **By match method:** sample ID | 18 | 0.44% | 15 | 16 | 17 | 47.0% | 3 (1) |
| printed label = a stated quantity | 22 | 0.53% | 16 | 20 | 20 | 99.5% | 9 (6) |
| x value within the window | 38 | 0.20% | 34 | 37 | 38 | 4.2% | 1 (0) |

**The disagreements over 5% of the stated value (7)**, each kept with both values and the gap:
- Paper 22, Fig. 5, one marker: the paper's Table II and its own Fig. 5 differ by about 1.0 GPa (the A7 diagnostic's
  Al-t-40 finding; UNVERIFIED which is right, the figure suggests a misprint in the table).
- Paper 3, Fig. 6, two traces: the figure shows pullbacks about 20-33% larger than the paper's table states for those
  shots; code's reading agrees with the Figure Reader's by eye, and I checked one by hand on the image. Recorded as figure-against-stated disagreements, not tuned away.
- Paper 3, Fig. 3, two traces (one read by eye after a veto): 6-12% below the stated values.
- Paper 28, Fig. 4c, one trace: 11.5% below.
- Paper 27, Fig. 11, one trace: **a wrong track the overlay inspection did not veto** (19 m/s against about 300). The
  cross-check flagged it; by rule 2 a flag does not change the value, so it stays a candidate (below the stated value,
  which wins here). This is the one wrong measured value the safeguards let through on the development papers.

**Vetoes and flags (22 trace figures, 71 traces described):** 12 vetoed, 6 flagged. Which reading was used: 36
measured, 10 by eye, 18 no recovery (no pullback), 7 none. In round 6, every wrong track the development figures
produced was vetoed; two readings close to their stated values were vetoed too (a veto can only remove a value).

**Matching:** 108 markers or traces matched (33 by sample ID, 29 by a printed label as a stated quantity, 46 by x
value), 110 unmatched and counted, 38 credited to other work and excluded. Found against expected: 251 of 328.

## 5. The development inventory the owner asked for

The frozen text-only reading flagged 17 values on the development papers as seen only in figures: 10 pullback
velocities (traces), 4 spall strengths and 3 strain rates (plots). *(This recount replaces the 11 plot and 6 trace
values I gave earlier, which I cannot reproduce; the split by kind here is by field, and which figure each came from
is UNVERIFIED.)* After the figure pass, 15 of the 17 have a figure value on their record (8 of 10 pullbacks, all 3
strain rates, all 4 spall strengths).

## 6. Known limits

- **Not read:** 13 of 51 figures (7 calibration failures: tick labels too small, rotated or absent on an axis; 6 frames
  not found: plots without a closed frame or an L, inset panels, scanned figures).
- **Traces read along the wrong path** in crowded figures: same-colour pairs 6-8 px apart, a dashed trace crossing
  its solid partner, black traces among coloured ones. The veto caught all but one on the development papers.
- **Rounded or truncated traces:** a trace that ends at its minimum, or is followed only to it, gives "no recovery"
  and no pullback, even when the paper states one (4 such on the development papers).
- **Labels that are not a stated quantity** (e.g. temperatures shared by many records, plateau velocities): those
  traces stay unmatched, by the owner's rule.
- **Run-to-run variation:** the Figure Reader's anchors and colour estimates vary between runs, so a trace can be
  followed in one run and not the next (seen on Paper 3, Fig. 3). Each figure is read once in the test pass.
- **Plots have no overlay inspection.** The Figure Reader identifies plot markers on code's numbered image, which is
  its check of code's marker finding; a separate veto step for plots was not built. Decision 4 below.

## 7. Decisions (owner, 2026-11-27)

1. **The freeze: approved,** with one change made first on the development papers only: a measured trace value the
   cross-check flags is withheld ("flagged, not used"; section 2). The freeze includes the "figure_plain_formula" tag
   of decision 3. Then the development figure pass is re-run once, the new fingerprint pinned, and the 22 test papers'
   figure pass run once, under the same rule as the text-only reader: a test figure that breaks the code is recorded as
   a failure, not fixed and re-read. Cost of $8-10 approved. The updated development numbers and the test-paper results
   are reported together (`docs/reviews/stageA_a9_figure_pass_results.md`).
2. **Narrowing plot matches to a series' material** (`MATERIAL_POOL`): **kept on.** It narrows the candidates and
   never assigns by itself; each value's measurement record says whether it was used.
3. **Formulas from figure inputs:** **never a record candidate.** The derived values are computed anyway and kept
   apart under the tag "figure_plain_formula" (`PLAIN_FORMULA_TAG`, in `FigureResult.plain_formula`, with formula and
   inputs): not a tag the locked plan admits, so they never enter the primary set or any sensitivity set. A11 reports,
   for the development and the test papers separately, how many records gain a spall strength or a strain rate this
   way and their error against the human-curated values. A register entry for the tag; no change to the locked plan.
4. **A veto step for plots:** **not built.** Frozen without it and reported as a known limit (section 6), here and in
   A11.

## 8. Fingerprint (to be pinned on approval)

`hypocurate.reader.freeze.figure_tool_fingerprints`: the Figure Reader's requests (every schema and ask, system
prompt, model, effort, limit), the profile's figure rules, and the code of the figure tool and the figure pass. As of
the commit carrying decisions 2-4 (the derived values moved to their own list; the development numbers above are
unchanged by it, since formulas from figure inputs were already off when they were produced):

- prompt: `7351a1c3920f40bc93ae0e9df2b1126cceaedbd4dcd1e71fbf9859d47eca9690`
- figure_rules: `f1b667086b95cc0887aa073b13c0e651a523582423118ddbb1c158c5a50b3b59`
- code: `33aaacff8ea3a62b572fd7751471dc93a7b66108078e48c32c03a9c18043368a`
- formula_pass: `889de34b8f728258c0dd27a5dd49f7086af1ae13c2a63246c728bfd073676bc6`
- figure_tool: `14f38628ee6795ac4445f8bfcdbbfc51ea56a3c56ba8e59700b7f612d5bf2fdf`
