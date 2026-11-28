# Stage A, A5: the spall plan, locked (v1, 2026-11-27)

For the owner and a second-model review (ChatGPT). The review is advice; the tests decide.

- **The file:** `hypocurate/offline/plans/spall_strength_v1.json`.
- **Its fingerprint:** SHA-256 `94b4ecc6542a9b37ece5da8f006bb9eba0f0086b8ed267557b0d921925b58d63`, pinned by
  `tests/test_offline_plan.py::test_the_locked_spall_plan_is_unchanged`.
- **When it was locked:** before any reader record was gathered. At the lock the Stage A ledger held one request,
  the Planner's draft ($0.06), and no reading.
- **How it was drafted:** see [stageA_spall_plan_draft.md](stageA_spall_plan_draft.md). The owner's answers of
  2026-11-27 are applied below.

## Claim and question as tested
- **Claim:** spall strength rises with strain rate.
- **Question as tested:** in the sources searched, among metals and alloys whose spall was produced by flyer-plate
  impact (a flyer plate striking the sample, however it was launched) at an initial temperature of 290–300 K, does
  log10 spall strength increase with log10 strain rate, with one baseline per material and one shared slope (k > 0)?

## Primary set (code applies each rule to every record)

### 1. Spall strength and strain rate are finite and positive
A log needs them. This rule can never be dropped.

### 2. Initial temperature 290–300 K
A record with no stated temperature is **assigned 295 K, labelled "assigned by decision"**, only when both hold:
- its paper states no initial temperature for any of its records;
- the paper reports no heated or cooled test. The reader answers this once per paper, with a quote if the answer
  is yes.

Otherwise such a record is excluded as **scope not confirmed**.

### 3. Experiment category: flyer-plate impact
The reader reports the experiment as the paper describes it, and code maps the description to a category
(`hypocurate/offline/categories.py`):
1. **The plan's fixed map of the human-curated table's 15 labels** (below).
2. **Otherwise, the profile's word rules,** tried in order:
   - **flyer-plate impact:** flyer, flier, impactor, plate impact, planar impact, gas gun, powder gun, light-gas,
     projectile, sabot, launcher;
   - **laser-driven:** laser;
   - **direct explosive loading:** explosive, explosively, detonation.

   A description that holds any explosive word is flagged as explosively driven.
3. **Otherwise,** "scope not confirmed", and the record is excluded.

The profile's coded categories:
- **flyer-plate impact:** a flyer plate strikes the sample, whatever launches it (gas or powder gun, explosive lens,
  laser);
- **direct explosive loading:** explosive in contact with the sample, no flyer;
- **laser-driven:** a laser drives the shock directly, no flyer.

Only flyer-plate impact is in the primary set.

### Values
Only verified values (`reader/records.py`) tagged **stated, calculated or figure** enter. Per field, the profile's
source priority chooses: stated, then calculated, then figure, then figure by eye. A field whose best candidates
disagree is a conflict and is not used.

**Fixed rules:**
- **Strain rate:** as each paper reports it, or as calculated from the unloading part of the free-surface velocity
  trace.
- **Spall strength:** pooled whatever approximation the paper used.
- **Material:** each material label, after normalization, is its own material.
- **The test is fixed by the profile:** a power-law slope, k > 0.

## The fixed map of the human-curated labels

| Label in the table | Records | Category | Explosively driven | Why |
|---|---|---|---|---|
| Planar Impact | 242 | flyer-plate impact | no | planar impact |
| Explosive | 37 | flyer-plate impact | **yes** | Paper 22, its only source: an aluminium flyer launched by an explosive assembly ("the test sample was created by impact of an aluminum flyer plate… In the explosive assembly, the flyer plate is placed…") |
| Spallation | 37 | flyer-plate impact | no | Paper 26, its only source: a single-stage gas gun |
| Planar Impact (Gas Gun) | 35 | flyer-plate impact | no | gas gun |
| Lateral Stress | 19 | flyer-plate impact | no | Paper 26, gas gun |
| Gas gun Plate Impact | 13 | flyer-plate impact | no | gas gun |
| Planar Impact (Hugoniot EOS) | 5 | flyer-plate impact | no | planar impact |
| Planar Impact (Spallation) | 5 | flyer-plate impact | no | planar impact |
| Plate Impact | 5 | flyer-plate impact | no | plate impact |
| Planar Impact (Recovery) | 4 | flyer-plate impact | no | planar impact |
| Plate impact | 3 | flyer-plate impact | no | plate impact |
| Recovery | 3 | flyer-plate impact | no | Paper 26, gas gun |
| Planar Impact (3-Point PDV) | 1 | flyer-plate impact | no | planar impact |
| Planar Plate Impact | 1 | flyer-plate impact | no | planar plate impact |
| Equation-of-State | 1 | flyer-plate impact | no | Paper 26, gas gun |

Every label is flyer-plate impact. The records labelled Lateral Stress, Recovery and Equation-of-State report no
spall strength, so rule 1 excludes them anyway.

## Test, minimums and calibration
- **The test** (profile; CLAUDE.md rule 6): log10 spall strength = baseline per material + k × log10 strain rate.
  OLS with material intercepts; cluster-robust standard errors by paper with the small-sample correction, counting
  informative papers; a one-sided t test of k > 0 at 0.05 with (informative papers − 1) degrees of freedom; only
  materials with at least 2 distinct strain rates.
- **Minimum evidence (fixed):** 30 records, 5 materials, 10 papers, 10 residual degrees of freedom.
- **Calibration:** the estimated method. If it cannot run, the result says "calibration unavailable" with the
  reason.

## Sensitivity sets (reported beside the result; never change it)

| Name | Change |
|---|---|
| `add_figure_by_eye` | Values read by eye also enter |
| `stated_only` | Stated values only |
| `exclude_assigned_temperature` | No temperature is assigned: records whose paper states none are excluded |
| `drop_explosively_driven` | Explosively driven records, including explosively launched flyers, are excluded |
| `widen_band_to_600k` | 290–600 K |
| `without_most_influential_paper` | The paper with the largest share of slope information is left out |

## Four runs, each tested on its own, never pooled
1. the reader's records under the plan;
2. the human-curated records under the plan;
3. the reader's records without the plan;
4. the human-curated records without the plan.

"Without the plan" means the plan-free descriptive fit (A7): every record with a finite positive spall strength and
strain rate, in materials with at least 2 distinct strain rates. It is labelled "descriptive; not the plan's test"
and gives no verdict.

## A risk to watch at the baseline
Paper 22 opens its method with "explosive loading techniques". If the reader describes its experiments that way
without the flyer, the word rules give **direct explosive loading**, and its records leave the primary set. The plan
does not change because of this: it applies as written. The baseline report will say whether it happened and how
many records it cost.
