# Reader version 2: development round 2 (confirmation round), report

*Wording (owner, 2026-11-28): "the reference table" is JHU's table. It is not human curation: it was built from Gemini and Claude extractions, kept where the two agreed and hand-checked only where they disagreed. Earlier versions of this document called it the "human table" and its records "human records"; code names and the locked plan files keep their old wording.*

Version 2026-11-28 v4, for the owner. The 14 development and diagnosed papers only; **no held-out paper read**. Aggregate
numbers only (per-record detail stays under `~/hc-work/spall/reads/`: `v2_r2/` as run; `v2_r2fix/`, `v2_r2pair/`,
`v2_r2final/`, `v2_r2scope/`, `v2_r2scopeB/` intermediate; **`v2_r2v4/`, the final version reported here**). **The fixes followed the Stage A diagnosis of these
14 papers, and plan v2.1 was written after round 1's results on them were known, so these results are expected by
construction and say nothing yet about unseen papers.**

What ran (owner's go, 2026-11-28): two version 2 text readings of each paper, combined; Stage A's frozen formula pass
(profile v1); round 1's figure readings reused (no figure request); assembled under profile v2.1 (locked). Then, on the
owner's decisions after the first versions of this report: three bugs fixed, the matcher made to work both ways, version
2's output limit raised, the three truncated readings read again, and a value's scope decided by its quote (section 2).

## 1. Cost

| Part | Cost | Hard stop |
|---|---|---|
| Text, two readings (28 requests) | $12.08 | $22 |
| Formula pass (Stage A's, frozen, profile v1), 14 papers | $3.06 | $5 |
| Figures (round 1's readings reused) | $0 | — |
| Three truncated readings read again (Papers 13, 22, 27; owner: "re-read 3") | $2.16 | $3 |
| Formula pass again on those three papers (their records changed) | $0.63 | $1.50 |
| **Round** | **$17.93** | $36 |

Ledger: $97.40 of $150 ($52.60 left). No stop was reached; no failure. Re-combining and re-assembling cost $0.

## 2. What changed after the run

1. **Bug: a range in brackets sharing one power of ten was not read** ("(0.13–1.5)×10^6 s^-1", Paper 13; neither
   parser read it, so 25 samples had no strain rate). Version 2 removes the brackets first (`reader/v2/records.py:parse_value`;
   Stage A's parser unchanged). Register `v2_bracketed_range_parse`.
2. **Bug: two readings that worded a record's label differently were not paired** (Papers 7, 17, 25: every shot twice).
   Owner's rule, in order: the label with case, spaces and punctuation ignored (a decimal point between digits kept);
   decision 7's matcher, **in either direction** (all of one label's IDs, quantities and words are in the other's, and
   exactly one first-reading record not yet paired fits); a safety net (material, spall strength and strain rate within
   the profile's duplicate tolerance of exactly one first-reading record; several: added as `possible duplicate`).
   **Builder's addition, for the owner's veto (freeze report):** when pairing readings, a bare number in a label counts
   as an ID ("Shot 2"), so that no record pairs by elimination ("Shot 3 (type I)" with the one record left, "Shot 2");
   the figure-point matcher (decision 7) is unchanged. Register `v2_two_readings` (history kept).
3. **Bug: a possible duplicate lost its flag when values were added after the reading** (the formula pass's calculated
   values, a figure point completing the record). Only the reading's own values decide the flag now
   (`reader/v2/records.py:ADDED_AFTER_READING`).
4. **Version 2's own output limit: 128,000 tokens** (the reader model's streamed maximum; Stage A's 64,000 frozen and
   unchanged). Register `v2_output_limit`. The three readings that had stopped at 64,000 were read again with it
   (Paper 13's first, Paper 22's second, Paper 27's first; each paper's other reading kept); all three ended normally
   (answers of 111,000, 127,000 and 119,000 characters).
5. **Bug: how scope is decided** (owner, after v3 of this report). When the same quote supports the same value of a
   field on two or more of a paper's records, that value is a series value and carries `series value`, whatever scope
   the reading gave it; a value quoted for one record keeps the reading's scope (`reader/v2/records.py:_series_by_repetition`).
6. **A derived value counts as the shot's own only when one of its per-shot inputs is a value the paper prints for that
   shot** (owner: "Printed input only"; `reader/v2/records.py:is_series`, `PRINTED_TAGS`). A value derived from series
   values or a figure reading counts as a series value for the preferences, so it does not outrank a printed series
   value; it still beats `not strictly the field` and is used where the paper prints nothing. Its inherited labels are
   unchanged, so the label sets are too. Register `v2_scope_by_quote` (history kept: a first version, "any per-shot
   input", let trace-derived strain rates beat the printed series rate; Paper 27 then agreed on 3 of 15).

Each change has tests that failed before it, with mutation checks. How it was re-computed at no cost: the saved
readings combined again; Stage A's formula pass only appends calculated values, so they were carried record by record,
and the calculated values of paired second-reading records not carried were checked equal to those kept (Papers 7 and
25); on the three re-read papers the formula pass ran again ($0.63). Scripts outside the repository:
`~/hc-work/spall/scripts/v2_recombine.py`, `v2_reread.py`.

### How each paper's records paired (owner's request)

| Paper | Records 1st / 2nd | By exact label | By label, punctuation ignored | By the matcher | By the safety net | Unpaired |
|---|---|---|---|---|---|---|
| 3 | 11 / 11 | 11 | 0 | 0 | 0 | 0 |
| 7 | 7 / 7 | 0 | 0 | **7** | 0 | 0 |
| 10 | 8 / 8 | 8 | 0 | 0 | 0 | 0 |
| 11 | 4 / 4 | 4 | 0 | 0 | 0 | 0 |
| 12 | 9 / 9 | 9 | 0 | 0 | 0 | 0 |
| 13 | 29 / 29 | 0 | 0 | **29** | 0 | 0 |
| 15 | 6 / 6 | 6 | 0 | 0 | 0 | 0 |
| 16 | 16 / 16 | 16 | 0 | 0 | 0 | 0 |
| 17 | 13 / 13 | 0 | **13** | 0 | 0 | 0 |
| 18 | 3 / 3 | 3 | 0 | 0 | 0 | 0 |
| 22 | 41 / 39 | 37 | 0 | 2 | 0 | 0 |
| 25 | 12 / 12 | 0 | 0 | **12** | 0 | 0 |
| 27 | 18 / 18 | 18 | 0 | 0 | 0 | 0 |
| 28 | 7 / 7 | 7 | 0 | 0 | 0 | 0 |

Every second-reading record paired; the safety net was not needed. The matcher's pairs were checked by hand: Paper 7
"391 m/s spall shot" with "Spall shot, peak free-surface velocity 391.0 m/s (shock stress 1.68 GPa)"; Paper 13 "1"
with "Expt. 1" (a bare number as an ID); Paper 25 "Shot 1" with "Shot 1 (type I)"; Paper 22's two table averages. All
correct.

## 3. Paper 27 (resolved by changes 5 and 6)

Paper 27's re-read first reading gives "a spall strength of 6.8 GPa are reported" (the abstract) for all 15 shots.
Before changes 5 and 6 that value was used over each shot's acoustic value calculated from its printed table row (which
inherited `series value` from the series density and sound speed), and **Paper 27 agreed on 0 of 15**. Now the
abstract's value is a series value (alternate), each shot's own calculated value is used, the printed series strain
rate (about 1.1×10^5 s^-1) is kept over the trace-derived rates, and **Paper 27 agrees on 15 of 15**.

## 4. Stage A, round 1 and round 2 side by side

Round 1's column is round 1's readings re-assembled after fix A1 and the Paper 12 axis fix, under profile v2. Round 2's
is final (as run in brackets where it differs).

**Reference-table records with both values that the reader gives both to / agree (2%):**

| Group | Reference table with both | Stage A | Round 1 | Round 2 |
|---|---|---|---|---|
| Development (8) | 69 | 38 / 37 | 66 / 46 | **64 / 49** (as run 65 / 46) |
| Diagnosed (6) | 75 | 0 / 0 | 29 / 25 | **69 / 33** (as run 46 / 33) |

Per paper, round 1 → round 2: development P3 3/3 → 3/3; P15 6/6 → 6/6; P22 35/20 → 33/18; **P27 15/10 → 15/15**
(section 3); P28 7/7 → 7/7 (P7, P16, P18: no reference-table record with both). Diagnosed P10 0 → 8/0; P11 0 → 4/4; P12 3/0 →
3/0; P13 1/0 → 29/4; P17 13/13 → 13/13; P25 12/12 → 12/12.

**Core precision / recall (Stage A's scorer; reference values apart in brackets):**

| Group | Stage A | Round 1 | Round 2 | Round 2 correct / wrong / missing / extra |
|---|---|---|---|---|
| Development | 0.95 / 0.77 | 0.54 / 0.68 (0.61 / 0.74) | 0.58 / 0.72 (0.66 / 0.79) | 574 / 109 / 110 / 303 |
| Diagnosed | 0.84 / 0.51 | 0.43 / 0.56 (0.48 / 0.59) | 0.36 / 0.62 (0.38 / 0.65) | 361 / 127 / 95 / 506 |

With the material rule (report only), development is unchanged and diagnosed 0.37 / 0.64 (0.40 / 0.66).

**Core precision with possible-duplicate records set aside** (owner, report only; the possible duplicates are the
records made from figure points, and those the safety net would add):

| Group | Current precision / recall | Possible duplicates set aside | Extra values, current → set aside |
|---|---|---|---|
| Development | 0.58 / 0.72 | **0.71 / 0.72** | 303 → 127 |
| Diagnosed | 0.36 / 0.62 | **0.73 / 0.62** | 506 → 7 |

Almost all of the diagnosed papers' extra values are on figure records: Paper 17's 37 (which inherit the paper's sound
speeds stated for the series, so code also derives a spall strength and a strain rate for each) and Paper 13's 55.
Change 5 adds more of them (450 → 506): values the reading gave one scope that now count as series values are
carried to the figure records of their material.

**Accuracy by label, round 2 (values used on paired records / agree, 2%):**

| Label | Development | Diagnosed |
|---|---|---|
| (no label) | 438 / 412 | 371 / 371 |
| series value | 865 / 793 | 576 / 506 |
| derived | 255 / 217 | 58 / 27 |
| not strictly the field | — | 42 / 8 |
| range midpoint | 39 / 9 (disagree: 12 reference table used the lower end, 18 the upper) | 27 / 3 (24 reference table used the lower end) |
| readings disagree | 58 / 49 | 49 / 22 |
| assumed room temperature | 22 / 22 | — |
| reference value | 68 / 0 | 23 / 0 |
| unverified | 20 / 19 | — |
| unit reinterpreted | 32 / 18 | — |
| method: corrected | 14 / 14 | — |
| conflict | 23 / 18 | 43 / 43 |
| from figure | 22 / 12 | 7 / 0 |
| possible duplicate | 9 / 6 | — |
| by eye | 12 / 1 | — |
| cross-check disagrees | — | 2 / 0 |
| average slope | 1 / 0 | 1 / 0 |

**Agreement at 2%, 5% and 10%** (owner, report only; the same values):

| Label | Development: values, agree 2% / 5% / 10% | Diagnosed: values, agree 2% / 5% / 10% |
|---|---|---|
| by eye | 12: 1 / 3 / 4 | — |
| from figure | 22: 12 / 13 / 13 | 7: 0 / 1 / 1 |
| derived | 255: 217 / 250 / 251 | 58: 27 / 40 / 40 |
| reference value | 68: 0 / 66 / 67 | 23: 0 / 6 / 16 |

Reference values (Marsh's constants) agree with the reference table within 5% almost always on development papers (the
reference table's sound speeds differ from Marsh's c₀ by 2-4%, follow-up section 4), less often on diagnosed ones.

## 5. Plan v2 and plan v2.1 side by side (round 2's final records; 14 papers only)

Plan v2.1 was written after round 1's results were known. Each line: eligible records, papers, materials, k ± SE, p
(one-sided). A set without SE or p is below the plan's minimums or fails inference: coefficient only.

| Set | Plan v2 | Plan v2.1 |
|---|---|---|
| **primary** | 13, 2, 2: **insufficient** | 136, 11, 15: k = **−0.070 ± 0.103, p = 0.74, not supported** |
| exclude_assigned_temperature | 0, 0, 0 | 15, 1, 1, k = −0.27 |
| drop_explosively_driven | 13, 2, 2 | 112, 10, 13, k = 0.165 ± 0.086, **p = 0.044** |
| widen_band_to_600k | 13, 2, 2 | 141, 11, 15, k = −0.067 ± 0.100, p = 0.74 |
| without_most_influential_paper (P22) | 8, 1, 1 | 111, 10, 13, k = 0.165 ± 0.086, p = 0.044 |
| stated_only | **0, 0, 0 (degenerate)** | 35, 3, 4, k = −0.19 |
| drop_series_value | **0, 0, 0 (degenerate)** | 63, 8, 9, k = −0.09 |
| drop_range_midpoint | 13, 2, 2 | 109, 11, 12, k = −0.071 ± 0.107, p = 0.74 |
| drop_not_strictly_the_field | 13, 2, 2 | 96, 9, 10, k = −0.10 |
| drop_derived | 8, 2, 2 | 121, 9, 13, k = −0.10 |
| drop_reference_value | 13, 2, 2 | 136, 11, 15, k = −0.08 |
| drop_from_figure | 0, 0, 0 | 118, 8, 12, k = −0.10 |
| drop_possible_duplicate | 13, 2, 2 | 129, 11, 15, k = −0.066 ± 0.111, p = 0.72 |
| acoustic_spall_only | 13, 2, 2 | 136, 11, 15, k = −0.070 ± 0.103, p = 0.74 |
| add_outside_plausible_range | 13, 2, 2 | 137, 11, 15, k = −0.070 ± 0.103, p = 0.74 |
| keep_possible_duplicates | 13, 2, 2 | 145, 11, 15, k = −0.054 ± 0.114, p = 0.68 |
| drop_readings_disagree | (not in plan v2) | 103, 9, 10, k = −0.10 |
| add_average_slope | (not in plan v2) | 144, 12, 16, k = −0.056 ± 0.106, p = 0.70 |

Sets that change nothing (drop unit unverified, unit reinterpreted, unverified, by eye, cross-check disagrees,
conflict) equal the primary set under both plans.

- **Plan v2 (locked) is insufficient** (2 papers): with every paper now read twice and paired, many context values
  (experiment type, material, temperature) carry `readings disagree`, a label plan v2 does not list, and plan v2's
  label rules act on every field; 97 records are "scope not confirmed". **Its two degenerate sets** (`stated_only`,
  `drop_series_value`) keep no record, because almost every record's context values carry `series value`, as in
  round 1.
- **Plan v2.1, primary set:** reasons out of 351 records: 176 a value missing, 28 outside the band, 9 possible
  duplicates of a material with its own records, 2 loading category; none "scope not confirmed".
- **Without explosively driven tests (the same set as without Paper 22), k = 0.165 ± 0.086, p = 0.044**: below 0.05 in
  a sensitivity set; the plan's verdict comes from the primary set only. The reference-table records show the same pattern
  (below).
- **Round 1 under plan v2:** 94 records, 10 papers, k = −0.16 ± 0.13, p = 0.88, not supported (as reported).
- **Reference-table records (14 papers), under plan v2 and v2.1 alike** (equal to plan v1): 124 records, 11 papers, 16 materials,
  k = 0.021 ± 0.074, p = 0.39, not supported; without Paper 22 (and without explosively driven tests) 106 records,
  k = 0.123 ± 0.025, p = 0.0004.
- **Without the plan** (descriptive): round 2's reader records 206 with both values, 186 used, 12 papers,
  k = 0.050 ± 0.076.

**Share of the slope information (plan v2.1 primary set):** reader: P22 0.64, **P13 0.16**, P27 0.05, P28 0.04,
P11 0.03, P15 0.03, P3 0.02, P25 0.02, P17 0.01, P7 0.00, P12 0.00 (unchanged by changes 5 and 6 to two decimals). Reference-table records: P22 0.46, **P13 0.31**, P12 0.14,
P27 0.02, P28 0.02, P11 0.02, P15 0.02, P25 0.01, P17 0.00, P3 0.00, P10 0.00.

## 6. Paper 13's strain rates

| Value | Labels | Records |
|---|---|---|
| (0.13–1.5)×10^6 s^-1 → midpoint 8.15×10^5 | series value, range midpoint, not strictly the field, readings disagree | 24 thick samples, and 8 figure records (possible duplicates) that inherit it |
| about 10^6 s^-1 (narrower series wins, decision 3) | series value, not strictly the field, readings disagree | 4 thin samples |
| derived from the sample's trace (preferred over a `not strictly the field` value, decision 6) | derived, from figure, reference value | 1 thick sample |
| none | | 47 figure records (possible duplicates) |

**The reference table used the lower end (0.13×10^6) for the thick samples and 10^6 for the thin ones.** So the thin
samples agree (4 of 4) and the thick ones do not (the midpoint is 6.3 times the lower end), as the profile's rule
(range midpoint) makes them. Paper 13's share of the slope information: 0.16 of the reader's (0 as run), 0.31 of the
reference-table records'.

## 7. B1: strain rates from traces against printed strain rates, per paper

| Paper | Steepest slope: n, median (range) | Average slope: n, median (range) |
|---|---|---|
| 15 | 5, 0.62 (0.49-0.70) | 1, 0.44 |
| 22 | — | 1, 0.47 |
| 27 | 11, 1.03 (0.97-1.12) | 5, 0.74 (0.48-0.87) |
| 28 | — | 5, 0.85 (0.72-0.94) |

**The steepest-slope check rests on two papers: Paper 27, where it agrees, and Paper 15, where it is about 40% low.**
(Round 1's trace readings, so as in round 1's follow-up B1.)

## 8. Paper 12's method

As in round 1: the **steepest measured slope** for VA0-300 (1.9 times below the reference table) and VA0-470 (3.6 times
below), the **average slope** for VA0-610 (8.7 times below; out of plan v2.1's primary set). Paper 12 has 2 eligible
records and no share of the slope information; its VA0.6 and VA5.5 series have no reader record.

## 9. The two readings' agreement, per paper

| Paper | Paired | Fields both / agree | Filled |
|---|---|---|---|
| 3 | 11 | 283 / 257 (91%) | 2 |
| 7 | 7 | 116 / 79 (68%) | 8 |
| 10 | 8 | 122 / 98 (80%) | 12 |
| 11 | 4 | 76 / 64 (84%) | 8 |
| 12 | 9 | 198 / 153 (77%) | 6 |
| 13 | 29 | 456 / 375 (82%) | 29 |
| 15 | 6 | 120 / 96 (80%) | 0 |
| 16 | 16 | 265 / 202 (76%) | 3 |
| 17 | 13 | 284 / 245 (86%) | 0 |
| 18 | 3 | 70 / 65 (93%) | 0 |
| 22 | 39 | 473 / 428 (90%) | 93 |
| 25 | 12 | 264 / 228 (86%) | 0 |
| 27 | 18 | 427 / 355 (83%) | 0 |
| 28 | 7 | 161 / 140 (87%) | 0 |

Values labelled `readings disagree` (the first reading's, used) agree with the reference table 49 of 58 times
(development) and 22 of 49 (diagnosed; mostly Paper 13's strain rates, section 6).

## 10. Each fix against what was expected

| Fix | Expected | Round 2 |
|---|---|---|
| Decision 1: possible duplicates left out where the material has its own records | about 15 left out (round 1) | 9 left out; `keep_possible_duplicates` adds them back |
| Decision 2: two readings combined | stop a single reading losing Papers 11's and 13's strain rates | P11 4/4 (round 1 0); P13 29 given (round 1 1). Every record paired after fix 2 |
| Decision 3: narrower series wins; caveat narrowed; a loading rate recorded | P13's thin samples at 10^6, thick at the range | Done: thin 4/4 agree; thick at the midpoint, which disagrees with the reference table's lower end, as the rule makes it |
| Decision 4: average slope out of the primary set | P12 VA0-610 and similar out | Done: 8 records out; `add_average_slope` gives 144 records, 12 papers |
| Decision 5: label sets act on spall strength and strain rate only | plan v2.1's `stated_only`, `drop_series_value` not degenerate | Done: 35 and 63 records (plan v2: 0 and 0) |
| Decision 6: bare power of ten; not strictly the field used last | P10's "10^4 s^-1" read as 10^4; a trace rate preferred | Read as 10^4. No trace rate exists for P10 (it prints a longitudinal sound speed only; CrMnFeCoNi has no Marsh entry); the paper's 10^4 is the only candidate; P10 8 given, 0 agree (reference table 1.55-1.77×10^5). On P13 one thick sample uses its trace rate |
| Decision 7: labels matched by their words | P10's trace pullbacks complete its records | Done (fig. 2, `from figure`) |
| Change 7: assumed room temperature | P27's 14 shots without a temperature enter | Done: 22 values, 22 agree; P27 15 eligible |
| A1: possible duplicate decided when the record is made | reference values no longer hide a duplicate | In force; extended by fix 3 |
| Paper 12 fig. 5a: an axis naming several quantities | σHEL no longer read as spall strength | In force; P12's spall strengths come from its traces, 3 given, 0 agree |
| Output limit 128,000 | the three truncated readings complete | Done: all three ended normally |
| Scope by quote; derived per shot from printed inputs only | Paper 27's shots use their own values | Done: P27 15/15 (0/15 before) |

## 11. Where this leaves the freeze

See `docs/reviews/v2_freeze_report.md` (v2): the fingerprint and everything in it, and the builder's addition in fix 2
(a bare number as an ID when pairing readings) for the owner's veto.
