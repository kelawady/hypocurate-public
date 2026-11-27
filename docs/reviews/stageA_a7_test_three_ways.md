# Stage A, A7: the spall test four ways (text-only reader against the human-curated records, 2026-11-27)

For the owner and a second-model review (ChatGPT). The review is advice; the tests decide. Aggregate numbers only.

## Setup
- **Plan:** the locked plan v1 (`94b4ecc6…`), applied by code (`hypocurate/offline/run.py`).
- **Statistics:** the app's own statistics and decision functions (`pipeline/statistics.py`, as generalized in
  A1).
- **Reader's records:** the latest text-only reading of each of the 30 papers. For the 8 development papers that is
  the last development reading; for the 22 test papers, their single reading. All are re-checked by the frozen code.
  343 records.
- **Human-curated records:** the table's 411 records.
- **No pooling:** each run is tested on its own; the two record sets are never mixed.

## Result

| Run | Records used | Materials | Informative papers | k (one standard error) | Outcome |
|---|---|---|---|---|---|
| Reader's records under the plan | 59 eligible | 6 | 6 | withheld | **insufficient in the sources searched**: data found; not enough to test (evidence level 3) |
| Human-curated records under the plan | 156 of 157 eligible | 19 | 14 | **0.059 ± 0.072**, p = 0.21, 13 df | **sufficient; verdict: not supported** (evidence level 6) |
| Reader's records without the plan | 72 | 7 | 6 | 0.065 ± 0.079 | descriptive; not the plan's test |
| Human-curated records without the plan | 198 | 21 | 16 | 0.009 ± 0.070 | descriptive; not the plan's test |

The test's minimums are 30 records, 5 materials, 10 informative papers and 10 residual degrees of freedom. The
reader's set has 59 records, 6 materials, **6 papers** and 52 residual df, so it misses the paper minimum, and under
the fixed option every analysis of that run is withheld.

The human-curated result under the plan, k = 0.059 ± 0.072, agrees with the owner's quick fit (0.06 ± 0.07, brief
§3). It was not tuned toward it: the plan was locked before any reading, and its parameters came from counts only.

### Do the two record sets reach the same answer?
**No.** The human-curated records give an answer (not supported in the sources searched). The text-only reader's
records do not give one: they are not enough to test.

### Why the reader's records are not enough
- **254 of its 343 records have no strain rate in the text** (17 more have no spall strength).
- Most strain rates in these papers are calculated from the free-surface velocity trace or read from figures. Text
  and tables alone do not reach them. The formula tool (A8) and the figure tool (A9) are meant to.
- **Eligible records come from 6 papers:** 14, 15, 22, 23, 24 and 28. The human-curated set draws on 15 papers.

## Sensitivity sets, human-curated records (beside the result; they never change it)

| Set | Records | Materials | Papers | k | p |
|---|---|---|---|---|---|
| primary | 156 | 19 | 14 | 0.059 ± 0.072 | 0.21 |
| add_figure_by_eye | 156 | 19 | 14 | 0.059 ± 0.072 | 0.21 |
| stated_only | 156 | 19 | 14 | 0.059 ± 0.072 | 0.21 |
| exclude_assigned_temperature | 156 | 19 | 14 | 0.059 ± 0.072 | 0.21 |
| drop_explosively_driven | 138 | 17 | 13 | 0.146 ± 0.029 | 1.5e-4 |
| widen_band_to_600k | 163 | 20 | 15 | 0.060 ± 0.071 | 0.21 |
| without_most_influential_paper (Paper 22) | 138 | 17 | 13 | 0.146 ± 0.029 | 1.5e-4 |

- **The tag sets cannot differ here.** The human table carries no source tag, so every curated value counts as
  stated, and every curated record has a temperature.
- **One paper moves the slope.** Paper 22, the explosively launched flyers and also the paper with the largest share
  of slope information, holds the primary result near zero. Without it, the slope is positive and significant. This
  is reported as a sensitivity finding only. The verdict stays as the primary set gives it (CLAUDE.md rule 3).

**For the reader's records:** every set is withheld, because the primary set misses the minimums.

## Calibration
"Calibration unavailable": the locked plan fixes no smallest effect, and the calibration's effect world needs one.
CLAUDE.md rule 11: a flag, not a gate.

## C3: the grain-size slope without the plan
**Not yet run.** `statistics.descriptive_fit` is ready and tested. It needs the owner's run-12 records CSV (the input
of 195 ± 45, from the live site); the development database holds no run of that shape. See the open item below.

## Open
1. **C3** waits for run 12's records CSV.
2. **Same material:** the label after `material_key` (element names as symbols, words in sorted order). The same key
   in two papers counts as one material.
