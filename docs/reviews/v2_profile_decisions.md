# Reader version 2: profile decisions (for the owner, one at a time)

*Wording (owner, 2026-11-28): "the reference table" is JHU's table. It is not human curation: it was built from Gemini and Claude extractions, kept where the two agreed and hand-checked only where they disagreed. Earlier versions of this document called it the "human table" and its records "human records"; code names and the locked plan files keep their old wording.*

Version 2026-11-28 v1. Each decision becomes a setting in profile `spall_strength` version 2 and a register entry.

## Decision 2: conflict preferences (no conflict drops both values) — APPROVED as proposed (owner, 2026-11-28)

**Addition (owner):** a stated spall strength known to be by a corrected or other non-acoustic method carries a
method label (`method: corrected`, `method: two sound speeds`, `method: other`), so the report can count how many
primary-set values are not acoustic.

**Order (owner, 2026-11-28, Paper 27):** the preferences apply in the order the locked profile lists them, so
"per shot over series" (b) comes ahead of "stated over derived" (d): a per-shot value, derived ones included, is used
over a value stated once for a series, and the stated series value is kept as `alternate`. Test:
`tests/test_reader_v2_records.py::test_decision_2b_ahead_of_2d_paper_27_the_per_shot_derived_value_over_the_stated_series_value`.

When two candidates of the same field on one record disagree beyond the scoring tolerance (2%), version 2 keeps the
preferred one as the value and the other with the label `alternate`. Stage A used neither. The kinds of conflict:

| # | Conflict | Proposed preference | Why | Seen in Stage A |
|---|---|---|---|---|
| a | **Spall strength by two methods** (the acoustic form against a corrected or two-sound-speed form), both stated | **The acoustic value preferred**, the corrected one kept as `alternate` | The acoustic form is the one code can also compute per shot from a pullback and printed constants, so stated and derived spall strengths in the test come from one method across papers. Within a paper either choice is consistent; across papers the acoustic form is the common one | Paper 27 (Table 4: 5.5 acoustic, 6.8 corrected; 16 records lost) |
| b | **A per-shot value against a value stated once for a series** | The per-shot value | It is the more specific statement | not yet (version 2 creates series values) |
| c | **Two stated values at different places** (a table and the text) | The table's value | Tables give per-shot values with their precision; text often rounds | rare |
| d | **A stated value against a derived one** (a formula from printed inputs) | The stated value | As Stage A's source priority (stated > calculated > figure); the derived one is kept as `alternate` | — |
| e | **Two figure readings** (the vision reading and the pixel measurement of a trace) | The vision reading, the pixel measurement as the cross-check | Decision 1 (CLAUDE.md rule 2, version 2) | — |
| f | **Two candidates of the same kind and place that disagree** (the reader gave two numbers for one field from one location) | The first as given, the other as `alternate`, both labelled `conflict` so the plan can drop them | No basis to prefer either; keeping both visible is the curator's practice | a few values |

Paper 22's table-against-figure disagreement (Al-t-40) is not a conflict of this kind: the stated value already wins by
the source priority, and the figure value is kept with both values and the gap (Stage A, unchanged).

## Decision 3: plausible ranges per field (for catching slips, not judging values) — APPROVED (owner, 2026-11-28)

**Approved as wide physical bounds.** A value outside its range (owner):
- when **exactly one** standard reread of its printed unit puts it in range, the reread value is the one used, labelled
  `unit reinterpreted`; it enters the primary set, and a sensitivity set drops it; the printed value and unit are kept
  alongside it;
- when more than one reread fits, or none does, the value is kept labelled `outside plausible range` and stays out of
  the primary set.

The report gives how many values each label touches.

Wide physical bounds for metals and alloys in spall experiments, in the profile's units. They are meant to catch a
slip of a factor of 10 to 1,000 (a wrong unit, a lost power of ten), never to remove an unusual but real value. None
was tuned to the papers' values.

| Field | Unit | Low | High | Note |
|---|---|---|---|---|
| initial_density | g/cm³ | 0.5 | 23 | lithium 0.53 to osmium 22.6 |
| longitudinal_sound_speed | m/s | 1,000 | 13,000 | beryllium about 12,900 |
| shear_sound_speed | m/s | 500 | 9,000 | |
| bulk_sound_speed | m/s | 1,000 | 11,000 | |
| bulk_modulus | GPa | 1 | 500 | |
| shear_modulus | GPa | 1 | 300 | |
| youngs_modulus | GPa | 1 | 700 | |
| poissons_ratio | 1 | 0.05 | 0.5 | |
| melting_point | K | 200 | 4,000 | tungsten about 3,700 |
| initial_temperature | K | 4 | 3,000 | cryogenic to near melting |
| quasi_static_yield_stress | MPa | 1 | 5,000 | |
| hardness | HV | 1 | 2,500 | |
| grain_size | µm | 0.001 | 50,000 | nanocrystalline to very coarse |
| sample_thickness, flyer_thickness | mm | 0.01 | 100 | laser targets to thick plates |
| sample_diameter, flyer_diameter, gas_gun_diameter | mm | 1 | 500 | |
| impact_velocity | m/s | 1 | 10,000 | |
| free_surface_velocity_hel | m/s | 1 | 1,000 | |
| longitudinal_stress_hel, shear_stress_hel | GPa | 0.001 | 30 | |
| peak_stress | GPa | 0.01 | 500 | up to laser-driven shots |
| strain_rate | s⁻¹ | 100 | 10¹⁰ | |
| pulse_duration | µs | 0.0001 | 100 | 0.1 ns laser pulses to long plates |
| spall_strength | GPa | 0.01 | 50 | |
| spall_pullback_velocity | m/s | 1 | 3,000 | |

**What happens to a value outside its range** is the open part (the next question): Papers 1 and 2 print their
densities with the unit "kg/m3" at a g/cm³ magnitude, which converts to 0.0105 and 0.0089 g/cm³, far below 0.5.

## Decision 4: the reference table's sources — DECIDED (owner, 2026-11-28)

**Marsh only:** S. P. Marsh (ed.), *LASL Shock Hugoniot Data*, University of California Press, Berkeley, 1980
(Los Alamos Series on Dynamic Material Properties), ISBN 0-520-04008-2. Density and bulk sound speed (the Hugoniot
intercept c₀) only; no melting points and no longitudinal or shear speeds. A material not in Marsh gets no reference
value; no value from a model's memory.

- **The copy used:** an online scan the owner accepted on condition it is the full book. Address:
  `https://ancient.hydro.nsc.ru/chem/biblio/lasl_shock.pdf` (24,550,553 bytes, SHA-256 `3e6efa19bb7bdc9ba50773adb052df18f840c45e1073b4aa13daf6dace69275b`).
  Checked: title page "LASL Shock Hugoniot Data, Stanley P. Marsh, Editor, University of California Press"; copyright
  page "Copyright © 1980 by The Regents of the University of California, ISBN 0-520-04008-2"; 674 scanned pages, the
  front matter and the printed pages to 658, the index complete to "Zirconium dioxide". Kept outside the repository
  (`~/hc-work/spall/reference/marsh1980/`); only values and citations enter the repository.
- **Each value records:** the material as Marsh names it, the value, the unit and the page.
- **Checked before use:** the table's density and bulk sound speed against the values printed in the development papers
  for the same materials; any that differ by more than 2% are reported.

## Decision 5: plan v2's minimums — DECIDED (owner, 2026-11-28)

**Kept: 30 records, 5 materials with two or more strain rates, 10 informative papers, 10 residual degrees of freedom**,
as plan v1, on review rather than by inheritance. Reviewed after plan v1's results were known; no option was computed
from them.

**Written into plan v2 and the report (owner):** the test runs on all 30 papers. Of the 14 papers informative in the
reference-table records, 11 are development or diagnosed papers (3, 15, 22, 27, 28; 10, 11, 12, 13, 17, 25) and 3 are held out
(14, 23, 24), so the test on the reader's records is **not a blind result**. The 16 held-out papers measure reading
accuracy and completeness on unseen papers. Each claim says which group it rests on.
