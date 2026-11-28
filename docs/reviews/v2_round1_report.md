# Reader version 2: development round 1, report

*Wording (owner, 2026-11-28): "the reference table" is JHU's table. It is not human curation: it was built from Gemini and Claude extractions, kept where the two agreed and hand-checked only where they disagreed. Earlier versions of this document called it the "human table" and its records "human records"; code names and the locked plan files keep their old wording.*

Version 2026-11-28 v1, for the owner. The 14 development and diagnosed papers only; no held-out paper read. Aggregate
numbers only (per-record detail stays under `~/hc-work/spall/reads/v2_r1/`). **The fixes followed the Stage A diagnosis
of these 14 papers, so these results are expected by construction and say nothing yet about unseen papers.** No code
was changed in response to these results; no second round started.

## 1. Cost and what went wrong in the run

| Part | Cost | Hard stop |
|---|---|---|
| Text re-read (14 papers) | $6.03 | $15 |
| Formula pass (Stage A's, frozen, profile v1) | $2.43 | $5 |
| Figures (116 figures read: data plots re-read, 15+ figures by eye; traces' saved readings reused) | $3.16 | $9 |
| **Round** | **$11.62** | $29 |

Ledger: $79.48 of $150 ($70.52 left). No stop was reached.

**Went wrong in the run:** the round runner (a script outside the repository) did not create the figure crops' scratch
folder, so the first figures pass failed on all 80 figures that needed a reading, before any request was sent ($0).
The folder was created and only the figures part re-run; the text and formula readings were not touched.

## 2. Reference-table records with both values that the reader gives both to, and how many agree (2%)

| Group | Reference-table records with both | Stage A gives / agree | Version 2 gives / agree |
|---|---|---|---|
| Development (8) | 69 | 38 / 37 | **66 / 46** |
| Diagnosed (6) | 75 | 0 / 0 | **29 / 25** |

Per paper (gives/agree): development: P3 3/3 → 3/3; P15 6/6 → 6/6; P22 22/21 → 35/20; P27 0/0 → 15/10; P28 7/7 → 7/7
(P7, P16, P18: no reference-table record with both). Diagnosed: P17 0 → 13/13; P25 0 → 12/12; P12 0 → 3/0; P13 0 → 1/0;
P10 0 → 0; P11 0 → 0.

## 3. Core precision and recall (Stage A's scorer; version 2 pairs the paper's own records first)

| Group | Stage A precision / recall | Version 2 precision / recall | Version 2 correct / wrong / missing / extra |
|---|---|---|---|
| Development | 0.95 / 0.77 | **0.54 / 0.68** | 537 / 153 / 103 / 297 (Stage A 614 / 12 / 167 / 18) |
| Diagnosed | 0.84 / 0.51 | **0.39 / 0.56** | 325 / 97 / 161 / 406 (Stage A 298 / 56 / 229 / 0) |

**Precision fell.** By cause (core fields):
- **Extra values from new records** made from figure points that matched no record (`possible duplicate`): P13 51,
  P12 35, P17 37, P3 10, P28 8 new records; the reference table has no counterpart for them.
- **Material names:** this reading gives Paper 22's materials as "AD1" and "Mg95" (the reference table "Al-AD1",
  "Mg-Mg95"), and similar short names on Papers 7, 13, 17, 18, 25, 28: about 100 material values count as wrong. The
  reading instruction (unchanged from Stage A) asks for the paper's own short name.
- **Reference values against the reference table:** the reference table's bulk sound speeds for these materials differ from
  Marsh's c₀ by 2-4% (see section 4); the pullbacks code back-calculates from them inherit the gap (P22: 34 wrong).
- **Strain rates as a range midpoint** (P22 magnesium) and Paper 27's series spall strength (section 6).

## 4. Accuracy by label (each value used on a paired record, against the reference table; 2%)

| Label | Development values / agree | Diagnosed values / agree |
|---|---|---|
| (no label) | 444 / 420 | 342 / 342 |
| series value | 824 / 755 | 406 / 370 |
| derived | 244 / 204 | 28 / 9 |
| not strictly the field | 215 / 170 | 185 / 177 |
| reference value | 72 / 1 (all **mapped**: Paper 22) | 35 / 0 (all **exact name**: Papers 13, 25) |
| unverified | 43 / 39 | 16 / 16 |
| unit reinterpreted | 32 / 18 | — |
| unit unverified | 2 / 2 | 52 / 40 |
| conflict | 23 / 22 | 4 / 4 |
| from figure | 23 / 12 | 7 / 0 |
| method: corrected | 11 / 11 | — |
| by eye | 10 / 1 | — |
| possible duplicate | 7 / 6 | — |
| cross-check disagrees | — | 2 / 0 |
| **range midpoint** | **12 / 0; all 12 disagreements: the reference table used the lower end** (Paper 22) | 3 / 3 |

Reference values used in records: 55 mapped (Paper 22: 32 to ALUMINUM, 1100; 23 to MAGNESIUM), 36 exact name
(Paper 13's 6061: 14; Paper 25's 304: 22). None of Paper 13's commercially pure aluminium mapped: the reading recorded
no purity for those records.

## 5. Plan v2 and the four runs (these 14 papers only; the 30-paper test waits for the held-out read)

| Run | Eligible | Papers | k (log-log) | Verdict |
|---|---|---|---|---|
| Reader v2 records, plan v2 | 94 | 10 | −0.16 ± 0.13 (p 0.88) | not supported |
| Reader v2 records, no plan (descriptive) | 145 | 11 | 0.003 | none (descriptive) |
| Reference-table records, plan v2 | 124 | 11 | 0.021 ± 0.074 (p 0.39) | not supported |
| Reference-table records, no plan (descriptive) | 144 | 11 | 0.051 ± 0.051 | none (descriptive) |
| Stage A reader records, plan v1 (beside) | 28 | 4 | — | insufficient |
| Reference-table records, plan v1 (beside) | 124 | 11 | 0.021 ± 0.074 (p 0.39) | not supported |

Reference-table records under plan v2 give exactly plan v1's results, as the plan said they would. On these 14 papers alone both
the reference-table and the reader records give "not supported"; these are not the 30-paper results.

**Informative papers:** reference-table records, plan v1: 11 (3, 10, 11, 12, 13, 15, 17, 22, 25, 27, 28). Stage A reader, plan
v1: 4 (3, 15, 22, 28). Reader v2, plan v2: **10** (3, 7, 11, 12, 15, 16, 17, 22, 25, 28): gained 11, 12, 17, 25 and,
through values the reference table does not have, 7 and 16; not 10, 13, 27.

**What drives the reader's slope:** Paper 22. Without it (`without_most_influential_paper`, also `drop_explosively_driven`)
k = +0.017 ± 0.29 on 79 records, 9 papers. About 36 of the 94 eligible records have no reference-table record with both values to
compare with; most use strain rates code derived from trace unloading (Papers 3: 8, 7: 4, 16: 4, 18: 3, 11: 4, 28: 2,
25: 6), which no reference-table value checks.

Sensitivity sets (eligible, k): drop_derived 56, −0.14; drop_possible_duplicate 79, −0.10; drop_not_strictly_the_field
50, −0.10; drop_reference_value 87, −0.17; drop_by_eye 86, −0.18; acoustic_spall_only 94, −0.17; **stated_only 0;
drop_series_value 3**: almost every record's material, temperature and experiment type carry `series value`, so the
sets that drop that label (or every label) drop values eligibility needs.

## 6. What each fix recovered against what the plan expected (reference-table records with both values)

| Fix | Expected (plan) | Round 1 | Why the difference |
|---|---|---|---|
| 1 Units | 29 (P11 4, P17 13, P25 12) | **25** (P17 13/13, P25 12/12) | P11: this reading recorded no strain rate at all (Stage A's did; on Stage A's reading the fix recovered 4/4) |
| 2 Series values | 29 (P13) | **0** (P13 1 given, 0 agree) | this reading recorded no loading rate for Paper 13's shots |
| 4 Conflicts and formulas | 15 (P27) | **15 given, 10 agree** | 5 use Table 4's series 5.5 GPa where no per-shot value exists (also labelled, wrongly, `not strictly the field`) |
| 3 Quote search | 0 | 13 P22 magnesium strain rates now given | all range midpoints; the reference table used the lower end |
| 5 Figures | 0-17 (P10 8, P12 9) | **P10 0; P12 3 given, 0 agree** | Paper 12's derived strain rates are 2-9 times below the reference-table values; P10 none matched |
| 6 Reference | 0 directly | 91 values filled; 1 of 107 paired values agrees | the reference table's sound speeds for these materials are not Marsh's (2-4% apart) |
| 7 Stage A bugs | 0 | no figure failed (116 read) | — |

## 7. Problems found (for the owner; nothing changed)

1. **Reading variance:** Papers 11 and 13 lost their strain rates in this reading (one reading per paper).
2. **`not strictly the field` is over-used** by the reader: about 400 values (Paper 12 on every constant; Paper 27's
   spall strengths; Paper 22's strain rates), not only Paper 13's loading rate.
3. **A bug in my code:** a new record from a figure that also got a reference value is not recognised as a possible
   duplicate (the check asks that every value carry the label; reference values carry only theirs). So the duplicate
   rule and the report's pairing miss them: Paper 25's 6 such records are in the primary set; 16 on Paper 22.
4. **The label sets that drop `series value`** are degenerate as defined (section 5).
5. **Paper 27 is not informative:** its 15 records carry no initial temperature while the paper reports tests at other
   temperatures, so the band rule marks them "scope not confirmed".
6. **Strain rates derived from traces** enter the test on records with no reference-table strain rate; on Paper 12, where a
   reference-table value exists, they are 2-9 times lower.
7. **Material short names** count as wrong against the reference table (section 3).
