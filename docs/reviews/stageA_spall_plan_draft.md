# Stage A, A5: the spall plan, drafted for the owner's review (2026-11-27)

For the owner and a second-model review (ChatGPT). The review is advice; the tests decide. The plan is **not locked**.
No reader record has been gathered. Once the owner approves it, the plan file goes into the repository
(`hypocurate/offline/plans/spall_strength_v1.json`) and a test pins its fingerprint. That is the rules lock
(CLAUDE.md rule 3), and it comes before the baseline extraction.

## How it was drafted
- Code counted the human-curated reference records of the 30 papers: counts only, with no outcome or predictor
  value (`hypocurate/offline/draft.py: counts`). The test `test_the_planner_is_given_counts_only` plants values and
  checks that none reaches the request.
- The Planner (claude-opus-5-5) proposed the plan's parameters within the fixed template. It cost $0.06, recorded in
  the Stage A ledger (total $0.06 of $150).
- Code built the plan from the proposal (`draft.build`). Claude Code then applied the recommendations below, which
  differ from the Planner's proposal where marked. The plan passes every check of `offline/plan.py`.

## What the Planner saw
411 records, 30 papers and 43 material labels.
- **By initial temperature:** 355 at 290–300 K, 1 at 300–400 K, 5 at 400–600 K, 50 at 600 K or more. Every
  reference record has a temperature.
- **Reporting each field:** 332 report spall strength, 214 report strain rate, and 198 report both.
- **Materials with at least 2 distinct strain rates at 290–300 K:** 19.
- **By experiment type as written:**

| Experiment type | Records |
|---|---|
| Planar Impact | 242 |
| Explosive | 37 |
| Spallation | 37 |
| Planar Impact (Gas Gun) | 35 |
| Lateral Stress | 19 |
| Gas gun Plate Impact | 13 |
| Planar Impact (Hugoniot EOS) | 5 |
| Planar Impact (Spallation) | 5 |
| Plate Impact | 5 |
| Planar Impact (Recovery) | 4 |
| Plate impact | 3 |
| Recovery | 3 |
| Planar Impact (3-Point PDV) | 1 |
| Planar Plate Impact | 1 |
| Equation-of-State | 1 |

## The draft plan

**Claim.** Spall strength rises with strain rate.

**Question as tested.** In the sources searched, among metals and alloys tested in planar or plate impact (including
gas-gun and dedicated spallation experiments) at an initial temperature of 290–300 K, does log10 spall strength
increase with log10 strain rate, with one baseline per material and one shared slope (k > 0)?

**Eligibility, primary set** (code applies these to every record):
1. Spall strength and strain rate are finite and positive. A log needs them, and this rule can never be dropped.
2. **Initial temperature 290–300 K.** A record whose paper states no temperature is **assigned 295 K by decision**,
   labelled as assigned. *Differs from the Planner*, which proposed to exclude such records; see question 1.
3. **Experiment type contains the word "impact" or "spallation"** (case does not matter). *Differs from the
   Planner*, which also included "explosive" in the primary set; see question 2.

**Values that may enter.** Only verified values, and only those tagged stated, calculated or figure. A value read by
eye from a figure enters only in a sensitivity set.

**Fixed by the profile (CLAUDE.md rule 6).** log10 spall strength = baseline per material + k × log10 strain rate.
OLS with material intercepts; cluster-robust standard errors by paper; a one-sided test of k > 0 at 0.05 against t
with (informative papers − 1) degrees of freedom; only materials with at least 2 distinct strain rates.

**Minimum evidence.** The fixed minimum: 30 records, 5 materials, 10 papers, 10 residual degrees of freedom.

**Calibration.** The estimated method (scatter and shift estimated from the frozen records). If the offline code
cannot run it, the result says "calibration unavailable" with the reason (CLAUDE.md rule 11).

**Sensitivity sets** (reported beside the result; they never change it):

| Name | Change |
|---|---|
| `add_figure_by_eye` | Values read by eye also enter |
| `stated_only` | Stated values only |
| `exclude_unstated_temperature` | No assigned temperature: exclude records without one |
| `add_explosive` | Explosively driven experiments also enter |
| `widen_band_to_600k` | 290–600 K |
| `without_most_influential_paper` | Leave out the paper with the largest share of slope information |

The Planner also proposed `add_recovery_lateral`. It is left out: lateral-stress gauges do not measure spall.

**Runs.** Each run is tested on its own, never pooled with another:
1. the reader's records under the plan;
2. the human-curated records under the plan;
3. the reader's records without the plan.

## Questions for the owner
1. **A paper that states no initial temperature.** Recommended: assign 295 K by decision, with a sensitivity set
   that excludes such records. Every human-curated record has a temperature, and many look assumed (300 of 411 are
   298 K exactly). Excluding unstated records on the reader's side only would make the two record sets differ by
   rule, not by reading. The alternative is to exclude them.
2. **Explosive loading.** Recommended: plate impact and spallation in the primary set, explosive loading as a
   sensitivity set. Explosive drive gives a different pulse shape and strain-rate regime. The alternative is the
   Planner's: include it in the primary set and drop it in a sensitivity set.
3. **The Planner's other open questions.** The draft's answers, for the owner to confirm or change:
   - Strain rate is taken as each paper reports it, or as calculated from the unloading part of the trace.
   - Spall strengths are pooled whatever approximation the paper used.
   - Each material label, after normalization, is its own material, so single-crystal and polycrystal forms with
     different labels have different baselines.
   - The test is of a power-law slope, as fixed.
