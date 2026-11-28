# Stage A, A9: the figure pass, development rerun and test papers

Version 2026-11-27 v1. The figure tool was frozen (fingerprint pinned at `008802e`, `figure_tool` `1f2b3b87…`) after the
owner approved the freeze report with one change (a measured trace value the by-eye cross-check flags is withheld).
Then, as instructed, without stopping: the development figure pass was re-run once with the frozen code, and the
figure pass was run **once** on the 22 test papers. No change was made after the freeze; no test paper was re-run.
Aggregates and per-figure counts only; per-record values of the human-curated table stay under `~/hc-work`.

## 1. What ran and what it cost

| Run | Papers | Figures | Cost |
|---|---|---|---|
| Development rerun (frozen code) | 8 | 51 (29 plots, 22 traces) | $2.82 |
| Test papers, once | 22 | 199 (127 plots, 72 traces) | **$11.17** (approved: $8-10; over by $1.17, see below) |

Stage A ledger after both: $53.81 of $150.

**Over the approved cost.** The test pass cost $11.17 against the $8-10 approved: the test papers have more figures
per paper than the development papers (199 for 22 papers, against 51 for 8) and the locator ran on every captioned
page. I did not stop the run when it passed $10; it should have been capped. Recorded here; no further spending on
figures is planned.

**Before the reruns:** the image worker's environment under `/tmp/hc-parse/venv` had been cleared when the
Codespace restarted, so the first development rerun failed on every figure at $0 (nothing was read). It was rebuilt
from `requirements-parse.lock` with the same pinned versions (pymupdf 2.0, Pillow 12.3.0, numpy 2.5.4), and the
rerun was repeated. No test paper was touched before the rebuild.

## 2. Accuracy against the papers' own stated values

Error = gap as a share of the axis range shown (a log axis: in decades). "Disagree" = more than 2% (5%) of the stated
value, each kept with both values and the gap.

**Development papers (rerun with the frozen code):**

| Values | Compared | Error (share of axis): median | Within 1% | Within 2% | Within 5% | Largest | Disagree with the stated value at 2% (at 5%) |
|---|---|---|---|---|---|---|---|
| Plot values | 48 | 0.22% | 42 | 46 | 47 | 99.5% | 2 (1) |
| Trace pullbacks, measured | 23 | 0.62% | 18 | 21 | 22 | 5.8% | 8 (4) |
| Trace pullbacks, by eye | 6 | 0.26% | 5 | 6 | 6 | 1.8% | 2 (1) |
| matched by sample ID | 17 | 0.48% | 15 | 16 | 17 | 2.8% | 2 (0) |
| matched by a printed label = a stated quantity | 22 | 0.53% | 16 | 20 | 20 | 99.5% | 9 (6) |
| matched by x value within the window | 38 | 0.20% | 34 | 37 | 38 | 4.2% | 1 (0) |

**Test papers (once):**

| Values | Compared | Error (share of axis): median | Within 1% | Within 2% | Within 5% | Largest | Disagree with the stated value at 2% (at 5%) |
|---|---|---|---|---|---|---|---|
| Plot values | 29 | 1.26% | 13 | 16 | 16 | 75.6% | 14 (12) |
| Trace pullbacks, measured | 9 | 0.45% | 7 | 9 | 9 | 1.8% | 3 (1) |
| Trace pullbacks, by eye | 0 | | | | | | |
| matched by sample ID | 0 | | | | | | |
| matched by a printed label = a stated quantity | 9 | 0.45% | 7 | 9 | 9 | 1.8% | 3 (1) |
| matched by x value within the window | 29 | 1.26% | 13 | 16 | 16 | 75.6% | 14 (12) |

**What changed from the freeze report's development numbers:** only the flagged-value rule. Paper 27's wrong track in
Fig. 11 (flagged, not vetoed) is now withheld, so the largest measured-trace error on the development papers falls
from 47% to 5.8% of the axis range. The other development numbers match the freeze report within one or two values
(the Figure Reader's answers vary slightly between runs).

**Development against test.**
- *Traces held:* the 9 measured test pullbacks compared were all within 2% of the axis range (median 0.45%). 
- *Plots did not:* on the development papers 46 of 48 plot values were within 2% (median 0.22%); on the test papers 16
  of 29 (median 1.26%), with 12 disagreeing with the stated value by more than 5%. Ten of those 12 come from one
  figure, Paper 25 Fig. 8 (spall strength against strain rate, all matched by x value; gaps 27-94% of the stated
  value). The cause is UNVERIFIED (a wrong x-window match among many records, or a misread axis); I have not
  investigated it beyond these counts, as the tool is frozen.
- *Fewer values reach a stated one:* 38 comparisons on 22 test papers against 77 on 8 development papers. Test
  papers' figures are more often of quantities with no stated value, or not matched (1,094 unmatched markers or
  traces, by the owner's rule; none were matched by sample ID).

## 3. What the figures gave, and what was withheld

| | Development | Test |
|---|---|---|
| Figures read / no frame / no calibration / code error | 38 / 6 / 7 / 0 | 145 / 25 / 24 / **5** |
| Markers or traces found / expected | 251 / 321 | 1,281 / 2,004 |
| Matched: sample ID / printed label / x value | 33 / 29 / 46 | 0 / 32 / 98 |
| Unmatched / credited to other work | 103 / 48 | 1,094 / 122 |
| Figure values added to records | 94 | 75 |
| Traces: vetoed / flagged by the cross-check | 9 / 7 | 24 / 55 |
| Traces used: measured / by eye / no recovery / flagged, not used / none | 36 / 9 / 17 / 1 / 8 | 70 / 57 / 46 / 20 / 32 |

**The five code errors** (all test papers, all recorded as failures, not fixed and not re-read): Paper 10 Fig. 4,
Paper 25 Figs. 2c, 2f and 2i, Paper 26 Fig. 10, each a data plot, each "TypeError: expected 1D vector for x" in the
axis fit. Not seen on the development papers. A defect for after Stage A (an axis with no usable tick label should
end as "no calibration", not an error); under the freeze rule it is reported, not fixed.

**The cross-check flagged far more on the test papers** (55 traces flagged on 72 trace figures, against 7 on 22
trace figures on the development papers), and 20 measured values were withheld for it. Readings by eye were used 57 times on
the test papers (the measurement failed or was vetoed). None of the test readings by eye reached a stated value, so
their accuracy there is not measured.

## 4. Values from figure inputs by a plain formula (tag "figure_plain_formula"; never in the test)

Owner, 2026-11-27, decision 3: computed, kept apart, compared with the human-curated table. "Records that gain the
field": the record has no used value of that field from the text or formulas. Errors are (plain - human) / human.

| Papers | Field | From | Values | Records | Records that gain the field | Compared with the human table | Relative error: median (median of absolute) | Within 2% | Within 5% | Within 20% |
|---|---|---|---|---|---|---|---|---|---|---|
| development | spall_strength | figure | 28 | 27 | 13 | 27 | +0.2% (2.0%) | 13 | 17 | 23 |
| development | spall_strength | figure_by_eye | 7 | 6 | 2 | 7 | -9.0% (9.0%) | 3 | 3 | 4 |
| development | strain_rate | figure | 28 | 27 | 7 | 22 | +2.5% (9.2%) | 4 | 10 | 17 |
| test | spall_strength | figure | 14 | 14 | 5 | 12 | -13.3% (21.3%) | 3 | 3 | 6 |
| test | spall_strength | figure_by_eye | 5 | 5 | 4 | 5 | -99.9% (99.9%) | 0 | 0 | 0 |
| test | strain_rate | figure | 14 | 14 | 12 | 4 | -57.7% (57.7%) | 0 | 0 | 1 |

**Reading these numbers.**
- On the development papers the plain acoustic form agrees with the *human table* (median +0.2%, 2.0% absolute),
  though it reads 10-30% below several papers' own stated values: the human table's spall strengths for those
  records appear to have been computed the same plain way. UNVERIFIED; this is an inference from the two comparisons,
  not something I have checked in the table's notes.
- On the test papers the errors are dominated by bad *inputs from the text reading*, not by the figures: the frozen
  text-only reading gave Paper 1 and Paper 2 densities of about 0.01 and 0.009 g/cm³ (some 1000 times too small; a
  unit or reading error upstream, already in the frozen reading), which makes every plain spall strength on those
  papers about 1000 times too small (the -99.9% row, and part of the -13% median). Where the inputs are right the
  plain values are close (Paper 30: 3 values within 2% of the stated; Paper 14: 12-14% low).
- Paper 1 Fig. 9's measured pullbacks (about 2-3 m/s) are far too small for spall and are probably an axis-unit misread
  (UNVERIFIED); they were not compared with any stated value.
- Strain rates by the plain formula are poor on the test papers (median -58% on 4 compared) and fair on the
  development papers (median +2.5%, 9% absolute).

## 5. For A11

- Configuration C's contribution is measured on the records above: figure values added (94 development, 75 test),
  the values seen only in figures recovered on the development papers (15 of 17), and the disagreements (12
  development, 17 test at 2%), counted for A11 as the owner asked.
- Known limits carried into A11: no veto step for plots; the plot reader's drop on the test papers; five code errors;
  the by-eye readings unmeasured on the test papers; plain-formula values kept out of the test.

## Appendix A. Development papers, per figure (rerun with the frozen code)

| Figure | Kind | Status | Found/expected | Matched: sample ID / label / x | Unmatched | Other source | Values | Compared | Error, median / max (share of axis) | Traces: vetoed / flagged / used: measured-by eye-no recovery-flagged not used-none |
|---|---|---|---|---|---|---|---|---|---|---|
| P3_fig2b | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P3_fig3 | trace | read | 3/3 | 0 / 3 / 0 | 0 | 0 | 3 | 3 | 0.64% / 1.8% | 1 / 0 / 2-1-0-0-0 |
| P3_fig5 | plot | read | 3/3 | 0 / 3 / 0 | 0 | 0 | 6 | 3 | 0.05% / 0.3% |  |
| P3_fig4 | plot | read | 3/3 | 0 / 0 / 1 | 2 | 0 | 1 | 1 | 0.16% / 0.2% |  |
| P3_fig6 | trace | read | 8/8 | 0 / 6 / 0 | 2 | 0 | 6 | 6 | 0.16% / 2.0% | 2 / 0 / 6-2-0-0-0 |
| P3_fig7 | plot | read | 8/8 | 0 / 0 / 6 | 2 | 0 | 6 | 6 | 0.34% / 0.8% |  |
| P3_fig8 | plot | read | 14/14 | 0 / 0 / 2 | 6 | 6 | 2 | 2 | 0.42% / 0.5% |  |
| P7_fig1 | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P7_fig2c | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P7_fig5 | trace | read | 4/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  | 0 / 0 / 4-0-0-0-0 |
| P7_fig6 | plot | read | 8/8 | 0 / 0 / 8 | 0 | 0 | 8 | 0 |  |  |
| P15_fig1a | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P15_fig3 | plot | read | 7/7 | 0 / 0 / 0 | 7 | 0 | 0 | 0 |  |  |
| P15_fig4 | trace | read | 5/6 | 0 / 4 / 0 | 2 | 0 | 4 | 0 |  | 0 / 0 / 5-1-0-0-0 |
| P15_fig5 | plot | read | 6/6 | 0 / 0 / 6 | 0 | 0 | 6 | 6 | 0.87% / 4.2% |  |
| P15_fig6 | plot | read | 24/26 | 0 / 0 / 1 | 5 | 18 | 1 | 1 | 0.00% / 0.0% |  |
| P15_fig10a | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P15_fig10b | plot | read | 0/12 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P15_fig11a | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P15_fig11b | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P16_fig4 | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P16_fig5 | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P16_fig6 | plot | read | 22/34 | 0 / 0 / 0 | 15 | 7 | 0 | 0 |  |  |
| P18_fig4a | trace | read | 3/3 | 3 / 0 / 0 | 0 | 0 | 2 | 0 |  | 0 / 1 / 2-0-1-0-0 |
| P18_fig4b | trace | read | 3/3 | 3 / 0 / 0 | 0 | 0 | 0 | 0 |  | 1 / 0 / 0-0-2-0-1 |
| P18_fig4c | trace | read | 3/3 | 3 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 1 / 0-0-3-0-0 |
| P22_fig2 | trace | read | 2/3 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  | 2 / 1 / 0-2-0-0-1 |
| P22_fig3 | plot | read | 9/13 | 0 / 0 / 3 | 6 | 0 | 3 | 3 | 0.24% / 0.3% |  |
| P22_fig4 | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P22_fig5 | plot | read | 6/7 | 0 / 3 / 0 | 3 | 0 | 3 | 3 | 0.79% / 99.5% |  |
| P22_fig6 | plot | read | 3/7 | 0 / 0 / 0 | 0 | 3 | 0 | 0 |  |  |
| P22_fig7 | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P22_fig8 | plot | read | 9/13 | 0 / 0 / 4 | 5 | 0 | 4 | 4 | 0.38% / 1.6% |  |
| P22_fig9 | plot | read | 3/5 | 0 / 2 / 0 | 1 | 0 | 4 | 4 | 0.17% / 1.4% |  |
| P27_fig4 | trace | read | 13/13 | 13 / 0 / 0 | 0 | 0 | 9 | 9 | 0.62% / 1.0% | 1 / 2 / 8-1-4-0-0 |
| P27_fig5 | trace | read | 5/5 | 5 / 0 / 0 | 0 | 0 | 5 | 5 | 0.28% / 2.8% | 0 / 0 / 5-0-0-0-0 |
| P27_fig6 | trace | read | 1/1 | 1 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-1-0-0 |
| P27_fig7 | plot | read | 21/36 | 0 / 0 / 0 | 21 | 0 | 0 | 0 |  |  |
| P27_fig8 | trace | read | 4/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  | 0 / 0 / 0-0-4-0-0 |
| P27_fig9 | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P27_fig10a | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P27_fig10b | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P27_fig11 | trace | read | 5/5 | 5 / 0 / 0 | 0 | 0 | 3 | 3 | 0.36% / 0.7% | 2 / 2 / 1-2-1-1-0 |
| P27_fig12 | plot | read | 10/10 | 0 / 0 / 0 | 0 | 10 | 0 | 0 |  |  |
| P28_fig3 | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P28_fig4a | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P28_fig4b | trace | read | 1/7 | 0 / 5 / 0 | 2 | 0 | 0 | 0 |  | 0 / 0 / 0-0-1-0-6 |
| P28_fig4c | trace | read | 3/3 | 0 / 3 / 0 | 0 | 0 | 3 | 3 | 0.90% / 5.8% | 0 / 0 / 3-0-0-0-0 |
| P28_fig5 | plot | read | 7/7 | 0 / 0 / 5 | 2 | 0 | 5 | 5 | 0.09% / 0.3% |  |
| P28_fig6 | plot | read | 14/14 | 0 / 0 / 10 | 4 | 0 | 10 | 10 | 0.05% / 0.2% |  |
| P28_fig7 | plot | read | 11/17 | 0 / 0 / 0 | 7 | 4 | 0 | 0 |  |  |

## Appendix B. Test papers, per figure (once)

| Figure | Kind | Status | Found/expected | Matched: sample ID / label / x | Unmatched | Other source | Values | Compared | Error, median / max (share of axis) | Traces: vetoed / flagged / used: measured-by eye-no recovery-flagged not used-none |
|---|---|---|---|---|---|---|---|---|---|---|
| P1_fig1a | trace | read | 2/6 | 0 / 0 / 0 | 6 | 0 | 0 | 0 |  | 2 / 0 / 0-0-0-0-6 |
| P1_fig1b | trace | read | 0/5 | 0 / 0 / 0 | 5 | 0 | 0 | 0 |  | 0 / 0 / 0-2-0-0-3 |
| P1_fig2 | trace | read | 7/7 | 0 / 0 / 0 | 7 | 0 | 0 | 0 |  | 0 / 3 / 4-0-3-0-0 |
| P1_fig2 | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P1_fig4 | plot | read | 10/10 | 0 / 0 / 0 | 10 | 0 | 0 | 0 |  |  |
| P1_fig5 | plot | read | 6/16 | 0 / 0 / 0 | 6 | 0 | 0 | 0 |  |  |
| P1_fig5inset | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P1_fig7 | plot | read | 9/9 | 0 / 0 / 0 | 9 | 0 | 0 | 0 |  |  |
| P1_fig6 | plot | read | 3/6 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  |  |
| P1_fig8 | trace | read | 1/1 | 0 / 0 / 0 | 1 | 0 | 0 | 0 |  | 0 / 0 / 0-0-1-0-0 |
| P1_fig9 | trace | read | 4/4 | 0 / 3 / 0 | 1 | 0 | 2 | 0 |  | 0 / 0 / 2-0-2-0-0 |
| P1_fig10 | plot | read | 0/6 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P2_fig2 | trace | read | 6/6 | 0 / 5 / 0 | 1 | 0 | 3 | 0 |  | 1 / 3 / 2-1-3-0-0 |
| P2_fig3 | trace | read | 2/3 | 0 / 3 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-2-0-1 |
| P2_fig4 | plot | read | 28/34 | 0 / 0 / 1 | 2 | 25 | 0 | 0 |  |  |
| P2_fig5 | trace | read | 1/2 | 0 / 0 / 0 | 2 | 0 | 0 | 0 |  | 0 / 0 / 1-1-0-0-0 |
| P2_fig6 | plot | read | 26/27 | 0 / 0 / 16 | 7 | 3 | 0 | 0 |  |  |
| P2_fig7 | plot | read | 11/17 | 0 / 0 / 9 | 2 | 0 | 9 | 0 |  |  |
| P2_fig8 | plot | read | 26/30 | 0 / 0 / 19 | 7 | 0 | 8 | 0 |  |  |
| P2_fig9 | plot | read | 14/18 | 0 / 0 / 9 | 5 | 0 | 0 | 0 |  |  |
| P2_fig9inset | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P2_fig10 | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P2_fig11 | trace | read | 0/4 | 0 / 2 / 0 | 2 | 0 | 2 | 0 |  | 0 / 0 / 0-4-0-0-0 |
| P4_fig1 | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P4_fig1inset | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P4_fig2Q | trace | read | 3/7 | 0 / 0 / 0 | 7 | 0 | 0 | 0 |  | 2 / 0 / 0-2-1-0-4 |
| P4_fig2QA26 | trace | read | 0/7 | 0 / 0 / 0 | 7 | 0 | 0 | 0 |  | 0 / 0 / 0-1-0-0-6 |
| P4_fig2QA400 | trace | read | 0/8 | 0 / 0 / 0 | 8 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-8 |
| P4_fig5a | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P4_fig5b | plot | read | 12/12 | 0 / 0 / 0 | 12 | 0 | 0 | 0 |  |  |
| P4_fig6 | plot | read | 7/20 | 0 / 0 / 0 | 7 | 0 | 0 | 0 |  |  |
| P5_fig1 | trace | read | 3/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  | 0 / 0 / 1-1-2-0-0 |
| P5_fig2 | trace | read | 2/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  | 0 / 1 / 1-2-0-1-0 |
| P5_fig3 | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P5_fig4 | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P5_fig5 | plot | read | 7/7 | 0 / 0 / 0 | 7 | 0 | 0 | 0 |  |  |
| P6_fig1 | trace | read | 2/4 | 0 / 3 / 0 | 1 | 0 | 3 | 0 |  | 0 / 0 / 2-2-0-0-0 |
| P6_fig2 | plot | read | 8/8 | 0 / 0 / 6 | 2 | 0 | 6 | 2 | 0.75% / 0.9% |  |
| P6_fig3 | trace | read | 4/4 | 0 / 0 / 0 | 3 | 1 | 0 | 0 |  | 0 / 3 / 1-0-1-2-0 |
| P6_fig4 | plot | read | 7/10 | 0 / 0 / 6 | 1 | 0 | 6 | 4 | 4.64% / 18.7% |  |
| P8_fig2 | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P8_fig2inset | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P8_fig3a | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P8_fig3b | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P9_fig3 | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P9_fig9a | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P9_fig9b | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P9_fig11a | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P9_fig11b | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P10_fig2 | trace | read | 2/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  | 0 / 0 / 2-2-0-0-0 |
| P10_fig4 | plot | error | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P10_fig5 | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P10_fig8a | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P10_fig8b | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P10_fig8c | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P10_fig8d | plot | read | 6/7 | 0 / 0 / 0 | 6 | 0 | 0 | 0 |  |  |
| P10_fig8e | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P10_fig11a | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P10_fig11b | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P10_fig11c | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P10_fig11d | plot | read | 22/25 | 0 / 0 / 0 | 22 | 0 | 0 | 0 |  |  |
| P10_fig11e | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P10_fig12a | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P10_fig12b | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P10_fig12c | plot | read | 30/30 | 0 / 0 / 0 | 30 | 0 | 0 | 0 |  |  |
| P10_fig12d | plot | read | 28/30 | 0 / 0 / 0 | 28 | 0 | 0 | 0 |  |  |
| P10_fig12e | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P11_fig2c | plot | read | 6/7 | 0 / 0 / 0 | 6 | 0 | 0 | 0 |  |  |
| P11_fig2d | plot | read | 7/8 | 0 / 0 / 0 | 7 | 0 | 0 | 0 |  |  |
| P11_fig3a | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P11_fig3b | trace | read | 2/2 | 0 / 0 / 0 | 2 | 0 | 0 | 0 |  | 0 / 1 / 1-0-0-1-0 |
| P12_fig3a | trace | read | 3/3 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  | 0 / 1 / 2-0-0-1-0 |
| P12_fig3b | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P12_fig3c | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P12_fig4a | trace | read | 6/6 | 0 / 0 / 0 | 3 | 3 | 0 | 0 |  | 0 / 6 / 0-0-5-1-0 |
| P12_fig4b | trace | read | 3/3 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  | 0 / 1 / 0-0-3-0-0 |
| P12_fig4c | plot | read | 5/9 | 0 / 0 / 0 | 5 | 0 | 0 | 0 |  |  |
| P12_fig5a | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P12_fig5b | plot | read | 16/20 | 0 / 0 / 0 | 16 | 0 | 0 | 0 |  |  |
| P12_fig5c | plot | read | 11/17 | 0 / 0 / 0 | 11 | 0 | 0 | 0 |  |  |
| P12_fig7a | plot | read | 16/16 | 0 / 0 / 0 | 3 | 13 | 0 | 0 |  |  |
| P12_fig7b | plot | read | 15/15 | 0 / 0 / 0 | 3 | 12 | 0 | 0 |  |  |
| P12_fig8 | trace | read | 4/6 | 0 / 0 / 0 | 6 | 0 | 0 | 0 |  | 2 / 2 / 0-1-2-0-3 |
| P13_fig2b | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P13_fig4a | trace | read | 5/5 | 0 / 2 / 0 | 3 | 0 | 2 | 2 | 0.92% / 1.8% | 0 / 0 / 5-0-0-0-0 |
| P13_fig4b | trace | read | 3/3 | 0 / 1 / 0 | 2 | 0 | 1 | 1 | 0.05% / 0.1% | 0 / 0 / 3-0-0-0-0 |
| P13_fig4c | trace | read | 3/3 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  | 0 / 1 / 2-0-1-0-0 |
| P13_fig5a | trace | read | 3/3 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  | 1 / 1 / 2-1-0-0-0 |
| P13_fig5b | trace | read | 2/3 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  | 0 / 0 / 2-1-0-0-0 |
| P13_fig6 | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P13_fig7 | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P13_fig8a | trace | read | 1/3 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  | 1 / 1 / 0-3-0-0-0 |
| P13_fig8b | trace | read | 1/2 | 0 / 0 / 0 | 2 | 0 | 0 | 0 |  | 1 / 1 / 0-2-0-0-0 |
| P13_fig9a | trace | read | 1/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  | 1 / 1 / 0-4-0-0-0 |
| P13_fig9b | trace | read | 2/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  | 1 / 2 / 0-3-0-1-0 |
| P13_fig10 | plot | read | 8/8 | 0 / 0 / 0 | 8 | 0 | 0 | 0 |  |  |
| P13_fig11 | trace | read | 1/2 | 0 / 0 / 0 | 2 | 0 | 0 | 0 |  | 0 / 1 / 0-1-0-1-0 |
| P13_fig12a | trace | read | 2/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  | 2 / 2 / 0-4-0-0-0 |
| P13_fig12b | trace | read | 0/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  | 0 / 0 / 0-4-0-0-0 |
| P14_fig2a | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P14_fig3 | trace | read | 5/5 | 0 / 3 / 0 | 2 | 0 | 2 | 2 | 0.25% / 0.4% | 0 / 0 / 4-0-1-0-0 |
| P14_fig4 | plot | read | 5/5 | 0 / 0 / 0 | 5 | 0 | 0 | 0 |  |  |
| P14_fig5a | plot | read | 31/32 | 0 / 0 / 2 | 3 | 26 | 2 | 2 | 0.33% / 0.6% |  |
| P14_fig5b | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P14_fig8a | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P14_fig8b | plot | read | 39/59 | 0 / 0 / 0 | 39 | 0 | 0 | 0 |  |  |
| P14_fig8c | plot | read | 60/300 | 0 / 0 / 0 | 60 | 0 | 0 | 0 |  |  |
| P17_fig3b | trace | read | 3/3 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  | 0 / 0 / 3-0-0-0-0 |
| P17_fig4b | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P17_fig5b | trace | read | 2/2 | 0 / 0 / 0 | 2 | 0 | 0 | 0 |  | 0 / 2 / 0-0-0-2-0 |
| P17_fig6b | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P17_fig7b | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P17_fig8 | plot | read | 11/12 | 0 / 0 / 0 | 11 | 0 | 0 | 0 |  |  |
| P17_fig12 | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P19_fig3a | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P19_fig3b | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P19_fig5a | trace | read | 2/3 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  | 2 / 2 / 0-3-0-0-0 |
| P19_fig5b | trace | read | 3/3 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  | 1 / 3 / 0-1-1-1-0 |
| P20_fig1 | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P20_fig4a | trace | read | 3/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  | 1 / 2 / 0-2-2-0-0 |
| P20_fig4b | trace | read | 4/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  | 1 / 1 / 0-0-3-0-1 |
| P20_fig5 | plot | read | 3/4 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  |  |
| P21_fig1 | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P21_fig4a | trace | read | 5/5 | 0 / 0 / 0 | 5 | 0 | 0 | 0 |  | 0 / 4 / 0-0-1-4-0 |
| P21_fig4b | trace | read | 3/5 | 0 / 0 / 0 | 5 | 0 | 0 | 0 |  | 0 / 0 / 3-2-0-0-0 |
| P21_fig5 | plot | read | 20/27 | 0 / 0 / 0 | 5 | 15 | 0 | 0 |  |  |
| P21_fig6a | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P21_fig6a | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P21_fig6b | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P21_fig6b | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P21_fig7 | plot | read | 14/18 | 0 / 0 / 0 | 7 | 7 | 0 | 0 |  |  |
| P23_fig2a | trace | read | 2/2 | 0 / 0 / 0 | 2 | 0 | 0 | 0 |  | 1 / 0 / 1-1-0-0-0 |
| P23_fig2b | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P23_fig2c | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P23_fig3a | plot | read | 9/21 | 0 / 0 / 1 | 8 | 0 | 0 | 0 |  |  |
| P23_fig3b | plot | read | 9/12 | 0 / 0 / 4 | 5 | 0 | 4 | 4 | 0.99% / 16.9% |  |
| P23_fig3c | plot | read | 12/12 | 0 / 0 / 1 | 11 | 0 | 0 | 0 |  |  |
| P23_fig3 | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P23_fig5a | plot | read | 3/5 | 0 / 0 / 2 | 1 | 0 | 0 | 0 |  |  |
| P23_fig5b | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P24_fig3 | trace | read | 2/2 | 0 / 0 / 0 | 2 | 0 | 0 | 0 |  | 0 / 1 / 0-0-1-1-0 |
| P24_fig4a | trace | read | 6/6 | 0 / 2 / 0 | 1 | 3 | 1 | 1 | 1.42% / 1.4% | 0 / 3 / 3-0-0-3-0 |
| P24_fig4b | trace | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P24_fig5 | plot | read | 8/8 | 0 / 0 / 0 | 4 | 4 | 0 | 0 |  |  |
| P24_fig6a | trace | read | 4/5 | 0 / 0 / 0 | 5 | 0 | 0 | 0 |  | 1 / 2 / 2-2-0-1-0 |
| P24_fig6b | plot | read | 15/15 | 0 / 0 / 5 | 6 | 4 | 0 | 0 |  |  |
| P24_fig10 | plot | read | 1/1 | 0 / 0 / 0 | 1 | 0 | 0 | 0 |  |  |
| P25_fig1a | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P25_fig2c | plot | error | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P25_fig2f | plot | error | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P25_fig2i | plot | error | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P25_fig3b | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P25_fig6 | trace | read | 11/12 | 0 / 0 / 0 | 12 | 0 | 0 | 0 |  | 2 / 2 / 2-3-7-0-0 |
| P25_fig8 | plot | read | 21/24 | 0 / 0 / 17 | 4 | 0 | 17 | 17 | 31.43% / 75.6% |  |
| P25_fig10 | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P26_fig3 | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P26_fig5 | plot | read | 5/13 | 0 / 0 / 0 | 5 | 0 | 0 | 0 |  |  |
| P26_fig4 | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P26_fig6a | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P26_fig6b | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P26_fig7 | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P26_fig8 | plot | read | 8/8 | 0 / 0 / 0 | 8 | 0 | 0 | 0 |  |  |
| P26_fig9 | plot | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P26_fig10 | plot | error | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P26_fig11 | plot | read | 10/11 | 0 / 0 / 0 | 10 | 0 | 0 | 0 |  |  |
| P29_fig3a | plot | read | 7/7 | 0 / 0 / 0 | 7 | 0 | 0 | 0 |  |  |
| P29_fig3b | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P29_fig12a | plot | read | 52/64 | 0 / 0 / 0 | 52 | 0 | 0 | 0 |  |  |
| P29_fig12b | plot | read | 57/58 | 0 / 0 / 0 | 57 | 0 | 0 | 0 |  |  |
| P29_fig12c | plot | read | 42/70 | 0 / 0 / 0 | 42 | 0 | 0 | 0 |  |  |
| P29_fig12d | plot | read | 47/56 | 0 / 0 / 0 | 47 | 0 | 0 | 0 |  |  |
| P29_fig13a | plot | read | 25/64 | 0 / 0 / 0 | 25 | 0 | 0 | 0 |  |  |
| P29_fig13b | plot | read | 31/65 | 0 / 0 / 0 | 31 | 0 | 0 | 0 |  |  |
| P29_fig13c | plot | read | 57/79 | 0 / 0 / 0 | 57 | 0 | 0 | 0 |  |  |
| P29_fig13d | plot | read | 23/59 | 0 / 0 / 0 | 23 | 0 | 0 | 0 |  |  |
| P29_fig15a | plot | read | 12/12 | 0 / 0 / 0 | 12 | 0 | 0 | 0 |  |  |
| P29_fig15b | plot | read | 11/12 | 0 / 0 / 0 | 11 | 0 | 0 | 0 |  |  |
| P29_fig16a | plot | read | 11/12 | 0 / 0 / 0 | 11 | 0 | 0 | 0 |  |  |
| P29_fig16b | plot | read | 11/13 | 0 / 0 / 0 | 11 | 0 | 0 | 0 |  |  |
| P29_fig17a | plot | read | 11/11 | 0 / 0 / 0 | 11 | 0 | 0 | 0 |  |  |
| P29_fig17b | plot | read | 10/10 | 0 / 0 / 0 | 10 | 0 | 0 | 0 |  |  |
| P29_fig18a | plot | read | 6/21 | 0 / 0 / 0 | 6 | 0 | 0 | 0 |  |  |
| P29_fig18b | plot | read | 41/47 | 0 / 0 / 0 | 41 | 0 | 0 | 0 |  |  |
| P29_fig18c | plot | read | 19/19 | 0 / 0 / 0 | 19 | 0 | 0 | 0 |  |  |
| P29_fig19 | plot | read | 8/46 | 0 / 0 / 0 | 8 | 0 | 0 | 0 |  |  |
| P29_fig23 | trace | read | 5/5 | 0 / 5 / 0 | 0 | 0 | 4 | 0 |  | 0 / 0 / 4-0-1-0-0 |
| P29_fig25a | trace | read | 1/1 | 0 / 0 / 0 | 1 | 0 | 0 | 0 |  | 1 / 1 / 0-1-0-0-0 |
| P29_fig25b | plot | read | 4/4 | 0 / 0 / 0 | 4 | 0 | 0 | 0 |  |  |
| P29_fig26 | plot | no_calibration | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P30_fig2 | plot | read | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  |  |
| P30_fig4 | trace | read | 3/3 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  | 0 / 0 / 3-0-0-0-0 |
| P30_fig3 | trace | read | 1/1 | 0 / 0 / 0 | 1 | 0 | 0 | 0 |  | 0 / 1 / 0-0-1-0-0 |
| P30_fig5 | trace | read | 2/2 | 0 / 0 / 0 | 2 | 0 | 0 | 0 |  | 0 / 0 / 2-0-0-0-0 |
| P30_fig6 | trace | read | 4/4 | 0 / 2 / 0 | 2 | 0 | 2 | 2 | 0.68% / 0.7% | 0 / 0 / 4-0-0-0-0 |
| P30_fig7 | trace | read | 3/3 | 0 / 0 / 0 | 3 | 0 | 0 | 0 |  | 0 / 0 / 3-0-0-0-0 |
| P30_fig8 | trace | read | 3/3 | 0 / 1 / 0 | 2 | 0 | 1 | 1 | 0.08% / 0.1% | 0 / 0 / 3-0-0-0-0 |
| P30_fig10 | trace | read | 2/2 | 0 / 0 / 0 | 2 | 0 | 0 | 0 |  | 0 / 0 / 0-0-2-0-0 |
| P30_fig10inset | trace | no_frame | 0/0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |  | 0 / 0 / 0-0-0-0-0 |
| P30_fig11 | plot | read | 8/41 | 0 / 0 / 0 | 2 | 6 | 0 | 0 |  |  |
