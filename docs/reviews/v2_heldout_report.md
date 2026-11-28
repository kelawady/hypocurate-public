# Reader version 2: the held-out read and the test on all 30 papers

*Wording (owner, 2026-11-28): "the reference table" is JHU's table. It is not human curation: it was built from Gemini and Claude extractions, kept where the two agreed and hand-checked only where they disagreed. Earlier versions of this document called it the "human table" and its records "human records"; code names and the locked plan files keep their old wording.*

Version 2026-11-28 v1, for the owner, before the packet. Aggregate numbers only (per-record detail stays under
`~/hc-work/spall/reads/v2_ho/` and `v2_r2v4/`).

**What ran.** The 16 held-out papers (1, 2, 4, 5, 6, 8, 9, 14, 19, 20, 21, 23, 24, 26, 29, 30), read **once** by the
frozen version 2 (fingerprint `d0bbac372ec54ca8130d88636c4b5cdb561fbd3c7d4147b22bcb40cd669274e1`, pinned in
`tests/test_reader_v2_freeze.py` before the read; the runner checked it before sending any request): two text readings
each, combined; Stage A's formula pass; figures (Stage A's saved trace readings reused, data plots and figures code
cannot read read by eye); assembled under profile v2.1. **Nothing in the reader, the profile or the plan changed after
the read; failures and wrong readings are recorded below, not fixed and not re-read.** No report script needed a fix. Report script `~/hc-work/spall/scripts/v2_report_final.py` (outside the repository), SHA-256 `cf2255b7a4c0f65f5238b43d618f387452975da365c5b3df35f906c92b9951c3`.

The development and diagnosed papers are round 2's final assembly under the same frozen version (`v2_r2v4`). **Those 14
papers shaped version 2's fixes, and plan v2.1 was written after round 1's results on them were known**; only the 16
held-out papers say how version 2 reads papers it was not developed on.

## 1. Cost

| Part (16 papers) | Cost | Hard stop |
|---|---|---|
| Text, two readings (32 requests) | $9.93 | $22 |
| Formula pass | $2.36 | $5 |
| Figures (134 figure readings; no failure) | $4.30 | $9 |
| **Read** | **$16.59** | $36 |

No stop was reached; no request failed; no reading was truncated. Ledger: $114.00 of $150 ($36.00 left). Version 2 in
all (development rounds 1 and 2 and this read): $11.62 + $17.93 + $16.59 = $46.14.

## 2. Reference-table records with both values that the reader gives both to / agree (2%)

| Group | Reference table with both | Stage A | Version 2 |
|---|---|---|---|
| Development (8) | 69 | 38 / 37 | 64 / 49 |
| Diagnosed (6) | 75 | 0 / 0 | 69 / 33 |
| **Held out (16)** | **54** | **38 / 31** | **39 / 31** |

**On the held-out papers version 2 gives both values to one record more than Stage A and agrees on the same 31.** Per
held-out paper (reference table with both: Stage A given/agree → version 2 given/agree): P14 5: 5/5 → 5/5; P23 12: 12/12 →
12/12; P24 15: 15/14 → 15/14; P2 18: 6/0 → 6/0; P1 4: 0/0 → 1/0; the other 11 held-out papers have no reference-table record with
both values. Paper 2's 6 disagree on the strain rate: the reference table has about 1.1-1.2×10^6 s⁻¹; version 2 uses rates
derived from the traces (3.6-14×10^4, several by the average slope) or the paper's "about 10^5" labelled `not strictly
the field`.

## 3. Core precision and recall (Stage A's scorer)

| Group | Stage A | Version 2 | Version 2, possible duplicates set aside | Version 2 correct / wrong / missing / extra |
|---|---|---|---|---|
| Development | 0.95 / 0.77 | 0.58 / 0.72 | 0.71 / 0.72 | 574 / 109 / 110 / 303 |
| Diagnosed | 0.84 / 0.51 | 0.36 / 0.62 | 0.73 / 0.62 | 361 / 127 / 95 / 506 |
| **Held out** | **0.87 / 0.56** | **0.37 / 0.56** | **0.65 / 0.53** | 746 / 104 / 480 / 1195 |

On the held-out papers version 2's recall equals Stage A's (746 correct values each) and its precision is far lower:
1,195 extra core values, most on records made from figure points (possible duplicates: Papers 4 162, 1 134, 21 105,
2 103, 6 92, 23 63) and 185 on Paper 29's own records. With possible duplicates set aside precision is 0.65 and recall
0.53 (36 correct values were on possible-duplicate records).

## 4. Accuracy by label, at 2%, 5% and 10% (values used on paired records; values: agree 2% / 5% / 10%)

| Label | Development | Diagnosed | Held out |
|---|---|---|---|
| (no label) | 438: 412 / 416 / 416 | 371: 371 / 371 / 371 | 596: 595 / 596 / 596 |
| series value | 865: 793 / 844 / 857 | 576: 506 / 517 / 517 | 1302: 1199 / 1230 / 1244 |
| derived | 255: 217 / 250 / 251 | 58: 27 / 40 / 40 | 197: 168 / 183 / 187 |
| possible duplicate | 9: 6 / 7 / 8 | — | 148: 130 / 143 / 148 |
| unit unverified | — | — | 138: 138 / 138 / 138 |
| reference value | 68: 0 / 66 / 67 | 23: 0 / 6 / 16 | — |
| range midpoint | 39: 9 / 27 / 39 | 27: 3 / 3 / 3 | 51: 10 / 10 / 10 |
| readings disagree | 58: 49 / 53 / 53 | 49: 22 / 23 / 23 | 46: 40 / 40 / 45 |
| unit reinterpreted | 32: 18 / 32 / 32 | — | 53: 46 / 48 / 51 |
| not strictly the field | — | 42: 8 / 8 / 8 | 37: 35 / 35 / 35 |
| from figure | 22: 12 / 13 / 13 | 7: 0 / 1 / 1 | 31: 8 / 13 / 19 |
| unverified | 20: 19 / 20 / 20 | — | 29: 29 / 29 / 29 |
| conflict | 23: 18 / 18 / 18 | 43: 43 / 43 / 43 | 6: 6 / 6 / 6 |
| assumed room temperature | 22: 22 / 22 / 22 | — | 5: 5 / 5 / 5 |
| method: corrected | 14: 14 / 14 / 14 | — | — |
| by eye | 12: 1 / 3 / 4 | — | 3: 2 / 3 / 3 |
| cross-check disagrees | — | 2: 0 / 0 / 0 | 6: 0 / 2 / 4 |
| average slope | 1: 0 / 0 / 0 | 1: 0 / 0 / 0 | 4: 0 / 0 / 0 |

On the held-out papers no value used carried `reference value` (no reference value was used on a paired record).

## 5. How the two readings paired and agreed (held-out papers), and truncation

| Paper | Records 1st / 2nd | Exact label | Label, punctuation ignored | Matcher | Safety net | Unpaired | Fields both / agree | Filled |
|---|---|---|---|---|---|---|---|---|
| 1 | 27 / 27 | 27 | 0 | 0 | 0 | 0 | 365 / 332 (91%) | 67 |
| 2 | 19 / 19 | 19 | 0 | 0 | 0 | 0 | 309 / 290 (94%) | 20 |
| 4 | 3 / 3 | 3 | 0 | 0 | 0 | 0 | 58 / 46 (79%) | 0 |
| **5** | 8 / 8 | 0 | 0 | 0 | 0 | **8** | — | — |
| **6** | 7 / 7 | 0 | 0 | 3 | 0 | **4** | 36 / 28 (78%) | 29 |
| 8 | 3 / 3 | 3 | 0 | 0 | 0 | 0 | 72 / 63 (88%) | 0 |
| 9 | 5 / 5 | 5 | 0 | 0 | 0 | 0 | 105 / 80 (76%) | 0 |
| 14 | 5 / 5 | 5 | 0 | 0 | 0 | 0 | 125 / 110 (88%) | 0 |
| 19 | 6 / 6 | 0 | 4 | 2 | 0 | 0 | 124 / 104 (84%) | 0 |
| 20 | 4 / 4 | 4 | 0 | 0 | 0 | 0 | 87 / 75 (86%) | 0 |
| 21 | 10 / 10 | 10 | 0 | 0 | 0 | 0 | 180 / 135 (75%) | 20 |
| 23 | 13 / 13 | 13 | 0 | 0 | 0 | 0 | 271 / 210 (77%) | 26 |
| 24 | 16 / 16 | 16 | 0 | 0 | 0 | 0 | 350 / 285 (81%) | 1 |
| **26** | 2 / 4 | 1 | 0 | 1 | 0 | **2** | 29 / 26 (90%) | 3 |
| 29 | 5 / 5 | 0 | 0 | 5 | 0 | 0 | 73 / 58 (79%) | 8 |
| 30 | 14 / 14 | 14 | 0 | 0 | 0 | 0 | 312 / 298 (96%) | 32 |

**No reading was truncated** (all 32 ended normally). Development and diagnosed papers: round 2 report v4, section 2
(every record paired; no truncation after the re-read).

**Failures recorded, not fixed:**
1. **Paper 5: no record paired.** The readings name the material differently: "Mo shot 1" against "Molybdenum shot 1
   of 4". The matcher needs every word of one label in the other (the symbol "Mo" is not the word "Molybdenum"; "of"
   is not in the shorter label); the safety net needs a spall strength and a strain rate on both. Each of the 8
   records is in the records twice.
2. **Paper 6: 4 records unpaired** ("~375 m/s in-situ spall" against "~375 m/s spall experiment (Fig. 1, blue)": the
   words "in", "situ" are not in the other label). Those shots are in the records twice.
3. **Paper 26: 2 records unpaired** (the second reading gave 4 records, the first 2).
4. **Paper 2's strain rates** disagree with the reference table on all 6 records with both (section 2).
5. **Extra values** on figure records and on Paper 29 (section 3).

## 6. The test on all 30 papers

**The reader's test is not blind:** 11 of the 14 papers informative in the reference-table records are development or diagnosed
papers, which version 2's fixes followed; **plan v2.1 was written after round 1's results on the 14 papers were
known**. Plan v1 applies to Stage A's reader records (its own reader) and the reference-table records; plans v2 and v2.1 to
version 2's records and the reference-table records (the reference-table records carry no labels, so plans v1, v2 and v2.1 give them the
same result). Each line: eligible records, papers, materials, k ± SE, p (one-sided, k > 0). A set without SE or p is
below the plan's minimums or fails inference: coefficient only.

**Primary sets:**

| Records | Plan v1 | Plan v2 | Plan v2.1 |
|---|---|---|---|
| Reader (Stage A under v1; version 2 under v2, v2.1) | 62, 7, 7: **insufficient** | 16, 3, 3: **insufficient** | 178, 17, 21: k = **−0.037 ± 0.122, p = 0.62, not supported** |
| Reference table | 157, 14, 19: k = 0.059 ± 0.072, p = 0.21, not supported | the same | the same |

**Without the plan** (descriptive, not the plan's test): Stage A's reader records 81 with both values, 8 papers,
k = 0.074 ± 0.080; version 2's 297 with both, 276 used, 23 papers, k = 0.014 ± 0.056; reference table 198, 16 papers,
k = 0.009 ± 0.070.

**Every set, reader records:**

| Set | Plan v1 (Stage A) | Plan v2 (version 2) | Plan v2.1 (version 2) |
|---|---|---|---|
| primary | 62, 7, 7 | 16, 3, 3 | 178, 17, 21, k = −0.037 ± 0.122, p = 0.62 |
| add_figure_by_eye (v1) | 62, 7, 7 | — | — |
| stated_only | 59, 6, 6 | 0, 0, 0 (degenerate) | 63, 6, 7, k = −0.043 ± 0.146, p = 0.61 |
| exclude_assigned_temperature | 12, 1, 1 | 0, 0, 0 | 17, 2, 2, k = −0.43 |
| drop_explosively_driven | 50, 6, 6 | 16, 3, 3 | 154, 16, 19, k = 0.067 ± 0.136, p = 0.31 |
| widen_band_to_600k | 64, 7, 7 | 16, 3, 3 | 183, 17, 21, k = −0.036 ± 0.119, p = 0.62 |
| without_most_influential_paper (P22) | 50, 6, 6 | 11, 2, 2 | 153, 16, 19, k = 0.067 ± 0.136, p = 0.31 |
| drop_series_value | — | 0, 0, 0 (degenerate) | 98, 12, 13, k = 0.053 ± 0.136, p = 0.35 |
| drop_range_midpoint | — | 16, 3, 3 | 151, 17, 18, k = −0.037 ± 0.126, p = 0.62 |
| drop_not_strictly_the_field | — | 16, 3, 3 | 138, 15, 16, k = −0.049 ± 0.136, p = 0.64 |
| drop_unit_reinterpreted | — | 16, 3, 3 | 175, 16, 20, k = 0.024 ± 0.116, p = 0.42 |
| drop_derived | — | 8, 2, 2 | 153, 12, 16, k = 0.020 ± 0.132, p = 0.44 |
| drop_reference_value | — | 16, 3, 3 | 178, 17, 21, k = −0.042 ± 0.133, p = 0.62 |
| drop_from_figure | — | 0, 0, 0 | 151, 11, 15, k = 0.018 ± 0.131, p = 0.45 |
| drop_possible_duplicate | — | 16, 3, 3 | 170, 17, 21, k = −0.033 ± 0.126, p = 0.60 |
| add_outside_plausible_range | — | 16, 3, 3 | 180, 18, 22, k = −0.06 |
| keep_possible_duplicates | — | 16, 3, 3 | 195, 18, 22, k = −0.020 ± 0.123, p = 0.57 |
| drop_readings_disagree | — | (not in plan v2) | 141, 15, 16, k = −0.115 ± 0.118, p = 0.83 |
| add_average_slope | — | (not in plan v2) | 191, 20, 24, k = −0.016 ± 0.120, p = 0.55 |

Sets equal to the primary set under plan v2.1 (drop unit unverified, unverified, by eye, cross-check disagrees,
conflict, acoustic spall only) are left out of the table. Plan v2.1's primary set, reasons out of 841 version 2 records:
604 a value missing, 33 outside the band, 17 possible duplicates of a material with its own records, 7 scope not
confirmed, 2 loading category.

**Every set, reference-table records** (plans v1, v2 and v2.1 alike): every set equals the primary set (157, 14, 19, k = 0.059 ±
0.072, p = 0.21) except **without explosively driven tests, the same as without Paper 22: 139, 13, 17, k = 0.146 ±
0.029, p = 0.0001**, and widen the band to 600 K: 163, 15, 20, k = 0.060 ± 0.071, p = 0.21.

**Plan v2 (locked) on version 2's records is insufficient** (3 papers): every paper is now read twice and paired, so
many context values carry `readings disagree`, a label plan v2 does not list, and its label rules act on every field;
its sets `stated_only` and `drop_series_value` keep no record.

**Share of the slope information (primary sets):**

| Records | Shares |
|---|---|
| Stage A, plan v1 (insufficient) | P22 0.42, P23 0.36, P24 0.15, P28 0.04, P15 0.03, P3 0.00, P14 0.00 |
| Version 2, plan v2 (insufficient) | P28 0.71, P3 0.29, P30 0.00 |
| Version 2, plan v2.1 | P22 0.39, **P23 0.24**, **P24 0.10**, P13 0.10, **P1 0.04**, P27 0.03, P28 0.03, P11 0.02, P15 0.02, **P29 0.01**, P3 0.01, P25 0.01, P17 0.01, **P14 0.00**, P7 0.00, P12 0.00, **P30 0.00** |
| Reference table (all plans) | P22 0.35, P13 0.24, **P23 0.16**, P12 0.11, **P24 0.07**, P27 0.02, P28 0.02, P11 0.01, P15 0.01, P25 0.01, P17 0.00, P3 0.00, **P14 0.00**, P10 0.00 |

(Held-out papers in bold.) Under plan v2.1, held-out papers carry 0.39 of version 2's slope information and 0.23 of the
reference-table records'.

## 7. In short

- On the held-out papers version 2 reads the reference-table records with both values no better than Stage A (39 / 31 against
  38 / 31): the gains on the development and diagnosed papers came from fixes designed on them.
- It adds many values the reference table has no counterpart for, mostly on records made from figure points.
- Three held-out papers have records the two readings did not pair (Papers 5, 6, 26), so those shots are in the records
  twice.
- The test on all 30 papers: version 2's records under plan v2.1, 178 records, 17 papers, k = −0.037 ± 0.122, not
  supported; the reference-table records, k = 0.059 ± 0.072, not supported; neither blind for the reader.

All outcomes are stated for the sources searched.
