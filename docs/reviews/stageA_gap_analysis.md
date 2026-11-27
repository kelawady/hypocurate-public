# Stage A: where the human-curated table got the strain rates and spall strengths we lack (development papers)

Version 2026-11-27 v1. For the owner. Diagnosis only: no code, frozen tool, plan or reported number changes; any rule
change that follows is a separate version 2, decided by the owner. Scope: the 8 development papers (3, 7, 15, 16, 18,
22, 27, 28); no test paper was opened. Aggregate counts and locations only; no per-record values of the human table
(the per-record detail is in `~/hc-work/spall/gap/`).

## 1. What was compared

Every human-table record of the 8 papers with a strain rate or a spall strength, against configuration C's final
reading (text + named formulas + figures; `reads/c_pass_dev_final`), paired by the frozen scorer. A **gap** is a human
value where C's paired record has no used value of that field (none, or candidates that code refused or could not
choose between), or where no reader record was paired.

**35 gaps, in two papers only:** Paper 22 (15 strain rates, 1 spall strength) and Paper 27 (3 strain rates, 16 spall
strengths). On the other six development papers, C has a used value for every strain rate and spall strength the human
table gives (whether right or wrong is A11's subject, not this one).

## 2. Counts per category

| Category | Strain rate | Spall strength |
|---|---|---|
| 1. Stated once for a loading condition, series or paper, applied by the curators to every shot | **17** (Paper 22: 14; Paper 27: 3) | 0 |
| 2. Stated for that shot in text or a table; our reader missed it or code refused it | 0 | 0 |
| 3. Shown only in a figure | 0 | 0 |
| 4. Calculated by a formula from values the paper prints | 0 | **16** (Paper 27) |
| 5. Calculated by a formula needing a constant the paper does not print | 0 | 0 |
| 6. Not found in the paper: an assumed or outside value | 0 | 0 |
| 7. Could not be determined | 0 | 0 |
| Not a reader gap: read and used by C, but the scorer did not pair the record (the human table's label differs from the paper's) | 1 (Paper 22) | 1 (Paper 22) |
| **Total** | **18** | **17** |

### By paper and what our reader did

**Paper 22, strain rate, category 1 (14).**
- *Magnesium, 13 shots of Table III* (elevated temperatures; the human table labels 6 of them "Ma-1-…" for the paper's
  "Ma-t-…"). Source: one sentence for the whole set, page 6, Section V.B: "a strain rate on unloading of approximately
  8–9×10⁴ s⁻¹". The curators took the lower end, 8×10⁴, for every shot. **Our reader applied the same sentence to all
  13 records, and code refused it:** status "number not in quote", because the reader's quote ended before the number
  ("… a strain rate on unloading of approxi"), so the number could not be found in it. (The reader's own text of the
  value, "approximately 8–9×10^4", was right.)
- *Aluminium, Al-t-27 (1).* Table I gives this shot impact condition b (2 mm aluminium impactor at 1250 m/s, 10.4 GPa)
  and no strain rate. Table II states 0.47×10⁵ s⁻¹ for Al-t-24 under the same impact conditions (page 5). The curators
  carried that shot's value over to Al-t-27. **Our reader gave Al-t-27 no strain rate:** the paper states none for it.

**Paper 27, strain rate, category 1 (3).** Source: page 12, "approximately 1.1×10⁵/s for the small experiments and
6×10⁴/s for the large", from half the slope of the unloading trace. The curators applied it to every shot of each
configuration. **Our reader applied it to the other shots but not to FY16-33, FY16-34 and FY17-17**; Table 2 marks all
three with its footnote a, "No spall, so this value is not incorporated into the average pullback signal". So the
human table gives a strain rate (and, for FY17-17, a spall strength) to shots the paper says did not spall; the reader
did not. (Why the reader skipped them is my inference from the footnote; UNVERIFIED.)

**Paper 27, spall strength, category 4 (16).** Source: no per-shot spall strength is printed. Table 4 gives one row for
AF9628 with two values, 5.5 GPa by the acoustic approximation and 6.8 GPa corrected (Romanchenko and Stepanov). Each
human value equals the plain acoustic form ½ ρ₀ c_B Δu_pb within 2%, from the shot's pullback (Table 2, printed per
shot), the density (7.77 g/cm³, printed, page 3) and the bulk sound speed (4.605 km/s, printed as calculated from the
measured longitudinal and shear speeds, page 3). All inputs are printed. **Our reader put both Table 4 values on every
record**; they disagree beyond the tolerance, so code used neither (a conflict). The formula pass did not calculate a
per-shot value; that it held back because the records already carried stated spall strengths is my inference
(UNVERIFIED).

**Paper 22, not a reader gap (1 strain rate, 1 spall strength).** Table IV states both for shot Ma-t-39 (page 7).
C read and used them; the human table labels the shot "Ma-1-39", so the scorer did not pair the two records.

### One example per category found

| Category | Example and location |
|---|---|
| 1 | Paper 22, magnesium temperature series: "a strain rate on unloading of approximately 8–9×10⁴ s⁻¹" (page 6, Section V.B), applied to every shot of Table III |
| 4 | Paper 27, every shot: ½ ρ₀ c_B Δu_pb with Δu_pb from Table 2, ρ₀ and c_B from page 3 |
| Pairing | Paper 22, Ma-t-39 in Table IV (page 7), "Ma-1-39" in the human table |

Categories 2, 3, 5, 6 and 7 have no case among the development papers' gaps. The values the text-only reading saw only
in figures (17) were recovered by the figure pass (15) or used otherwise, so none is a gap here.

## 3. The constants: printed or not (density, bulk sound speed, longitudinal sound speed)

Each distinct value the human table gives for a material in a paper, searched in the paper's text (as printed, or
the same number in another unit, within 0.5% for rounding), each hit checked in context:

| | Distinct values | Printed in the paper | Not printed |
|---|---|---|---|
| Density | 11 | 11 | 0 |
| Bulk sound speed | 11 | 7 | 4 |
| Longitudinal sound speed | 11 | 8 | 3 |

- **Printed with a wrong unit:** Paper 22 prints magnesium's density as "1.738 kg/m3" (the table has 1.738 g/cm³), the
  same slip as Papers 1 and 2 (A9 diagnosis). Paper 7 prints its density as 1773.75 kg/m³ (the table rounds it).
- **Not printed (7):**

| Paper, material | Value not printed | Equal to a standard handbook value? | Notes |
|---|---|---|---|
| Paper 7, magnesium | bulk sound speed | not compared | calculable from the paper's printed longitudinal and shear speeds (5.820, 3.065 km/s): √(c_L² − 4/3 c_S²) = 4.620 km/s, within 0.05% of the table's |
| Paper 15, Al0.1CoCrFeNi | bulk and longitudinal sound speeds | no handbook value exists for this alloy | source UNVERIFIED (another publication, or assumed); the paper gives a Hugoniot intercept of 4.56 km/s, about 1.5% from the table's bulk speed |
| Paper 22, aluminium AD1 | longitudinal (6.30 km/s) and bulk sound speeds | **no** | handbook (CRC, rolled aluminium): c_L 6.42, c_S 3.04 km/s, so c_B ≈ 5.38 km/s; the table's c_L is 1.9% lower and its c_B 3.5% lower. The table's c_B equals √(6.30² − 4/3 × 3.10²) = 5.184 km/s, so it was computed from c_L 6.30 and c_S 3.10 km/s, neither printed |
| Paper 22, magnesium Mg95 | longitudinal (5.80 km/s) and bulk sound speeds | close, not equal | handbook (CRC, annealed magnesium): c_L 5.77, c_S 3.05 km/s, so c_B ≈ 4.57 km/s; the table's are 0.5% and 0.8% higher. The table's c_B equals √(5.80² − 4/3 × 3.05²) = 4.608 km/s |

Handbook source: the CRC values as tabulated by the Engineering ToolBox ("Solids and Metals - Speed of Sound") and
the "Speeds of sound of the elements" data page; I could not open Kaye & Laby itself, so these figures are second-hand
(UNVERIFIED against the original tables).

## 4. Spall strengths equal to the plain acoustic formula

The human table's spall strength against ½ ρ₀ c_B Δu_pb using the table's own density, bulk sound speed and pullback:

| | Spall strengths | Equal within 2% | Differ | An input missing in the table |
|---|---|---|---|---|
| Paper 22 | 37 | 37 | 0 | 0 |
| Paper 27 | 16 | 16 | 0 | 0 |
| Paper 28 | 7 | 7 | 0 | 0 |
| Papers 3, 7, 16, 18 | 26 + 3 | 0 | 26 | 3 (Paper 16) |
| Paper 15 | 6 | 0 | 0 | 6 |
| **All 8** | **95** | **60** | **26** | **9** |

For Papers 27 and 28 the paper prints no per-shot spall strength (Paper 27; Paper 28 UNVERIFIED), so the table's
values are the plain formula applied by the curators. Paper 22 prints a spall strength per shot, and the table's
values also equal the plain formula with the table's own inputs; I did not check whether the table's pullbacks for
Paper 22 are printed or were back-calculated from the printed spall strengths (UNVERIFIED). For Papers 3, 7, 16 and 18
the table's values differ from the plain formula; that they follow the papers' corrected or two-speed values is
UNVERIFIED (not checked value by value).

## 5. What this means for the owner's question (no change made)

On the development papers, the human table is not built on facts the papers hide: every gap has a source in the paper.
The difference from our rules is in two curators' practices:
1. **A value stated once for a loading condition or series is applied to every shot in it** (17 of the 18 strain-rate
   gaps). Our reader does the same, and in Paper 22 code refused it only because of a truncated quote; in Paper 27 the
   reader held it back from three shots the paper says did not spall, where the curators applied it anyway.
2. **A per-shot spall strength is calculated by the plain acoustic formula** where the paper gives only an average or a
   corrected value (all 16 spall gaps). Our code does not choose between two stated values that disagree, and the
   formula pass did not calculate per-shot values there (why: UNVERIFIED, section 2).

The development papers are a small sample (two papers carry all the gaps); the test papers may differ, and were not
opened for this.
