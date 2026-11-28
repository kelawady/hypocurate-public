# Stage A, A11: what each tool adds (configurations A, B and C)

Version 2026-11-27 v1. For the owner and a second-model review (ChatGPT). The review is advice; the tests decide.
Aggregate numbers and per-trace errors only; per-record values of the human-curated table stay under `~/hc-work`.

## 1. The three configurations

All three are additive passes on one fixed text-only reading of each paper (owner, 2026-11-27), each frozen on the 8
development papers before the 22 test papers were read once:

| | What it adds | Frozen | Cost, development (8) | Cost, test (22) |
|---|---|---|---|---|
| **A** text only | the reader's values quoted from text and tables | `e4ad1252…` | $3.13 | $6.86 |
| **B** + named formulas | calculated values (code's arithmetic on quoted inputs) | `889de34b…` | $1.79 | $2.81 |
| **C** + figures | figure values read from plots and traces (and by eye), matched by the owner's rules | `1f2b3b87…` | $2.82 | $11.17 |

Scored against the human-curated table (411 records) by the frozen scorer, at the 2% tolerance with the 0.5% and 5%
side table. Section 6 is a separate **version 2** run (the frozen code with its output widened to keep both readings
of every trace; $14.04), reported apart and never mixed with these numbers. Stage A ledger after it: $67.85 of $150.

## 2. Accuracy, A to B to C

| Papers | Configuration | Core P / R (2%) | All P / R (2%) | Correct / wrong / missing / extra (2%) | All P / R at 0.5% | All P / R at 5% |
|---|---|---|---|---|---|---|
| development | A | 0.96 / 0.74 | 0.79 / 0.48 | 1543 / 388 / 1258 / 32 | 0.78 / 0.48 | 0.80 / 0.49 |
| development | B | 0.96 / 0.76 | 0.81 / 0.56 | 1780 / 388 / 1021 / 32 | 0.80 / 0.55 | 0.82 / 0.56 |
| development | C | 0.95 / 0.77 | 0.81 / 0.56 | 1791 / 390 / 1008 / 36 | 0.80 / 0.56 | 0.82 / 0.57 |
| test | A | 0.88 / 0.53 | 0.78 / 0.38 | 3178 / 792 / 4388 / 101 | 0.78 / 0.38 | 0.79 / 0.38 |
| test | B | 0.88 / 0.54 | 0.79 / 0.40 | 3363 / 795 / 4200 / 101 | 0.79 / 0.40 | 0.79 / 0.40 |
| test | C | 0.86 / 0.55 | 0.78 / 0.40 | 3357 / 800 / 4201 / 133 | 0.78 / 0.40 | 0.79 / 0.40 |

- **B over A:** 237 calculated values on the development papers (0 wrong) and 185 on the test papers (3 wrong); recall
  of all fields rises by 8 points (development) and 2 points (test); core fields by 2 and 1 points. (A8.)
- **C over B:** the figure values themselves score 11 right, 2 wrong and 3 extra on the development papers, and 10 right,
  15 wrong and 3 extra on the test papers (the scorer's outcomes tagged figure or figure by eye). Core recall rises by 1
  point on both; core precision falls by 1 (development) and 2 (test) points.
- **A scoring effect, not a tool effect:** C also changes the outcomes of some stated values (test papers: 16 fewer
  correct, 10 fewer wrong, 26 more extra). The frozen scorer pairs reader records with human records partly by their
  values, so new figure values move some pairings. The figure-tagged outcomes above are the tool's own contribution.
- **By field (test papers, B to C, correct / wrong):** spall strength 145 / 0 to 152 / 1; strain rate 33 / 1 to
  33 / 10; pullback velocity 103 / 0 to 106 / 5. On the development papers: spall strength 74 / 0 to 78 / 0, strain
  rate 49 / 1 to 52 / 1, pullback velocity 44 / 0 to 48 / 2.

## 3. The spall test with each configuration

| Configuration | Under the plan | Without the plan (descriptive) |
|---|---|---|
| A | 59 eligible, 6 materials, 6 papers: insufficient in the sources searched | 0.065 ± 0.079 on 72 records |
| B | 59 eligible, 6 materials, 6 papers: insufficient | 0.065 ± 0.079 on 72 records |
| C | 62 eligible, 7 materials, 7 papers: **insufficient in the sources searched** | 0.074 ± 0.080 on 81 records |
| Human-curated records | 156 eligible, 19 materials, 14 papers: **sufficient; not supported** (0.059 ± 0.072, p = 0.21) | 0.009 ± 0.070 on 198 |

No configuration of the reader reaches the paper minimum (10), so none reproduces the human-curated answer. (A7.)

## 4. What the figures gave (C)

From `docs/reviews/stageA_a9_figure_pass_results.md`:
- **Figure values added to records:** 94 (development), 75 (test).
- **Values the text-only reader saw only in figures** (development papers): 15 of the 17 now have a figure value.
- **Disagreements with the stated value** (kept with both values and the gap; the stated value wins): 12 of 77
  comparisons on the development papers and 17 of 38 on the test papers at 2%; 10 of the test ones come from one figure
  (Paper 25 Fig. 8, a cut-off right axis; `docs/reviews/stageA_a9_diagnosis.md`).
- **Readings by eye used** (measurement failed or vetoed): 9 (development), 57 (test). **Measured values withheld as
  flagged:** 1 (development), 20 (test).
- **Not read:** 13 of 51 development figures and 54 of 199 test figures (no frame, no calibration, or one of 5 code
  errors on test figures).

## 5. Values from figure inputs by a plain formula (kept apart; never in the test)

Owner, 2026-11-27 (freeze report, decision 3). Errors are (plain - human) / human; "records that gain the field" have no
used value of that field from text, formulas or figure values.

| Papers | Field | From | Values | Records | Records that gain the field | Compared with the human table | Relative error: median (median of absolute) | Within 2% | Within 5% | Within 20% |
|---|---|---|---|---|---|---|---|---|---|---|
| development | spall_strength | figure | 28 | 27 | 13 | 27 | +0.2% (2.0%) | 13 | 17 | 23 |
| development | spall_strength | figure_by_eye | 7 | 6 | 2 | 7 | -9.0% (9.0%) | 3 | 3 | 4 |
| development | strain_rate | figure | 28 | 27 | 7 | 22 | +2.5% (9.2%) | 4 | 10 | 17 |
| test | spall_strength | figure | 14 | 14 | 5 | 12 | -13.3% (21.3%) | 3 | 3 | 6 |
| test | spall_strength | figure_by_eye | 5 | 5 | 4 | 5 | -99.9% (99.9%) | 0 | 0 | 0 |
| test | strain_rate | figure | 14 | 14 | 12 | 4 | -57.7% (57.7%) | 0 | 0 | 1 |

- On the development papers the plain acoustic form agrees with the human table (median +0.2%), though it reads
  10-30% below several papers' own stated values; that suggests the human table computed those spall strengths the
  same plain way (UNVERIFIED).
- On the test papers the large errors come mostly from inputs, not figures: Papers 1 and 2 print their densities with
  the unit "kg/m3", which makes their plain spall strengths about 1,000 times too small (3 of the 5 values in the test by-eye row
  are Paper 2's, the other 2 Paper 6's; diagnosis section 3).
- If they were admitted, they would give a spall strength to up to 24 records that have none (15 development, 9 test,
  counting those from readings by eye) and a strain rate to up to 19 (7 development, 12 test). They are not admitted.

## 6. Measured against by eye, every trace with a stated pullback (version 2 run; separate)

The owner asked for both readings side by side. The frozen run saved only the reading it used, so the frozen code ran
once more on all 30 papers with only its output widened (both readings of every trace saved; no value or decision
changed; a hard stop at $15; it cost $14.04). These are **version 2 numbers**: the Figure Reader's answers vary
between runs, so a trace's readings here can differ from the frozen run's, and they are never mixed with the Stage A
test numbers. Errors are against the paper's stated pullback. "Frozen run used" is what the frozen run put in the
record for that trace; for a trace without a value the frozen run kept only per-figure counts, so the figure's count
of flagged-withheld traces is shown beside it. -100% = the measurement found no pullback (a trace with no recovery, or
a wrong track).


**Development papers** (41 traces with a stated pullback)

| Figure | Trace | Measured error | By-eye error | Closer | Frozen run used | Frozen: flagged-withheld in the figure | Version 2: vetoed / flagged / used |
|---|---|---|---|---|---|---|---|
| P27_fig11 | FY16-47 | +0.7% | +0.7% | by eye | measured | 1 | no / no / measured |
| P27_fig11 | FY16-40 | +0.9% | -0.7% | by eye | by eye | 1 | yes / no / by_eye |
| P27_fig11 | FY16-48 | +1.1% | -0.7% | by eye | no value | 1 | no / no / no_recovery |
| P27_fig11 | FY16-39 | -96.9% | +0.7% | by eye | by eye | 1 | yes / yes / by_eye |
| P27_fig11 | FY16-49 | -93.6% | +0.0% | by eye | no value | 1 | no / yes / flagged_not_used |
| P27_fig4 | FY16-47 | +1.1% | +0.7% | by eye | measured | 0 | no / no / measured |
| P27_fig4 | FY17-18 |  | +0.0% |  | measured | 0 | no / no / by_eye |
| P27_fig4 | FY18-56 | -1.5% | +0.6% | by eye | no value | 0 | yes / no / by_eye |
| P27_fig4 | FY17-02 | -100.0% | +1.7% | by eye | no value | 0 | no / yes / no_recovery |
| P27_fig4 | FY16-40 | +0.5% | +0.3% | by eye | measured | 0 | no / no / measured |
| P27_fig4 | FY16-48 | +1.3% | +1.0% | by eye | measured | 0 | no / no / measured |
| P27_fig4 | FY17-03 | +1.2% | +1.3% | measured | measured | 0 | no / no / measured |
| P27_fig4 | FY16-39 |  | +0.7% |  | by eye | 0 | no / no / by_eye |
| P27_fig4 | FY17-04 | +2.2% | +0.7% | by eye | measured | 0 | no / no / measured |
| P27_fig4 | FY16-49 | +2.1% | -0.3% | by eye | measured | 0 | no / no / measured |
| P27_fig4 | FY17-17 | +0.6% | -0.3% | by eye | no value | 0 | no / no / no_recovery |
| P27_fig4 | FY16-34 | +1.7% | +0.8% | by eye | measured | 0 | yes / no / by_eye |
| P27_fig4 | FY16-33 | -0.3% | -1.6% | measured | no value | 0 | no / no / no_recovery |
| P27_fig5 | FY18-28 | +0.6% | -0.3% | by eye | measured | 0 | no / no / measured |
| P27_fig5 | FY18-30 | +4.7% | +4.7% | by eye | measured | 0 | no / no / measured |
| P27_fig5 | FY18-29 | +0.2% | +0.3% | measured | measured | 0 | no / no / measured |
| P27_fig5 | FY18-27 | +0.2% | +0.0% | by eye | measured | 0 | no / no / measured |
| P27_fig5 | FY18-26 | +0.5% | +0.0% | by eye | measured | 0 | no / no / measured |
| P27_fig6 | FY16-47 | -100.0% |  |  | no value | 0 | no / no / no_recovery |
| P28_fig4b | 194 m/s | -100.0% |  |  | no value | 0 | yes / no / none |
| P28_fig4b | 598 m/s |  |  |  | no value | 0 | no / no / none |
| P28_fig4b | 782 m/s |  |  |  | no value | 0 | no / no / none |
| P28_fig4b | 858 m/s |  |  |  | no value | 0 | no / no / none |
| P28_fig4b | 938 m/s |  |  |  | no value | 0 | no / no / none |
| P28_fig4c | 782 m/s | -2.3% | +0.9% | by eye | measured | 0 | no / no / measured |
| P28_fig4c | 858 m/s | -1.4% | +0.4% | by eye | measured | 0 | no / no / measured |
| P28_fig4c | 938 m/s | -11.5% | -9.0% | by eye | measured | 0 | no / no / measured |
| P3_fig3 | 0.58 microsecond (B1150) | -33.8% | -11.9% | by eye | by eye | 0 | yes / no / by_eye |
| P3_fig3 | 0.83 microsecond (B1143) | -3.8% | -1.2% | by eye | measured | 0 | no / no / measured |
| P3_fig3 | 1.17 microsecond (B1145) | -5.6% | -0.7% | by eye | measured | 0 | no / no / measured |
| P3_fig6 | 4.3 GPa (B1153) | +20.6% | +13.2% | by eye | measured | 0 | no / no / measured |
| P3_fig6 | 4.2 GPa (B0922) | +33.2% | +26.3% | by eye | measured | 0 | no / no / measured |
| P3_fig6 | 6.0 GPa (B908) | -0.6% | -0.8% | measured | measured | 0 | no / no / measured |
| P3_fig6 | 10.0 GPa (B915) | -0.5% | -1.6% | measured | by eye | 0 | yes / no / by_eye |
| P3_fig6 | 10.2 GPa (B1004) | -60.6% | +5.3% | by eye | by eye | 0 | yes / no / by_eye |
| P3_fig6 | 11.9 GPa (B1005) | -1.4% | +4.8% | measured | measured | 0 | no / no / measured |

Median absolute error: measured 1.5% (35 traces), by eye 0.7% (35 traces). Both readings: 33 traces; the measured reading closer in 6. Flagged in version 2 with both readings: 3; the measured reading closer in 0, the by-eye reading closer in 3.

**Test papers** (11 traces with a stated pullback)

| Figure | Trace | Measured error | By-eye error | Closer | Frozen run used | Frozen: flagged-withheld in the figure | Version 2: vetoed / flagged / used |
|---|---|---|---|---|---|---|---|
| P13_fig4a | 17.3 GPa | +27.8% | +1.3% | by eye | measured | 0 | no / no / measured |
| P13_fig4a | 8.9 GPa | -1.7% | +4.0% | measured | measured | 0 | no / no / measured |
| P13_fig4b | 21.0 GPa | -0.8% | +7.4% | measured | measured | 0 | no / no / measured |
| P14_fig3 | 408 | -2.1% | -3.2% | measured | measured | 0 | no / no / measured |
| P14_fig3 | 257 | +0.2% | -0.8% | measured | measured | 0 | no / no / measured |
| P14_fig3 | 204 | +2.6% | +1.8% | by eye | no value | 0 | no / no / no_recovery |
| P24_fig4a | 215 | +4.9% | +3.9% | by eye | measured | 3 | no / no / measured |
| P24_fig4a | 170 | -96.3% | +4.4% | by eye | no value | 3 | no / yes / flagged_not_used |
| P30_fig6 | 342 m/s | -1.7% | +0.6% | by eye | measured | 0 | no / no / measured |
| P30_fig6 | 295 m/s | -1.9% | -0.6% | by eye | measured | 0 | no / no / measured |
| P30_fig8 | 298 m/s | -0.3% | +1.0% | measured | measured | 0 | no / no / measured |

Median absolute error: measured 1.9% (11 traces), by eye 1.8% (11 traces). Both readings: 11 traces; the measured reading closer in 5. Flagged in version 2 with both readings: 1; the measured reading closer in 0, the by-eye reading closer in 1.

**What this shows.**
- **The reading by eye was closer than code's measurement more often than not:** on the development papers in 27 of the
  33 traces with both readings (ties counted as not closer for the measurement) (median absolute error 0.7% by eye against 1.5% measured); on the test papers in 6 of
  11 (1.8% against 1.9%). Code's measurement is more often exact where it follows the trace well, and fails badly (a
  wrong track, -60% to -100%) where it does not; the reading by eye rarely fails badly.
- **In the flagged cases the reading by eye was the closer one every time** (3 development, 1 test in this run; the
  measured values were wrong tracks, -94% to -100%). Withholding the flagged measured value was right in each. Two of
  the four were withheld as flagged (Paper 27 Fig. 11 FY16-49 and Paper 24 Fig. 4a "170"; the other two were also
  vetoed or showed no recovery): withholding the reading by eye as well lost a value that was within 5% of the stated
  one in both.
- **Caveat (UNVERIFIED):** I have not checked whether any of these figures print the pullback values themselves (in
  the plot or its caption), which would make a reading by eye easier than a measurement of pixels.
- **For Stage B (not a change to the frozen tool):** rule 2 ranks the reading by eye below measured values and makes
  the measurement primary. This table suggests the order may be the wrong way round for traces; any change is the
  owner's decision and would be a version 2.

## 7. Known limits carried into the Stage A packet

- No veto step for plots (freeze report, decision 4); the plot reader's accuracy dropped on the test papers (16 of 29
  within 2% of the axis range, against 46 of 48 on the development papers).
- Five code errors on test figures (a missing refusal in the axis fit) and one figure misread through a cut-off axis
  (diagnosis); fixes are Stage B version 2 (post-pilot list item 16).
- The scorer's value-based record pairing moves when values are added (section 2); A11 reports the figure-tagged
  outcomes as the tools' own contribution.
- The test papers' figure pass cost $11.17 against $8-10 approved; a hard stop per run is Stage B item 15 (the
  version 2 run had one).
