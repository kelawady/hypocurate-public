# Stage A: where the human-curated table got the strain rates and spall strengths we lack (development papers)

Version 2026-11-27 v1. For the owner. Diagnosis only: no code, frozen tool, plan or reported number changes; any rule
change that follows is a separate version 2, decided by the owner. Scope: the 8 development papers (3, 7, 15, 16, 18,
22, 27, 28); section 8 adds six test papers the owner opened for diagnosis (owner, 2026-11-27; register
`diagnosed_test_papers`). The 30 papers are now three groups: 8 development, 6 diagnosed (10, 11, 12, 13, 17, 25) and
16 held-out test papers, which were not opened. Aggregate counts and locations only; no per-record values of the human table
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

## 6. Addition: what each of our rules cost, in core values (development papers)

Owner, 2026-11-27. Diagnosis only. "Core values lost" are values of the profile's core fields (material, spall
strength, strain rate, pullback velocity, bulk and longitudinal sound speed, impact velocity, peak stress) that a rule
kept out of configuration C's final records, on records with no other used value of that field. Counted from the saved
outputs; no model was called. Ranked by core values lost:

| Rank | Rule | Core values lost | Against the human table | Example and location |
|---|---|---|---|---|
| 1 | **Figure readings left unmatched** (no single record by the matching rule) | **up to 74**: 57 from 36 plot markers whose axes show core fields, and up to 17 trace pullbacks. An upper bound: some unmatched points may belong to records that exist but matched two candidates (the frozen output kept only counts, not why each was unmatched; UNVERIFIED split) | not comparable (no record) | Paper 3 Fig. 8, peak stress against pullback velocity: 6 markers unmatched |
| 2 | **A measured pullback with no spall strength or strain rate derived** (formulas from figure inputs kept apart, decision 3) | **24**: 17 spall strengths, 7 strain rates (the "figure_plain_formula" values on records lacking the field) | 16 spall strengths have a human value: 14 agree within 2%; 1 strain rate has a human value and differs; 7 have none | Paper 27 Fig. 4, every followed trace: ½ ρ₀ c_B Δu_pb with ρ₀ and c_B from page 3 |
| 3 | **Candidates dropped as conflicts** (two candidates of the best tag that disagree) | **15** | in 10, one candidate is within 2% of the human value | Paper 27, every shot: Table 4's 5.5 and 6.8 GPa for AF9628 (page 11) |
| 4 | **Values refused at the quote check** | **13** (all "number not in quote") | none agrees within 2% as a value: the reader read the range 8–9×10⁴ s⁻¹, and the human table took its lower end, 8×10⁴, which lies inside the reader's range in all 13 | Paper 22, Ma-t-13: quote "a strain rate on unloading of approxi" (page 6, Section V.B), cut before the number |
| 5 | **Figures not read** (no frame or no calibration) | **not determined; likely 7 or more**: 13 figures. 6 are data plots of quantities outside the profile (grain-boundary statistics, Hugoniots: 0 core values). 7 are velocity traces that could each have given at least one pullback, had they been calibrated, matched and recovered; how many traces each holds was not recorded (UNVERIFIED) | not comparable | Paper 22 Fig. 4, velocity traces: no calibration |
| 6 | **A value stated once for a condition or series and not carried to every shot** | **4** strain rates | the human value is the one stated for the condition | Paper 22, Al-t-27 (Table I, condition b; the value is stated for Al-t-24 in Table II, page 5); Paper 27, the three "no spall" shots of Table 2 |
| 7 | **Readings withheld or ranked out because by eye or flagged** | **0** | — | Paper 27 Fig. 11, FY16-49: the measured value was flagged and withheld; the record keeps its stated pullback (Table 2) |

- **Figure readings by the Figure Reader for unread figures:** none exists for the 13 (its description of traces runs
  only after calibration succeeds). One could be taken for the 7 trace figures by a new request (a reading by eye of a
  figure that code could not calibrate); for the 6 plots it would give no profile value.
- **A "one record per plotted point" rule** would have created **103 records** from the unmatched points (86 plot
  markers, 17 traces): 53 carrying at least one profile value and 50 from Hugoniot plots (shock velocity against
  particle velocity) carrying none. Some would duplicate records that exist (rank 1's caveat).
- **By eye, ranked out:** 7 by-eye candidates on the development papers; 6 were ranked out by a stated or measured value
  of the same field on the same record (no value lost), 1 was used.
- **Overlaps:** ranks 4 and 6 are both "stated once for a series" values (section 2): rank 4 is where the reader carried
  the value and code refused it; rank 6 is where it was not carried.

**Larger than all seven rules together, and outside them: values the papers do not print.**
- **Paper 22, 108 core values:** the bulk and longitudinal sound speeds (36 each) are not printed (section 3), and the
  pullback velocities (36) are not printed either. Every one of the human table's 37 pullbacks for this paper equals the
  paper's printed spall strength divided by ½ ρ₀ c_B with the table's unprinted sound speed, within 0.5%: the curators
  back-calculated them. (Seven of them coincide with numbers elsewhere in the text; checked as back-calculated.)
- **Paper 27, 18 peak stresses:** 12 are not printed; how the curators obtained them (for example by impedance matching
  from the impact velocity) is UNVERIFIED.
- **Paper 22, 6 core values** on the record the scorer could not pair ("Ma-1-39"; section 2).

## 7. Records with both a spall strength and a strain rate, all 30 papers

From data already held (the human table, configuration C's saved records and the plan's primary-set decisions,
recomputed by the same code as A7 and A11); no test paper was opened. "Both": the record has both values (the human
table), or both as used values (C). The last two columns: the records each paper contributes to the plan's primary set
in the human-curated test (14 informative papers) and the reader's C test (7); **H** marks a human-test informative
paper, **R** a reader-test one.

| Paper | Set | Human: records with both | C: records with both used | Human test: primary-set records | Reader C test: primary-set records | Informative in |
|---|---|---|---|---|---|---|
| Paper 1 | test | 4 | 0 | 0 | 0 | — |
| Paper 2 | test | 18 | 6 | 1 (1 record in the set, not used: its material has one strain rate) | 0 | — |
| Paper 3 | development | 3 | 3 | 3 | 3 | H R |
| Paper 4 | test | 0 | 0 | 0 | 0 | — |
| Paper 5 | test | 0 | 0 | 0 | 0 | — |
| Paper 6 | test | 0 | 0 | 0 | 0 | — |
| Paper 7 | development | 0 | 0 | 0 | 0 | — |
| Paper 8 | test | 0 | 0 | 0 | 0 | — |
| Paper 9 | test | 0 | 0 | 0 | 0 | — |
| Paper 10 | test | 8 | 0 | 8 | 0 | H |
| Paper 11 | test | 4 | 0 | 4 | 0 | H |
| Paper 12 | test | 9 | 0 | 9 | 0 | H |
| Paper 13 | test | 29 | 0 | 29 | 0 | H |
| Paper 14 | test | 5 | 5 | 5 | 5 | H R |
| Paper 15 | development | 6 | 6 | 6 | 6 | H R |
| Paper 16 | development | 0 | 0 | 0 | 0 | — |
| Paper 17 | test | 13 | 0 | 13 | 0 | H |
| Paper 18 | development | 0 | 0 | 0 | 0 | — |
| Paper 19 | test | 0 | 0 | 0 | 0 | — |
| Paper 20 | test | 0 | 0 | 0 | 0 | — |
| Paper 21 | test | 0 | 0 | 0 | 0 | — |
| Paper 22 | development | 37 | 25 | 18 | 12 | H R |
| Paper 23 | test | 12 | 14 | 12 | 14 | H R |
| Paper 24 | test | 15 | 15 | 15 | 15 | H R |
| Paper 25 | test | 12 | 0 | 12 | 0 | H |
| Paper 26 | test | 0 | 0 | 0 | 0 | — |
| Paper 27 | development | 16 | 0 | 15 | 0 | H |
| Paper 28 | development | 7 | 7 | 7 | 7 | H R |
| Paper 29 | test | 0 | 0 | 0 | 0 | — |
| Paper 30 | test | 0 | 0 | 0 | 0 | — |
| **All 30** | | **198** | **81** | **157** (156 used) | **62** | 14 H, 7 R |

- **All 7 of the reader's informative papers are among the human test's 14** (Papers 3, 14, 15, 22, 23, 24, 28). In
  Paper 23, C has more records with both values than the human table (14 against 12).
- **The human test's other 7 informative papers** (10, 11, 12, 13, 17, 25 and 27) have no C record with both values
  used. One is a development paper: Paper 27 (sections 2 and 6: conflicting spall strengths, series strain rates). Six
  are test papers (10, 11, 12, 13, 17, 25; 75 human records with both values); why C has none there was not examined,
  as the test papers were not opened for this.
- **Paper 22** has 37 human records with both values but 18 in the human primary set and 12 in the reader's; the other
  records are not eligible under the plan (the reasons were not broken down by paper here).

## 8. The six diagnosed test papers (10, 11, 12, 13, 17, 25)

Owner, 2026-11-27: these six test papers were opened for diagnosis only; they are now "diagnosed test papers"
(register `diagnosed_test_papers`), and their Stage A test results stand as reported. No model was called; the saved
readings and the papers were used. In all six, configuration C has a record for every human record (no record is
missing); the human records with both values were lost **before the plan** (C has no record with both values used, so
none reached the plan's eligibility rules).

**Paper 10 (8 human records with both).** C uses the stated spall strength on all 8; the strain rate is missing on all
8 (no candidate). The paper prints no strain rate for its shots; the only source is the velocity traces of Fig. 2
(page 3), whose unloading slopes give a strain rate by a formula. The figure pass read Fig. 2 but left its four traces
unmatched (their labels, "1st/2nd H-charged" and "H-free", are neither a stated quantity nor a record's sample ID); a
strain rate from a trace's slope would in any case be kept apart (decision 3). **Category: shown only in a figure (8).**
That the curators took their values from Fig. 2 is UNVERIFIED, and so is the origin of the table's third and fourth
experiments (480 m/s): the paper's text describes two, at 500 and 550 m/s. Example: Fig. 2, page 3.

**Paper 11 (4).** Spall strength used on all 4; the strain rate is refused on all 4 by the **unit check** ("unit not
convertible"). The paper states it per shot in Table 3 (page 6) as an "initial damage rate" in µs⁻¹, a unit the
profile's unit table does not hold. Converted by hand, all 4 equal the human values. **Category: stated per shot;
code refused it at the unit check (4).** Example: Table 3, row 1 (page 6).

**Paper 12 (9).** Both values are missing on all 9 (no candidate for either). Neither is printed per shot. The spall
strengths are shown only in Fig. 5a (spall strength and Hugoniot elastic limit against pre-strain), which the figure
pass did not read (no frame found); the strain rates only in Fig. 5c (yield strength against tensile strain rate), which
it read and left all markers unmatched. **Category: shown only in a figure (9; spall strength not read, strain rate
unmatched).** That the curators read these two figures is UNVERIFIED. Example: Fig. 5a and 5c (page 6).

**Paper 13 (29).** Spall strength used on all 29 (Table II); the strain rate is missing on all 29 (no candidate). The
paper states the loading rate once for the whole series: "the loading rate, which varied from about (0.13-1.5)×10⁶
s⁻¹" (abstract, page 1), and "about 10⁶/s" for the thin samples (Section III.C, page 8). The curators applied 1.3×10⁵ s⁻¹
(the lower end) to the 25 thick-sample shots and 10⁶ s⁻¹ to the 4 thin ones. The paper also says it does "not
interpret the normalized deceleration as strain rate". **Category: stated once for a condition or series, applied by
the curators to every shot (29).** Example: abstract, page 1.

**Paper 17 (13).** Spall strength used on all 13; the strain rate is refused on all 13 by the **unit check**: stated per
shot in Table V (page 13) with the unit "s−1 × 10^4", a multiplier written after the unit that the unit table does not
read. Converted by hand, all 13 equal the human values. **Category: stated per shot; refused at the unit check (13).**
Example: Table V, row "2010 PDV 1" (page 13).

**Paper 25 (12).** Spall strength used on all 12; the strain rate is refused on all 12 by the **unit check**: stated per
shot in Table 1 (page 5) in a column headed "10⁵ s⁻¹", which the text layer gives as "105 s−1" (the caret lost); a power
of ten without its caret is refused by the approved rule (register `powers_of_ten_need_a_caret`). Converted by hand,
all 12 equal the human values. **Category: stated per shot; refused at the unit check (12).** Example: Table 1, shot 1
(page 5).

**Counts per category (records with both values, the six papers):**

| Category | Strain rate | Spall strength |
|---|---|---|
| Stated once for a condition or series, applied by the curators | 29 (Paper 13) | 0 |
| Stated per shot; code refused it at the unit check | 29 (Papers 11, 17, 25) | 0 |
| Stated per shot; the reader missed it | 0 | 0 |
| Shown only in a figure | 17 (Paper 10: 8, read but unmatched; Paper 12: 9, read but unmatched) | 9 (Paper 12, figure not read: no frame) |
| Calculated from values the paper prints | 0 | 0 |
| Calculated with a constant the paper does not print | 0 | 0 |
| Not in the paper | 0 | 0 |
| Undetermined | 0 (the curators' exact source for Papers 10 and 12 is UNVERIFIED) | 0 |

### Causes across Paper 27 and the six, ranked by records with both values lost

Records with both values in the human table: 91 (Paper 27: 16; the six: 75). A record missing both values for two
causes is counted under each (Paper 27's FY17-17; Paper 12's nine).

| Rank | Cause | Records with both values lost | Papers | What our side did |
|---|---|---|---|---|
| 1 | A strain rate stated once for a condition or series, applied by the curators to every shot | **30** | 13 (29), 27 (1) | Paper 13: no candidate (the reader did not carry the series range to the shots); Paper 27: not carried to a shot the paper marks "no spall" |
| 2 | A strain rate stated per shot, refused at the unit check | **29** | 11 (4), 17 (13), 25 (12) | all 29 equal the human value once converted by hand: µs⁻¹, a multiplier after the unit, a lost caret |
| 3 | Shown only in a figure | **17** | 10 (8), 12 (9) | traces read but unmatched (Paper 10); a plot not read and a plot read but unmatched (Paper 12) |
| 4 | A spall strength calculated by the plain acoustic formula from printed values | **16** | 27 | two stated values for the whole material (5.5 and 6.8 GPa) dropped as a conflict (15), no candidate on a "no spall" shot (1) |

All 91 were lost before the plan. With the 7 reader papers of section 7 unchanged, recovering the records of rank 2
alone would make Papers 11, 17 and 25 informative (if their materials pass the plan's rules, UNVERIFIED), and rank 1
Paper 13; the minimum is 10 informative papers.
