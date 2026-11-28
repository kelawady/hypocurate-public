# Reader version 2: development round 2 (confirmation round), report

Version 2026-11-28 v1, for the owner. The 14 development and diagnosed papers only; **no held-out paper read**. Aggregate
numbers only (per-record detail stays under `~/hc-work/spall/reads/v2_r2/` and `v2_r2fix/`). **The fixes followed the
Stage A diagnosis of these 14 papers, and plan v2.1 was written after round 1's results on them were known, so these
results are expected by construction and say nothing yet about unseen papers.**

What ran (owner's go, 2026-11-28): two version 2 text readings of each paper, combined; Stage A's frozen formula pass
(profile v1); round 1's figure readings reused (no figure request); assembled under profile v2.1 (locked).

**One bug was found in the results and fixed** (section 2), and its effect was re-computed at no cost by re-assembling
the saved readings. Both versions are reported: "as run" and "with the fix". **Two other findings are for the owner**,
not fixed (section 3). No other change was made.

## 1. Cost and what went wrong in the run

| Part | Cost | Hard stop |
|---|---|---|
| Text, two readings (28 requests) | $12.08 | $22 |
| Formula pass (Stage A's, frozen, profile v1) | $3.06 | $5 |
| Figures (round 1's readings reused) | $0 | — |
| **Round** | **$15.14** | $36 |

Ledger: $94.61 of $150 ($55.39 left). No stop was reached; no failure. The re-assembly with the fix cost $0 (ledger
unchanged).

**Went wrong in the run:** three of the 28 readings stopped at the output limit (64,000 tokens, Stage A's frozen
setting): Paper 13's first, Paper 22's second and Paper 27's first. Each of these papers was therefore built from one
reading, and the record says so (`combined.used = "one reading"`). See section 3.2.

## 2. The bug found and fixed (version 2 only)

**A range in brackets sharing one power of ten was not read.** Paper 13's surviving reading wrote its loading rate,
for all 29 samples, as "(0.13–1.5)×10^6 s^-1". Neither parser read that form, so the value was kept as not readable,
and the 25 thick samples had no strain rate. (Round 1's single reading wrote "0.13–1.5×10^6", which parses; the test
for decision 3 used that form.)

- **Fix:** version 2 removes the brackets around two numbers joined by a dash and followed by a multiplier, then
  parses as before. Stage A's parser (`reader/values.py`, frozen) is unchanged. `reader/v2/records.py:parse_value`.
- **Tests:** `tests/test_reader_v2_records.py::test_a_range_in_brackets_sharing_one_power_of_ten_is_read_as_a_range_paper_13`
  (four written forms; Stage A's parser shown unchanged) and `::test_brackets_are_removed_only_around_a_range_followed_by_a_power_of_ten`.
  The first failed before the fix.
- **Register:** `v2_bracketed_range_parse` (decided by the builder as a bug fix, under the owner's instruction that
  only bugs are fixed after round 2).
- **Effect:** Paper 13 goes from 6 to 29 records with both values (4 agree; see section 6); plan v2.1's primary set
  goes from 130 records, 9 papers (insufficient) to 144 records, 10 papers (sufficient; section 5).

## 3. Two findings for the owner (not fixed)

### 3.1 Two readings that word a record's label differently are not paired, so the shot appears twice

The combination pairs records by label (decision 2; register `v2_two_readings`), compared after case, spaces and
dashes are normalised. On three papers the second reading worded every label differently, so **no record paired**,
and every shot entered twice:

| Paper | First reading's label | Second reading's label | Records in each | Paired |
|---|---|---|---|---|
| 7 | "391 m/s spall shot" | "Spall shot, peak free-surface velocity 391.0 m/s (shock stress 1.68 GPa)" | 7 | 0 |
| 17 | "Exp. 2010 PDV 1" | "Exp. 2010, PDV 1" | 13 | 0 |
| 25 | "Shot 1" | "Shot 1 (type I)" | 12 | 0 |

In plan v2.1's primary set, Paper 17 has 26 eligible records for 13 shots and Paper 25 24 for 12; Paper 7 has none
eligible. **Without the 32 records the second readings added on these three papers**, the primary set gives 119
records, 10 papers, 12 materials, k = −0.087 ± 0.087, p = 0.83, "not supported", against 144 records, k = −0.070 ±
0.098, p = 0.75 with them. The doubling inflates the record count; the verdict is the same. It also inflates the
extras in section 4 (diagnosed papers).

### 3.2 Three readings truncated at the output limit

3 of 28 readings (11%), on the three longest answers (Papers 13, 22 and 27, about 115,000-127,000 characters each).
The other reading of each was used alone. The held-out read uses the same limit, so a similar share may truncate there.

## 4. Stage A, round 1 and round 2 side by side

Round 1's column is round 1's readings re-assembled after fix A1 and the Paper 12 axis fix (05:09), under profile v2,
so it differs from the round 1 report's section 3. Round 2's is with the fix (as run in brackets where it differs).

**Human records with both values that the reader gives both to / agree (2%):**

| Group | Human with both | Stage A | Round 1 | Round 2 |
|---|---|---|---|---|
| Development (8) | 69 | 38 / 37 | 66 / 46 | **65 / 46** |
| Diagnosed (6) | 75 | 0 / 0 | 29 / 25 | **69 / 33** (as run 46 / 33) |

Per paper, round 1 → round 2: development P3 3/3 → 3/3; P15 6/6 → 6/6; P22 35/20 → 34/20; P27 15/10 → 15/10;
P28 7/7 → 7/7 (P7, P16, P18: no human record with both). Diagnosed P10 0 → **8/0**; P11 0 → **4/4**; P12 3/0 → 3/0;
P13 1/0 → **29/4** (as run 6/4); P17 13/13 → 13/13; P25 12/12 → 12/12.

**Core precision / recall (Stage A's scorer; reference values apart in brackets):**

| Group | Stage A | Round 1 | Round 2 | Round 2 correct / wrong / extra |
|---|---|---|---|---|
| Development | 0.95 / 0.77 | 0.54 / 0.68 (0.61 / 0.74) | 0.55 / 0.72 (0.62 / 0.78) | 567 / 112 / 352 |
| Diagnosed | 0.84 / 0.51 | 0.43 / 0.56 (0.48 / 0.59) | 0.30 / 0.62 (0.33 / 0.65) | 361 / 132 / 695 |

With the material rule (report only), development is unchanged and diagnosed 0.32 / 0.64 (0.34 / 0.67 reference apart).
**Diagnosed precision fell again**, from extras: the doubled records of Papers 17 and 25 (section 3.1), and Paper 13's
new strain rates, which are the range midpoint where the human table used the lower end (section 6).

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

## 5. Plan v2 and plan v2.1 side by side (round 2's records, with the fix; 14 papers only)

Plan v2.1 was written after round 1's results were known. Each line: eligible records, papers, materials, k ± SE, p
(one-sided). A set without SE or p is below the plan's minimums or fails inference: coefficient only.

| Set | Plan v2 | Plan v2.1 |
|---|---|---|
| **primary** | 99, 6, 7: **insufficient** | 144, 10, 12: k = **−0.070 ± 0.098, p = 0.75, not supported** |
| exclude_assigned_temperature | 15, 1, 1 | 15, 1, 1, k = −0.27 |
| drop_explosively_driven | 85, 5, 6 | 120, 9, 10, k = 0.131 ± 0.124, p = 0.16 |
| widen_band_to_600k | 104, 6, 7 | 149, 10, 12, k = −0.067 ± 0.095, p = 0.75 |
| without_most_influential_paper (P22) | 84, 5, 6 | 119, 9, 10, k = 0.131 ± 0.124, p = 0.16 |
| stated_only | **0, 0, 0 (degenerate)** | 60, 3, 4, k = −0.14 |
| drop_series_value | **0, 0, 0 (degenerate)** | 85, 7, 8, k = −0.06 |
| drop_range_midpoint | 82, 5, 5 | 127, 9, 10, k = −0.07 |
| drop_not_strictly_the_field | 85, 5, 5 | 118, 8, 9, k = −0.08 |
| drop_unverified | 99, 6, 7 | 139, 10, 12, k = −0.069 ± 0.099, p = 0.75 |
| drop_derived | 89, 5, 5 | 133, 8, 9, k = −0.08 |
| drop_reference_value | 97, 5, 5 | 144, 9, 10, k = −0.07 |
| drop_from_figure | 86, 3, 3 | 130, 7, 8, k = −0.09 |
| drop_possible_duplicate | 94, 6, 7 | 137, 10, 12, k = −0.066 ± 0.104, p = 0.73 |
| acoustic_spall_only | 99, 6, 7 | 144, 10, 12, k = −0.074 ± 0.094, p = 0.77 |
| add_outside_plausible_range | 99, 6, 7 | 145, 10, 12, k = −0.070 ± 0.098, p = 0.75 |
| keep_possible_duplicates | 99, 6, 7 | 149, 10, 12, k = −0.054 ± 0.111, p = 0.68 |
| drop_readings_disagree | (not in plan v2) | 139, 9, 11, k = −0.077 ± 0.096, p = 0.78 |
| add_average_slope | (not in plan v2) | 152, 11, 13, k = −0.057 ± 0.100, p = 0.71 |

Sets that change nothing (drop unit unverified, unit reinterpreted, by eye, cross-check disagrees, conflict) equal
the primary set under both plans.

- **Plan v2 (locked) on round 2's records is insufficient** (6 papers): 65 records are "scope not confirmed" (Paper 27's
  shots without a temperature, which plan v2 has no rule for), and values labelled `readings disagree` or `average
  slope` fall out because plan v2 does not list those labels. **Its two degenerate sets** (`stated_only`,
  `drop_series_value`) keep no record, because almost every record's material, temperature and experiment type
  carries `series value` (context values stated once for a series), as in round 1.
- **Plan v2.1, primary set:** reasons out of 408 records: 210 a value missing, 28 outside the band, 19 scope not
  confirmed, 5 possible duplicates of a material with its own records, 2 loading category. As run (without the fix):
  130 records, 9 papers, insufficient.
- **Round 1 under plan v2:** 94 records, 10 papers, k = −0.16 ± 0.13, p = 0.88, not supported (as reported).
- **Human records (14 papers), under plan v2 and v2.1 alike** (equal to plan v1): 124 records, 11 papers, 16 materials,
  k = 0.021 ± 0.074, p = 0.39, not supported; without Paper 22 (and without explosively driven tests) 106 records,
  k = 0.123 ± 0.025, p = 0.0004. Every label set equals the primary set (the human records carry no labels).
- **Without the plan** (descriptive, not the plan's test): round 2's reader records 229 with both values, 209 used,
  11 papers, k = 0.060 ± 0.082.

**Share of the slope information (plan v2.1 primary set):** reader, round 2: P22 0.60, **P13 0.18**, P27 0.04,
P28 0.04, P11 0.03, P15 0.03, P25 0.03, P17 0.02, P3 0.02, P12 0.00. Human records: P22 0.46, **P13 0.31**, P12 0.14,
P27 0.02, P28 0.02, P11 0.02, P15 0.02, P25 0.01, P17 0.00, P3 0.00, P10 0.00.

## 6. Paper 13's strain rates

Round 2 (with the fix), the strain rate used on each of Paper 13's records:

| Value | Labels | Records |
|---|---|---|
| (0.13–1.5)×10^6 s^-1 → midpoint 8.15×10^5 | series value, range midpoint, not strictly the field | 23 thick samples, and 8 figure records (possible duplicates) that inherit it |
| about 10^6 s^-1 (narrower series wins, decision 3) | series value, not strictly the field | 4 thin samples |
| derived from the sample's trace (preferred over a `not strictly the field` value, decision 6) | derived, from figure, reference value | 2 thick samples |
| none | | 47 figure records (possible duplicates) |

**The human table used the lower end (0.13×10^6) for the thick samples and 10^6 for the thin ones.** So the thin
samples agree (4 of 4) and the thick ones do not (the midpoint is 6.3 times the lower end), as the profile's rule
(range midpoint) makes them. Paper 13's share of the slope information: 0.18 of the reader's (with the fix; 0 as run),
0.31 of the human records'.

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

| Paper | Records (1st / 2nd / paired) | Fields both / agree | Filled |
|---|---|---|---|
| 3 | 11 / 11 / 11 | 283 / 257 (91%) | 2 |
| 10 | 8 / 8 / 8 | 122 / 98 (80%) | 12 |
| 11 | 4 / 4 / 4 | 76 / 64 (84%) | 8 |
| 12 | 9 / 9 / 9 | 198 / 153 (77%) | 6 |
| 15 | 6 / 6 / 6 | 120 / 96 (80%) | 0 |
| 16 | 16 / 16 / 16 | 265 / 202 (76%) | 3 |
| 18 | 3 / 3 / 3 | 70 / 65 (93%) | 0 |
| 28 | 7 / 7 / 7 | 161 / 140 (87%) | 0 |
| 7, 17, 25 | 7, 13, 12 in each / **0 paired** | — | — (section 3.1) |
| 13, 22, 27 | one reading truncated | — | — (section 3.2) |

Where a field disagrees, the first reading's value is used and both carry `readings disagree`; those values agree with
the human table 26 of 26 times (development) and 18 of 21 (diagnosed).

## 10. Each fix against what was expected

| Fix | Expected | Round 2 |
|---|---|---|
| Decision 1: possible duplicates left out where the material has its own records | about 15 left out (round 1) | 5 left out; `keep_possible_duplicates` adds 5 back |
| Decision 2: two readings combined | stop a single reading losing Papers 11's and 13's strain rates | **P11 4/4 (round 1 0)**. P13: one reading truncated; the other recorded the rate (after the bracket bug fix). **Pairing failed on P7, P17, P25** (section 3.1) |
| Decision 3: narrower series wins; caveat narrowed; a rate standing in for the strain rate recorded | P13's thin samples at 10^6, thick at the range | Done: thin 4/4 agree; thick at the midpoint, which disagrees with the human's lower end, as the rule makes it |
| Decision 4: average slope out of the primary set | P12 VA0-610 and similar out of the primary set | Done: 8 records out; `add_average_slope` gives 152 records, 11 papers |
| Decision 5: label sets act on spall strength and strain rate only | plan v2.1's `stated_only`, `drop_series_value` not degenerate | Done: 60 and 85 records (plan v2: still 0 and 0) |
| Decision 6: bare power of ten; not strictly the field used last | P10's "10^4 s^-1" read as 10^4; a trace rate preferred | Read as 10^4. **No trace rate exists for P10**: it prints a longitudinal sound speed only and its alloy (CrMnFeCoNi) has no Marsh entry, so code has no bulk sound speed; the paper's 10^4 is the only candidate. P10 8 given, 0 agree (the human table has 1.55-1.77×10^5) |
| Decision 7: labels matched by their words | P10's trace pullbacks complete its records | Done: P10's 8 records take their pullbacks from fig. 2 (`from figure`) |
| Change 7: assumed room temperature | P27's 14 shots without a temperature enter | Done: 22 values, 22 agree; P27 15 eligible; scope not confirmed 65 (plan v2) → 19 (plan v2.1) |
| A1: possible duplicate decided when the record is made | the reference values no longer hide a duplicate | In force (round 1 re-assembled, and round 2) |
| Paper 12 fig. 5a: an axis naming several quantities | σHEL no longer read as spall strength | In force; P12's spall strengths now come from its traces (`derived`), 3 given, 0 agree |

## 11. Where this leaves the freeze

The bracket bug is fixed. The pairing (3.1) and the truncation (3.2) are for the owner to decide before the freeze; no
change has been made for either. Nothing else is proposed.
