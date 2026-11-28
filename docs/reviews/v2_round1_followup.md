# Reader version 2, round 1 follow-up: fixes A, checks B, proposal C

*Wording (owner, 2026-11-28): "the reference table" is JHU's table. It is not human curation: it was built from Gemini and Claude extractions, kept where the two agreed and hand-checked only where they disagreed. Earlier versions of this document called it the "human table" and its records "human records"; code names and the locked plan files keep their old wording.*

Version 2026-11-28 v1, for the owner. No model call; nothing changed in response to the checks. The 14 development and
diagnosed papers only; aggregate numbers (per-record detail under `~/hc-work/spall/`).

## A. Fixes

**A1, duplicate recognition (code, `v2/records.Record2.possible_duplicate`; regression test).** Whether a record is a
possible duplicate is now decided when it is made: every value it came in with carries the label. Reference values that
code adds later no longer hide it. Re-assembled at no cost: possible duplicates per paper now 13: 55, 12: 35, 17: 37,
22: 21, 25: 10, 3: 10, 28: 8, 10: 4, 11: 4, 15: 3. The reader's plan v2 primary set is unchanged (94 records): none of
the newly recognised duplicates has both values within 2% of an eligible record.

**A2, material names in scoring (report only; register `v2_scoring_material_names`).** Rule: a reader's material name
and the reference table's count as the same when, lower-cased with spaces and punctuation removed, they are equal, or equal
once a leading element symbol or element name is removed from either ("AD1" and "Al-AD1"; "Mg95" and "Mg-Mg95").

**A3, reference values apart (report only; register `v2_scoring_reference_apart`).** A used value that is a reference
value, or derived from one, is scored in its own group, outside core.

| Core precision / recall | Development | Diagnosed |
|---|---|---|
| Stage A | 0.95 / 0.77 | 0.84 / 0.51 |
| Stage A, material rule | 0.95 / 0.77 | 0.87 / 0.53 |
| v2 (as reported) | 0.54 / 0.68 | 0.39 / 0.56 |
| v2, material rule | 0.58 / 0.72 | 0.41 / 0.58 |
| v2, reference-based apart | 0.61 / 0.74 | 0.43 / 0.59 |
| **v2, both** | **0.65 / 0.79** | **0.44 / 0.61** |
| Reference-based values (own group) | 1 correct, 71 wrong, 38 extra | 0 correct, 35 wrong, 32 extra |

What remains of the precision gap is mostly the extra values of new figure records (B3).

## B. Checks (numbers only)

**B1. Trace-derived strain rate against the paper's stated strain rate.** Only 4 papers have records with both (27
records). Ratio derived / stated:

| Paper | Records | Steepest slope (code's measurement) | Average slope (vision, peak to minimum) |
|---|---|---|---|
| 15 | 6 | 5: median 0.62 (0.49-0.70) | 6: median 0.39 (0.28-0.50) |
| 22 | 1 | — | 1: 0.47 |
| 27 | 15 | 12: median 1.04 (0.97-1.12) | 15: median 0.81 (0.56-1.12) |
| 28 | 5 | — | 5: median 0.85 (0.72-0.94) |
| **All** | 27 | **17: median 1.00; 12 within 25%, 3 within 2%** | **27: median 0.74; 13 within 25%, 2 within 2%** |

**B2. Marsh c₀ against Marsh's zero-pressure row (ssp).** The ssp rows were read from the page images for this check
(not added to the table): Co 4.529, Cu 3.927, Fe 4.595, Mg 4.440, Mo 5.033, Ni 4.523, Ag 3.176, V 5.307, Al 1100 5.234,
Al 6061 5.266, AZ31B 4.482, 304 4.507 km/s; Nb has no ssp row (its table starts at U_p = 0.496).
- Against the bulk sound speeds the papers print (3 materials, 4 values): c₀ closer for 3 (Al 1100, V twice), ssp for 1 (Cu).
- Against the reference table (17 material values): c₀ closer for 9, ssp for 8; each within 2% for 8. The reference table's
  value for Paper 13's 1060, pure Al and 6061 (5,770 m/s) is 7-9% from both.
- **Neither is consistently closer.**

**B3. The new figure-point records (187).** Judged by their values against the paper's own records (within 5%) and by
the legend and caption:
- (a) **shots already in the paper's tables: about 166**: Paper 13 all 55 (49 match by value; the rest by legend), Paper
  17 all 37, Paper 22 all 21 (15 by value; the rest are traces of tabled shots, labelled by temperature or "#38"),
  Paper 3 all 10 (fig. 4, 7, 8: 1100-O data of this work, whose shots are in Table III), Paper 28 all 8, Paper 25 all
  10, Paper 11 all 4, Paper 15 all 3, Paper 10 all 4 (traces), Paper 12 14 (fig. 4b, 4c, 8; pre-strain series).
- (b) **data from other works:** none among the new records (series the legend or caption marks as other works were
  already set aside). Paper 12 fig. 5c's 11 points mix this paper's and Ref. 8's, by its caption.
- (c) **this paper's own data found only in a figure:** none clearly. Paper 12 fig. 5a's 10 points are σHEL values read
  as spall strength: the axis title names both quantities and code's axis rule maps it to spall strength.
- Why they did not match: their labels name a series or a condition ("1st H-charged", "PDV 1", "type II", "20°C",
  "13.6 GPa"), not a sample ID; or a printed quantity fits several records.

**B4. Paper 27's temperature.** The paper states a test temperature for one shot only (FY18-30, 73 °C, in a table
footnote) and nothing for the other 14. The reading recorded that one value and answered "non-ambient test: yes" with
that quote. Plan v1's temperature rule (kept by plan v2) assigns room temperature only when a paper states none for any
record and reports no non-ambient test, so the other 14 are "scope not confirmed". The reading did what the paper says;
the reference table assigns room temperature by decision.

**B5. Reading variance: a union of this reading and Stage A's** (records matched by label; a field missing from one
filled from the other; a record only in Stage A's reading added). Reference-table records with both values, gives / agree:

| | Development | Diagnosed |
|---|---|---|
| Round 1 | 66 / 46 | 29 / 25 |
| Union | 64 / 43 | 32 / 29 |

The union recovers Paper 11 (0 → 4/4); it loses on Paper 22 (35/20 → 33/17: the added values bring conflicting
candidates); Paper 13 gains nothing (neither reading recorded its loading rates).

**B6. "Not strictly the field".** The reader wrote a caveat on 655 values (100 distinct texts). The quote shows the paper
saying the quantity is not strictly the field on **14**: Paper 10's model-imposed strain rate (8) and load (2), Paper
7's "impact velocities" that the text calls average peak free-surface velocities (4). Arguable: 8 (Paper 17, "spall at
interface"). The other ~633 are notes on provenance ("taken from literature", "calculated by the paper"), averaging,
assignment, units or method ("acoustic approximation"), not statements that the quantity is a different one.

**B7. Paper 10: why nothing matched.**
- Strain rate: the reader recorded the paper's model-imposed rate "10^4 s^-1" (correctly caveated). Stage A's number
  parser reads a bare power of ten followed by a unit as 10, so the value is outside the plausible range and not used.
  Even read as 10⁴, it is not the reference table's value (1.61-1.77 × 10⁵).
- Spall strengths: all 8 read and stated.
- Traces: labelled "1st H-charged" etc., the records "H-charged, 1st": the third matching step counts only tokens with
  letters and digits ("1st", which fits two records), so no match; four new records.

## C. Proposal (not applied): plan v2.1's label sets

**Reason.** In plan v2 a set that drops a label drops every value carrying it. Almost every record's material,
temperature and experiment type now carry `series value`, so `stated_only` keeps 0 records and `drop_series_value` 3.
**Proposal:** a sensitivity set's tags and labels act only on the outcome and predictor values (spall strength and strain
rate, inherited labels included, so values derived from a labelled input are still dropped); other fields use the primary
set's tags and labels. Plan v2 stays locked and reported as it is; v2.1 would be shown beside it.

| Set | Plan v2 | Plan v2.1 (proposal) |
|---|---|---|
| primary | 94 records, 10 papers, k −0.162 ± 0.128 | the same |
| stated_only | **0** | 19 records, 3 papers, k −0.204 |
| drop_series_value | **3** records, 1 paper | 53 records, 7 papers, k −0.135 |
| every other set | as plan v2 | the same as plan v2 |
