# Stage A, A7: the spall test four ways (text-only reader against the human-curated records, 2026-11-27; with B and C added after A11)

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

### With the formula tool (B) and the figure tool (C)

The same plan and code on the reader's records with each tool added (configurations B and C, additive on the same
text-only reading; A8 and A11). Figure values enter only as the plan's tags admit them; the values computed from figure
inputs by a plain formula ("figure_plain_formula") are not records' values and cannot enter.

| Run | Records used | Materials | Informative papers | k (one standard error) | Outcome |
|---|---|---|---|---|---|
| A, text only, under the plan | 59 eligible | 6 | 6 | withheld | insufficient in the sources searched |
| B, + named formulas, under the plan | 59 eligible | 6 | 6 | withheld | insufficient in the sources searched |
| C, + figures, under the plan | 62 eligible | 7 | 7 | withheld | **insufficient in the sources searched** |
| B without the plan | 72 | 7 | 6 | 0.065 ± 0.079 | descriptive; not the plan's test |
| C without the plan | 81 | 9 | 8 | 0.074 ± 0.080 | descriptive; not the plan's test |

The formula tool reached no strain rate and no missing spall strength, so B's eligible set equals A's. The figure tool
added 3 eligible records and one paper; the set still has 7 informative papers against the minimum of 10. **With all
three tools the reader's records are still not enough to test, and the answer from the human-curated records (not
supported) is not reproduced.** Why the figures added so little is in A11. Two counts bear on it: a strain rate from a
trace's unloading slope by the plain formula would reach 7 development and 12 test records that have none, but those
values are kept apart by the owner's decision 3; and 1,094 markers or traces in the test papers' figures stayed
unmatched to any record under the matching rule.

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

### Diagnostic: Paper 22 in the human-curated primary set (descriptive only; owner, 2026-11-27)
This changes nothing: the locked plan and the verdict stay as they are. Paper 22 holds 18 of the 157 eligible
records, all at 20 °C, in two materials.

| Material | Records | Distinct strain rates | Repeated strain rate |
|---|---|---|---|
| Al-AD1 | 12 | 8 | 4×10⁴ s⁻¹ on 5 records |
| Mg-Mg95 | 6 | 4 | 8×10⁴ s⁻¹ on 3 records |

**Al-AD1:**
- The 5 records at 4×10⁴ s⁻¹ are the paper's room-temperature shots of Table I. The paper gives one rate for them,
  in its text: "a strain rate on unloading of approximately 4×10⁴ s⁻¹".
- One record's 3.3×10⁴ s⁻¹ (Al-t-50) is probably the spall thickness, 0.33 mm, read as a strain rate. The paper's
  Table II gives 2.0×10⁵ s⁻¹ for that shot; see [stageA_a6_two_papers.md](stageA_a6_two_papers.md). This is
  UNVERIFIED until the owner checks it.
- The record at the highest rate, 8.8×10⁵ s⁻¹ (Al-t-40, the thin-foil impactor), has the lowest spall strength in
  the paper, 0.38 GPa against 0.91–1.35 GPa for the others. The reader read the same 0.38 from the paper.

**Mg-Mg95:**
- The 3 records at 8×10⁴ s⁻¹ are where the paper writes a range, "8–9×10⁴", and the table gives its lower end.

**Paper 22 contradicts itself on Al-t-40** (found by the figure tool in development, 2026-11-27; descriptive only):
- **Table II prints its spall strength as 0.38 GPa,** checked on the rendered table. The human table and the reader
  copy it faithfully.
- **The paper's Fig. 5 puts the same shot elsewhere.** Its marker labelled "4.8 GPa", at about 8.5×10⁵ s⁻¹, sits at
  about **1.38 GPa**, in line with the other aluminium shots.
- **Probably a misprint, but UNVERIFIED:** the figure suggests the table's 0.38 is a misprint for 1.38. The paper does
  not say which is right.

The record is the high-rate, low-strength point described above. The locked plan, the verdict and the human-curated
records stay as they are. The same figure confirms Al-t-50 at about 2.0×10⁵ s⁻¹ and 0.91 GPa, as Table II says, which
supports reading the human table's 3.3×10⁴ s⁻¹ for that shot as a transcription error.

**Post hoc, descriptive, after seeing the result; not the plan's test** (owner, 2026-11-27). The human-curated
primary-set fit, rerun with only two values replaced by what the paper's own Fig. 5 shows. The figure tool read these
in development.

| Shot | Value | Human table | Fig. 5 |
|---|---|---|---|
| Al-t-40 (labelled "Al-1-40" in the human table) | spall strength | 0.38 GPa | 1.376 GPa |
| Al-t-50 | strain rate | 3.3×10⁴ s⁻¹ | 1.96×10⁵ s⁻¹ |

**Result:** 156 records, 19 materials, 14 papers, **k = 0.109 ± 0.035, p = 0.004**, against the plan's
0.059 ± 0.072, p = 0.21.

**What this does not change:** the locked plan, the verdict (not supported, in the sources searched) and the
human-curated records. This line was computed after seeing the result, on two values chosen because a figure
disagreed with them, and it is not a test. It shows how much the human-curated answer depends on these two entries.
Which value of Al-t-40 is right is UNVERIFIED: the paper's table and its figure disagree.

**So:** in both materials the human-curated strain rates are largely one nominal value entered for many shots, and
one high-rate, low-strength record sits at the edge of the aluminium's range. Without the paper, k = 0.146 ± 0.029
(the `without_most_influential_paper` and `drop_explosively_driven` sets). The record-by-record listing (labels,
strain rates, spall strengths) is part of the human-curated table, so it is kept outside the repository, in
`~/hc-work/spall/reports/a7_paper22_reference_records.tsv`.

## Calibration
"Calibration unavailable": the locked plan fixes no smallest effect, and the calibration's effect world needs one.
CLAUDE.md rule 11: a flag, not a gate.

## C3: the grain-size slope without the plan (post-pilot item 10)

**Input:** the owner's run-12 records CSV (`~/hc-work/spall/c3/`, built by code version cc2f3f2), with 1,550
records. The 212 that give both a grain size and a yield strength (207 MPA, 5 extracted) were fitted.

**Fit:** the app's own `statistics.descriptive_fit`, with materials as the CSV's alloy label (the same-alloy rule,
0.1 at.%) and groups as the paper's DOI.

| | Owner, outside the app | The app's code |
|---|---|---|
| k | 195 ± 45 MPa·µm^0.5 | **194.73 ± 44.99** MPa·µm^0.5 |
| Records used / given | 153 / 212 | 153 / 212 |
| Alloys | 27 | 27 (59 more have a single grain size, not used) |
| Papers | 40 | 40, all informative |
| Residual degrees of freedom | | 125 |

**The app's code reproduces the owner's number.** Under the plan, run 12 gives 419.7 ± 62.3. The plan-free figure is
labelled "descriptive; not the plan's test" and changes no verdict.

## Open
1. **Same material:** the label after `material_key` (element names as symbols, words in sorted order). The same key
   in two papers counts as one material.
