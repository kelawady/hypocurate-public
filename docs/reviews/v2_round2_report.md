# Reader version 2: development round 2 (confirmation round), report

Version 2026-11-28 v2, for the owner. The 14 development and diagnosed papers only; **no held-out paper read**. Aggregate
numbers only (per-record detail stays under `~/hc-work/spall/reads/`: `v2_r2/` as run, `v2_r2fix/` with fix 1,
`v2_r2pair/` with fixes 1-3, the final version reported here). **The fixes followed the Stage A diagnosis of these 14
papers, and plan v2.1 was written after round 1's results on them were known, so these results are expected by
construction and say nothing yet about unseen papers.**

What ran (owner's go, 2026-11-28): two version 2 text readings of each paper, combined; Stage A's frozen formula pass
(profile v1); round 1's figure readings reused (no figure request); assembled under profile v2.1 (locked).

**Three bugs were found in the results and fixed** (section 2); their effect was re-computed at no cost from the saved
readings. "As run" numbers are given beside the final ones where they differ. **One finding is for the owner**, not
fixed (section 3). No other change was made.

## 1. Cost and what went wrong in the run

| Part | Cost | Hard stop |
|---|---|---|
| Text, two readings (28 requests) | $12.08 | $22 |
| Formula pass (Stage A's, frozen, profile v1) | $3.06 | $5 |
| Figures (round 1's readings reused) | $0 | — |
| **Round** | **$15.14** | $36 |

Ledger: $94.61 of $150 ($55.39 left). No stop was reached; no failure. Re-combining and re-assembling after the fixes
cost $0 (ledger unchanged).

**Went wrong in the run:** three of the 28 readings stopped at the output limit (64,000 tokens, Stage A's frozen
setting): Paper 13's first, Paper 22's second and Paper 27's first. Each of these papers was built from its other
reading alone, and the record says so (`combined.used = "one reading"`). See section 3.

## 2. The bugs found and fixed (version 2 only)

**Fix 1: a range in brackets sharing one power of ten was not read.** Paper 13's surviving reading wrote its loading
rate, for all 29 samples, as "(0.13–1.5)×10^6 s^-1"; neither parser read that form, so the 25 thick samples had no
strain rate. Version 2 now removes the brackets around two numbers joined by a dash and followed by a multiplier
(`reader/v2/records.py:parse_value`; Stage A's parser frozen, unchanged). Tests: `test_a_range_in_brackets_sharing_one_power_of_ten_is_read_as_a_range_paper_13`
(four forms) and `test_brackets_are_removed_only_around_a_range_followed_by_a_power_of_ten`. Register
`v2_bracketed_range_parse`. Effect: Paper 13 from 6 to 29 records with both values.

**Fix 2: two readings that worded a record's label differently were not paired** (owner's decision after the first
version of this report). On Papers 7, 17 and 25 no record paired, and every shot entered twice. Records are now
paired, in order (`reader/v2/read.py:combine`):
1. by label with case, spaces and punctuation ignored (a decimal point between digits kept: "1.5" is not "15");
2. by decision 7's matcher: the second reading's label (its quantities, IDs and words) identifies exactly one
   first-reading record not yet paired;
3. a safety net: material, spall strength and strain rate all equal exactly one first-reading record's within the
   profile's duplicate tolerance (2%); a record matching several is added and labelled `possible duplicate`.

Tests (each failed before the fix; mutation checks: turning off each step, the label, the decimal rule, the
punctuation rule or the tolerance fails a test): six in `tests/test_reader_v2_read.py`, from
`test_labels_pair_with_case_spaces_and_punctuation_ignored_paper_17` to `test_the_safety_net_uses_the_profile_s_duplicate_tolerance`.
Register `v2_two_readings` updated, its earlier rule in the history.

*How it was re-computed at no cost:* the saved readings were combined again. Stage A's formula pass had run on the old
combination; it only appends calculated values to each record (checked: same records, same values first), so each
first-reading record kept the values calculated for it and each unpaired second-reading record the values calculated
for it. The paired second-reading records' 20 calculated values (Paper 25) are equal to their first-reading
counterparts', which are kept (checked); Paper 17 had none. Script outside the repository
(`~/hc-work/spall/scripts/v2_recombine.py`).

**Fix 3: a possible duplicate lost its flag when values were added after the reading** (found re-assembling after fix
2). Fix A1 decides a record's flag by "every value it came in with carries the label"; Stage A's formula pass appended
unlabelled calculated values to Paper 25's two possible duplicates, so they entered the test. Values added after the
reading (the formula pass's, and a figure point completing the record) are now marked and do not count
(`reader/v2/records.py:ADDED_AFTER_READING`). Test `test_a_possible_duplicate_keeps_its_flag_when_the_formula_pass_or_a_figure_adds_values_paper_25`
(failed before; three mutations caught). Noted in the register entry `v2_two_readings`.

### How each paper's records paired (owner's request)

| Paper | Records 1st / 2nd | By exact label | By label, punctuation ignored | By the matcher | By the safety net | Unpaired (of which possible duplicate) |
|---|---|---|---|---|---|---|
| 3 | 11 / 11 | 11 | 0 | 0 | 0 | 0 |
| 7 | 7 / 7 | 0 | 0 | 0 | 0 | **7** (0) |
| 10 | 8 / 8 | 8 | 0 | 0 | 0 | 0 |
| 11 | 4 / 4 | 4 | 0 | 0 | 0 | 0 |
| 12 | 9 / 9 | 9 | 0 | 0 | 0 | 0 |
| 15 | 6 / 6 | 6 | 0 | 0 | 0 | 0 |
| 16 | 16 / 16 | 16 | 0 | 0 | 0 | 0 |
| 17 | 13 / 13 | 0 | **13** | 0 | 0 | 0 |
| 18 | 3 / 3 | 3 | 0 | 0 | 0 | 0 |
| 25 | 12 / 12 | 0 | 0 | 0 | **10** | 2 (2) |
| 28 | 7 / 7 | 7 | 0 | 0 | 0 | 0 |
| 13, 22, 27 | one reading truncated | — | — | — | — | — |

- **The matcher paired no record.** On Paper 25 the second reading's labels add words ("Shot 1 (type I)"), which the
  first's do not have; on Paper 7 they add a quantity and words ("Spall shot, peak free-surface velocity 391.0 m/s
  (shock stress 1.68 GPa)" against "391 m/s spall shot").
- **Paper 7 stays unpaired:** neither reading gives it a spall strength or a strain rate, so the safety net cannot
  apply. Its 7 shots are each in the records twice; none has an outcome value, so none can enter the test.
- **Paper 25's two possible duplicates** (Shots 10 and 11, type II) each equal two first-reading records; plan v2.1
  leaves them out of the primary set (its material has its own records); `keep_possible_duplicates` puts them back.

## 3. One finding for the owner (not fixed): three readings truncated at the output limit

3 of 28 readings (11%), on the three longest answers (Papers 13, 22 and 27, about 115,000-127,000 characters each).
The other reading of each was used alone. The held-out read uses the same limit, so a similar share may truncate there.

## 4. Stage A, round 1 and round 2 side by side

Round 1's column is round 1's readings re-assembled after fix A1 and the Paper 12 axis fix (05:09), under profile v2,
so it differs from the round 1 report's section 3. Round 2's is final (as run in brackets where it differs).

**Human records with both values that the reader gives both to / agree (2%):**

| Group | Human with both | Stage A | Round 1 | Round 2 |
|---|---|---|---|---|
| Development (8) | 69 | 38 / 37 | 66 / 46 | **65 / 46** |
| Diagnosed (6) | 75 | 0 / 0 | 29 / 25 | **69 / 33** (as run 46 / 33) |

Per paper, round 1 → round 2: development P3 3/3 → 3/3; P15 6/6 → 6/6; P22 35/20 → 34/20; P27 15/10 → 15/10;
P28 7/7 → 7/7 (P7, P16, P18: no human record with both). Diagnosed P10 0 → **8/0**; P11 0 → **4/4**; P12 3/0 → 3/0;
P13 1/0 → **29/4** (as run 6/4); P17 13/13 → 13/13; P25 12/12 → 12/12.

**Core precision / recall (Stage A's scorer; reference values apart in brackets):**

| Group | Stage A | Round 1 | Round 2 | Round 2 correct / wrong / missing / extra |
|---|---|---|---|---|
| Development | 0.95 / 0.77 | 0.54 / 0.68 (0.61 / 0.74) | 0.55 / 0.72 (0.62 / 0.78) | 567 / 112 / 114 / 352 |
| Diagnosed | 0.84 / 0.51 | 0.43 / 0.56 (0.48 / 0.59) | **0.37 / 0.62** (0.40 / 0.65); as run 0.31 / 0.62 | 361 / 132 / 90 / 481 (as run extra 687) |

With the material rule (report only), development is unchanged and diagnosed 0.38 / 0.64 (0.41 / 0.67 reference apart).
**Diagnosed precision is below round 1's.** By paper (core wrong / extra values, round 1 → round 2): **Paper 17**
13 / 74 → 13 / 198: its 37 figure records (possible duplicates, left out of plan v2.1's primary set) now inherit the
paper's sound speeds stated for the series, so code also derives a spall strength and a strain rate for each, and all
of these count as extras; **Paper 13** 40 / 90 → 69 / 102: its new strain rates are the range midpoint where the human
table used the lower end (section 6); Paper 25 36 / 46 → 30 / 73; Paper 10 2 / 12 → 10 / 4 (its 10^4 rate, section
10); Papers 11 and 12 about unchanged.

**Accuracy by label, round 2 (values used on paired records / agree):**

| Label | Development | Diagnosed |
|---|---|---|
| (no label) | 451 / 423 | 427 / 427 |
| series value | 828 / 754 | 517 / 450 |
| derived | 241 / 202 | 59 / 27 |
| not strictly the field | — | 41 / 8 |
| range midpoint | 40 / 10 (disagree: 12 human used the lower end, 18 the upper) | 26 / 3 (23 human used the lower end) |
| readings disagree | 26 / 26 | 21 / 18 |
| assumed room temperature | 22 / 22 | — |
| reference value | 70 / 0 | 29 / 0 |
| unverified | 38 / 37 | — |
| unit reinterpreted | 34 / 19 | — |
| method: corrected | 14 / 14 | — |
| conflict | 2 / 2 | 43 / 43 |
| from figure | 14 / 5 | 8 / 0 |
| possible duplicate | 9 / 6 | — |
| by eye | 12 / 1 | — |
| cross-check disagrees | — | 2 / 0 |
| average slope | 1 / 0 | 1 / 0 |

## 5. Plan v2 and plan v2.1 side by side (round 2's final records; 14 papers only)

Plan v2.1 was written after round 1's results were known. Each line: eligible records, papers, materials, k ± SE, p
(one-sided). A set without SE or p is below the plan's minimums or fails inference: coefficient only.

| Set | Plan v2 | Plan v2.1 |
|---|---|---|
| **primary** | 46, 5, 6: **insufficient** | 119, 10, 12: k = **−0.087 ± 0.087, p = 0.83, not supported** |
| exclude_assigned_temperature | 15, 1, 1 | 15, 1, 1, k = −0.27 |
| drop_explosively_driven | 32, 4, 5 | 95, 9, 10, k = 0.100 ± 0.109, p = 0.19 |
| widen_band_to_600k | 51, 5, 6 | 124, 10, 12, k = −0.084 ± 0.084, p = 0.83 |
| without_most_influential_paper (P22) | 31, 4, 5 | 94, 9, 10, k = 0.100 ± 0.109, p = 0.19 |
| stated_only | **0, 0, 0 (degenerate)** | 35, 3, 4, k = −0.19 |
| drop_series_value | **0, 0, 0 (degenerate)** | 60, 7, 8, k = −0.09 |
| drop_range_midpoint | 29, 4, 4 | 102, 9, 10, k = −0.09 |
| drop_not_strictly_the_field | 32, 4, 4 | 93, 8, 9, k = −0.10 |
| drop_unverified | 46, 5, 6 | 114, 10, 12, k = −0.086 ± 0.089, p = 0.82 |
| drop_derived | 41, 4, 4 | 108, 8, 9, k = −0.11 |
| drop_reference_value | 46, 4, 4 | 119, 9, 10, k = −0.09 |
| drop_from_figure | 33, 2, 2 | 105, 7, 8, k = −0.11 |
| drop_possible_duplicate | 46, 5, 6 | 112, 10, 12, k = −0.084 ± 0.094, p = 0.80 |
| acoustic_spall_only | 46, 5, 6 | 119, 10, 12, k = −0.091 ± 0.084, p = 0.85 |
| add_outside_plausible_range | 46, 5, 6 | 120, 10, 12, k = −0.087 ± 0.087, p = 0.83 |
| keep_possible_duplicates | 48, 5, 6 | 126, 10, 12, k = −0.071 ± 0.099, p = 0.75 |
| drop_readings_disagree | (not in plan v2) | 114, 9, 11, k = −0.094 ± 0.085, p = 0.85 |
| add_average_slope | (not in plan v2) | 127, 11, 13, k = −0.072 ± 0.092, p = 0.78 |

Sets that change nothing (drop unit unverified, unit reinterpreted, by eye, cross-check disagrees, conflict) equal
the primary set under both plans.

- **Plan v2 (locked) on round 2's records is insufficient** (5 papers). 93 records are "scope not confirmed", among
  them Paper 27's 15 shots without a temperature (plan v2 has no rule for them) and, since fix 2, 16 of Paper 17's and
  12 of Paper 25's: their two readings now pair and word the experiment type differently, so it carries `readings
  disagree`, a label plan v2 does not list; plan v2's label rules act on every field, so the loading category is
  unknown. The other 50 (Papers 3, 10, 11, 13, 15, 18, 22) are as they were as run. (As run, before fix 2, plan v2 kept 99
  records, 6 papers, still insufficient.) Values labelled `average slope` fall out for the same reason. **Its two
  degenerate sets** (`stated_only`, `drop_series_value`) keep no record, because almost every record's material,
  temperature and experiment type carries `series value` (context values stated once for a series), as in round 1.
- **Plan v2.1, primary set:** reasons out of 375 records: 200 a value missing, 28 outside the band, 19 scope not
  confirmed (Paper 13), 7 possible duplicates of a material with its own records, 2 loading category. As run: 130
  records, 9 papers, insufficient (fix 1 missing; Papers 17 and 25 doubled).
- **Round 1 under plan v2:** 94 records, 10 papers, k = −0.16 ± 0.13, p = 0.88, not supported (as reported).
- **Human records (14 papers), under plan v2 and v2.1 alike** (equal to plan v1): 124 records, 11 papers, 16 materials,
  k = 0.021 ± 0.074, p = 0.39, not supported; without Paper 22 (and without explosively driven tests) 106 records,
  k = 0.123 ± 0.025, p = 0.0004. Every label set equals the primary set (the human records carry no labels).
- **Without the plan** (descriptive, not the plan's test): round 2's reader records 206 with both values, 186 used,
  11 papers, k = 0.044 ± 0.070.

**Share of the slope information (plan v2.1 primary set):** reader, round 2: P22 0.62, **P13 0.19**, P27 0.04,
P28 0.04, P11 0.03, P15 0.03, P3 0.02, P25 0.02, P17 0.01, P12 0.00. Human records: P22 0.46, **P13 0.31**, P12 0.14,
P27 0.02, P28 0.02, P11 0.02, P15 0.02, P25 0.01, P17 0.00, P3 0.00, P10 0.00.

## 6. Paper 13's strain rates

Round 2 (final), the strain rate used on each of Paper 13's records:

| Value | Labels | Records |
|---|---|---|
| (0.13–1.5)×10^6 s^-1 → midpoint 8.15×10^5 | series value, range midpoint, not strictly the field | 23 thick samples, and 8 figure records (possible duplicates) that inherit it |
| about 10^6 s^-1 (narrower series wins, decision 3) | series value, not strictly the field | 4 thin samples |
| derived from the sample's trace (preferred over a `not strictly the field` value, decision 6) | derived, from figure, reference value | 2 thick samples |
| none | | 47 figure records (possible duplicates) |

**The human table used the lower end (0.13×10^6) for the thick samples and 10^6 for the thin ones.** So the thin
samples agree (4 of 4) and the thick ones do not (the midpoint is 6.3 times the lower end), as the profile's rule
(range midpoint) makes them. Paper 13's share of the slope information: 0.19 of the reader's (0 as run), 0.31 of the
human records'.

## 7. B1: strain rates from traces against printed strain rates, per paper (round 2)

Ratio of the strain rate code derives from a trace to the one the paper prints, on the same record.

| Paper | Steepest slope: n, median (range) | Average slope: n, median (range) |
|---|---|---|
| 15 | 5, 0.62 (0.49-0.70) | 1, 0.44 |
| 22 | — | 1, 0.47 |
| 27 | 11, 1.03 (0.97-1.12) | 5, 0.74 (0.48-0.87) |
| 28 | — | 5, 0.85 (0.72-0.94) |

**The steepest-slope check rests on two papers: Paper 27, where it agrees, and Paper 15, where it is about 40% low.**
(The traces are round 1's readings, so this matches round 1's follow-up B1.)

## 8. Paper 12's method

As in round 1 (its figure readings were reused): the **steepest measured slope** for VA0-300 (1.9 times below the human
table) and VA0-470 (3.6 times below), the **average slope** for VA0-610 (8.7 times below). Under plan v2.1, VA0-610's
value carries `average slope` and leaves the primary set; Paper 12 has 2 eligible records and no share of the slope
information. Its other six human records (VA0.6 and VA5.5 series) have no reader record.

## 9. The two readings' agreement, per paper

Fields compared on paired records (fields both readings gave / agree), and fields one reading filled for the other.

| Paper | Paired | Fields both / agree | Filled |
|---|---|---|---|
| 3 | 11 | 283 / 257 (91%) | 2 |
| 10 | 8 | 122 / 98 (80%) | 12 |
| 11 | 4 | 76 / 64 (84%) | 8 |
| 12 | 9 | 198 / 153 (77%) | 6 |
| 15 | 6 | 120 / 96 (80%) | 0 |
| 16 | 16 | 265 / 202 (76%) | 3 |
| 17 | 13 | 284 / 245 (86%) | 0 |
| 18 | 3 | 70 / 65 (93%) | 0 |
| 25 | 10 | 220 / 190 (86%) | 0 |
| 28 | 7 | 161 / 140 (87%) | 0 |
| 7 | 0 (section 2) | — | — |
| 13, 22, 27 | one reading truncated | — | — |

Where a field disagrees, the first reading's value is used and both carry `readings disagree`; those values agree with
the human table 26 of 26 times (development) and 18 of 21 (diagnosed).

## 10. Each fix against what was expected

| Fix | Expected | Round 2 |
|---|---|---|
| Decision 1: possible duplicates left out where the material has its own records | about 15 left out (round 1) | 7 left out (5 figure records, 2 of Paper 25's from the safety net); `keep_possible_duplicates` adds them back |
| Decision 2: two readings combined | stop a single reading losing Papers 11's and 13's strain rates | **P11 4/4 (round 1 0)**. P13: one reading truncated; the other recorded the rate (read after fix 1). Pairing failed on P7, P17, P25 as run; after fix 2, P17 and P25 pair, P7 does not (section 2) |
| Decision 3: narrower series wins; caveat narrowed; a rate standing in for the strain rate recorded | P13's thin samples at 10^6, thick at the range | Done: thin 4/4 agree; thick at the midpoint, which disagrees with the human's lower end, as the rule makes it |
| Decision 4: average slope out of the primary set | P12 VA0-610 and similar out of the primary set | Done: 8 records out; `add_average_slope` gives 127 records, 11 papers |
| Decision 5: label sets act on spall strength and strain rate only | plan v2.1's `stated_only`, `drop_series_value` not degenerate | Done: 35 and 60 records (plan v2: still 0 and 0) |
| Decision 6: bare power of ten; not strictly the field used last | P10's "10^4 s^-1" read as 10^4; a trace rate preferred | Read as 10^4. **No trace rate exists for P10**: it prints a longitudinal sound speed only and its alloy (CrMnFeCoNi) has no Marsh entry, so code has no bulk sound speed; the paper's 10^4 is the only candidate. P10 8 given, 0 agree (the human table has 1.55-1.77×10^5). On P13 the rule works: 2 thick samples use their trace rate |
| Decision 7: labels matched by their words | P10's trace pullbacks complete its records | Done: P10's 8 records take their pullbacks from fig. 2 (`from figure`) |
| Change 7: assumed room temperature | P27's 14 shots without a temperature enter | Done: 22 values, 22 agree; P27 15 eligible under plan v2.1 |
| A1: possible duplicate decided when the record is made | the reference values no longer hide a duplicate | In force; extended by fix 3 (values added after the reading do not count) |
| Paper 12 fig. 5a: an axis naming several quantities | σHEL no longer read as spall strength | In force; P12's spall strengths now come from its traces (`derived`), 3 given, 0 agree |

## 11. Where this leaves the freeze

Fixes 1-3 are in, with tests and register entries. The truncation (section 3) is for the owner to decide before the
freeze; no change has been made for it. Nothing else is proposed.
