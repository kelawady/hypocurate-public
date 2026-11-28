# Reader version 2: the Marsh reference table and its check (decision 4)

*Wording (owner, 2026-11-28): "the reference table" is JHU's table. It is not human curation: it was built from Gemini and Claude extractions, kept where the two agreed and hand-checked only where they disagreed. Earlier versions of this document called it the "human table" and its records "human records"; code names and the locked plan files keep their old wording.*

Version 2026-11-28 v1, for the owner. No model call. The scan stays outside the repository
(`~/hc-work/spall/reference/marsh1980/lasl_shock.pdf`, SHA-256 `3e6efa19…`); only values and citations are in
`hypocurate/profiles/spall_strength_v2.reference.json`.

## 1. What was transcribed

S. P. Marsh (ed.), *LASL Shock Hugoniot Data*, University of California Press, 1980, ISBN 0-520-04008-2. For each
material in the reference table that Marsh covers **under the same name** (an element to its element entry, an alloy to the
entry naming that alloy), two values per material: the density (the header's "Average ρ₀", g/cm³) and c₀, the intercept
of the fit "U_s = c₀ + s·U_p" printed on the U_s–U_p plot (km/s). Each value records Marsh's name, the value as printed,
the unit and the printed page. Every value was read from the page image at 300 dpi; the densities also match the scan's
text layer, and two intercepts (copper, 304 steel) were also legible in it. Printed page = scan page − 15 (checked on
every page used: each page's header names the material).

| Marsh's name | Page | ρ₀ (g/cm³) | c₀ (km/s) | Proposed for |
|---|---|---|---|---|
| COBALT | 56 | 8.820 | 4.77 | Co |
| COPPER | 57 | 8.924 | 3.91 | Cu |
| IRON | 89 | 7.856 | none printed | Fe |
| MAGNESIUM | 105 | 1.740 | 4.50 | Mg (pure) |
| MOLYBDENUM | 108 | 10.208 | 5.14 | Mo |
| NICKEL | 111 | 8.875 | 4.59 | Ni |
| NIOBIUM | 112 | 8.587 | 4.46 | Nb |
| SILVER | 131 | 10.490 | 3.27 | Ag |
| VANADIUM | 152 | 6.099 | 5.07 | V |
| ALUMINUM, 1100 | 165 | 2.712 | 5.38 | Al-1100-O |
| ALUMINUM, 6061 | 182 | 2.703 | 5.35 | Al-6061 |
| MAGNESIUM, AZ31B | 208 | 1.776 | 4.57 | AZ31B (Paper 7; the reference table writes "Mg") |
| STEEL, 304 | 212 | 7.890 | 4.58 | 304 SS |

- **Iron:** Marsh prints no linear fit for iron (its phase transition), so iron has a density and no c₀.
- **Not in Marsh (no reference value), 31 materials:** among them pure aluminium (Marsh has no element entry for
  it; aluminium appears only as alloys), Al-1060, Al-AD1, Al 5083, 316L, 93W, the carbon and low-alloy steels (1018,
  A36, HSLA, HY100, Q235, Fe-C-Mn, AF9628), the copper alloys, Inconel 625, NiTi, Ni₃Al and the high-entropy alloys.
  The full list is in the file (`not_in_marsh`).

## 2. The check (owner: report any gap over 2%)

Marsh against the values the papers print for the same material (Stage A's readings, stated values whose quote code
confirmed). Script: `~/hc-work/spall/scripts/marsh_check.py`.

**Development papers.** Only three have a material Marsh covers:

| Paper | Material | Field | Paper | Marsh | Gap |
|---|---|---|---|---|---|
| 3 | 1100-O aluminium | bulk sound speed | 5,342.53 m/s | 5,380 m/s | 0.70% |
| 3 | 1100-O aluminium | density | 2.7101 g/cm³ | 2.712 g/cm³ | 0.07% |
| 7 | AZ31B | density | 1.77375 g/cm³ | 1.776 g/cm³ | 0.13% |
| 18 | Cu | bulk sound speed | 3,940 m/s | 3,910 m/s | 0.77% |
| 18 | Cu | density | 8.924 g/cm³ | 8.924 g/cm³ | 0.00% |

**Diagnosed papers (shown apart; the development set covers only three Marsh materials):**

| Paper | Material | Field | Paper | Marsh | Gap |
|---|---|---|---|---|---|
| 12 | vanadium | bulk sound speed | 5,140 and 5,170 m/s | 5,070 m/s | 1.38%, 1.97% |
| 12 | vanadium | density | 6.11 g/cm³ | 6.099 g/cm³ | 0.18% |
| 13 | 6061 (three tempers) | density | 2.703-2.706 g/cm³ | 2.703 g/cm³ | 0.00-0.11% |
| 25 | 304 stainless | density | 7.93 g/cm³ | 7.89 g/cm³ | 0.51% |

**No gap over 2%.** The largest, 1.97%, is one of Paper 12's two vanadium bulk sound speeds against Marsh's c₀.

## 3. One observation for the owner

c₀ is the intercept of a fit to shock data. Marsh also prints, as the first row of many tables, a zero-pressure point
("ssp", from ultrasonic sound speeds), which is closer to the bulk sound speed the papers print. The two can differ:
cobalt's c₀ is 4.77 km/s against its ssp row's 4.529 km/s (5.3%), and copper's 3.91 against 3.927 (0.4%). The decision
names c₀, and only c₀ was transcribed. In the materials the check covers, c₀ is within 2% of the papers' values.

## 4. Where the owner is needed

The material mapping (section 1, "Proposed for"): exact matches only, AZ31B to its own entry for Paper 7. It is a new
rule, so it goes into the register (`v2_reference_table`) once approved.

## 5. The mapping rule (owner, 2026-11-28: option B with a rule; fixed before the held-out papers are read)

- **Alloys match by exact name only;** no alloy borrows from another alloy's entry.
- **A material the paper names as an element** takes Marsh's entry for the element (exact name).
- **A commercially pure grade of an element** (99% or more of that element, as the paper states it, with no other
  element in the material's name) maps to Marsh's entry for the element or for its commercially pure grade
  (aluminium: ALUMINUM, 1100). A value used through a mapping carries "reference value" and a note naming the Marsh
  entry; the report counts mapped values apart from exact-name values.
- **A held-out material** gets a reference value only if the rule covers it as written. Code applies it from the record's
  own text (`hypocurate/reader/v2/reference.py`), the same way on every paper; the reading instructions ask the reader to
  give a printed purity in `synthesis_method` with its quote.
- Reference values fill only a field the paper leaves empty, and never outrank a paper's value.

**Mappings in the 14 development and diagnosed papers** (each purity as the paper prints it, p. 2 in both papers):

| Paper | Material | Purity printed | Marsh entry |
|---|---|---|---|
| 13 | commercially pure aluminium, 1060 | 99.6% | ALUMINUM, 1100 |
| 13 | ultrapure polycrystalline aluminium | 99.9998% Al | ALUMINUM, 1100 |
| 13 | single-crystal aluminium, [100] | 99.999% | ALUMINUM, 1100 |
| 13 | single-crystal aluminium, [111] | 99.98% | ALUMINUM, 1100 |
| 22 | aluminium AD1 | wt % Al: 99.3 | ALUMINUM, 1100 |
| 22 | magnesium Mg95 | wt % Mg: 99.95 | MAGNESIUM |

**Exact names:** Paper 3's 1100-O (ALUMINUM, 1100), Paper 7's AZ31B (MAGNESIUM, AZ31B), Paper 12's vanadium (VANADIUM;
the paper names the element, though it also prints 99.38% purity), Paper 13's 6061 (ALUMINUM, 6061), Paper 18's Cu
(COPPER; "high purity", no number printed), Paper 25's 304 (STEEL, 304).

**No other commercially pure grade** is in the 14 papers: the other materials are alloys (AF9628, HSLA, 93W, the
copper alloys, the high-entropy alloys, Inconel 625, GRCop-84) with no Marsh entry of their own.

**On the saved Stage A readings** (no cost), exact-name reference values fill 22 empty bulk sound speeds (Paper 13's
6061, 10; Paper 25's 304, 12); no record gains both a spall strength and a strain rate from them. No mapped value is
used yet: Stage A's reader did not record the purities of Papers 13 and 22, which the version 2 re-read will.
