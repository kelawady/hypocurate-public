# Stage A, A1: making the statistics and eligibility take the profile (a safeguard change, description, 2026-11-27)

For the owner and a second-model review (ChatGPT). The review is advice; the tests decide. The owner approved A1 in
principle on 2026-11-27; this is the description asked for before the work.

## Purpose
Make the app's statistics and eligibility code take a property profile as input, so that:
- the spall test (A7) and the plan-free comparison (C3) run on the app's own statistics code;
- a property of the same form needs only a new profile, as far as these modules go.

Grain size becomes profile 1. Its results must stay **byte-identical**.

## What changes
1. **Grain size becomes a profile.** `hypocurate/profiles/grain_size_strengthening.json` takes the settings that
   `pipeline/profile.py` holds today: outcome, predictor, transformation, model name, alpha, minimums, floor,
   calibration defaults. `pipeline/profile.py` keeps its constants as names read from that profile, so every
   register reference (`profile:...`) still resolves to the same value.
2. **`pipeline/statistics.py`** (pure functions):
   - `Observation.grain_size` becomes `Observation.predictor`.
   - `TRANSFORMATIONS` gains `identity` and `log10`.
   - `design()` takes the outcome's transformation, default `identity`, and the minimum number of distinct
     predictor values, default 2.
   - `MODEL_MIN_GRAIN_SIZES` becomes `MIN_DISTINCT_PREDICTOR_VALUES` and stays at 2.
   - The numerical-zero floors are checked on log outcomes near 0, with a new test.
   - No formula changes.
3. **`pipeline/analysis.py`:** reads the predictor's field name and both transformations from the locked plan and
   the profile, instead of the literal `"grain_size"`. The access layer still returns the same dictionary with the
   key `grain_size`; analysis looks it up by the profile's predictor field, which for grain size is `grain_size`.
4. **`pipeline/eligibility.py`:** the property's names come from the profile:
   - the outcome check (`SUPPORTED_OUTCOMES`);
   - the predictor floor (`GRAIN_SIZE_FLOOR_UM` becomes the profile's floor rule);
   - the distinct-value rule;
   - the predictor used for the most-influential-paper set.

   The menu of rules and their order are unchanged.
5. **A new function `statistics.descriptive_fit(observations, transformations, min_distinct)`:** the plan-free fit
   for C3 and the plan-free runs. It returns k, its standard error, the counts and the label "descriptive; not the
   plan's test", and never a verdict. It reuses `design` and `fit` unchanged.

## What does not change
- **The access layer** (`access/allowlist.py`, `vocabulary.py`, `fields.py`) is untouched, as the owner ruled for
  Stage A. It keeps its grain-size vocabularies: the plan schema's `MODELS`, `TRANSFORMATIONS`, `EXCLUSION_RULES`
  and `CONDITION_RANGE_FIELDS`, and the blinded vocabularies. A spall plan therefore cannot run through the web
  pipeline in Stage A. It runs offline (`hypocurate/offline`) on the same statistics functions.
- **The stored vocabulary keeps its names.** Reason codes, result keys and set names that are stored in run results
  and feed fingerprints stay as they are: `single_grain_size`, `n_alloys_two_grain_sizes`, `grain_size_range`,
  `same_alloy_1_at_pct`, `min_grain_sizes`. Renaming them would change run 11's stored results and fingerprints. They
  become the grain-size profile's vocabulary in name only. So "nothing named after grain size outside the profiles"
  is reached for the decision code's logic, not for these stored names or the access layer. Both can be revisited in
  Stage B, with a migration and the owner's approval.
- **No migration, no `render.yaml`, no workflow change.** The agent path and spending code are untouched.

## How "byte-identical" is shown
1. The whole suite passes with no test weakened or removed. That includes `test_reference_numbers.py` (pooled 97
   records, k = 424.9 ± 64.4; each source alone) against the independent statsmodels reference, and the statistics,
   eligibility, calibration and influential-paper tests.
2. The reference plan's fingerprint is unchanged, pinned by a new test.
3. **Run 11 rerun locally on the development database** (a fixed-plan run of Q-0010's claim, every model call to the
   stub provider, $0). It must give the same rules-lock and freeze fingerprints and the same stored statistics as
   before the change, compared byte for byte with a dump taken before the change. This uses the refdump scripts in
   `~/hc-work/step10a/refdump/`.
4. Mutation checks: the outcome transformation applied twice, the predictor field read from a constant, and
   `descriptive_fit` returning a verdict. Each must be caught.

## Risks
- **A test that names `grain_size` on `Observation`** (`test_influential_paper.py:77`, `test_statistics.py:29`)
  must follow the rename. Only the attribute name changes in those tests, never what they assert. Each such change
  is listed in the packet.
- **Calibration** stays in MPa for grain size. For spall, the plan chose the estimated method only. If the estimated
  method depends on MPa defaults anywhere, spall reports "calibration unavailable" with the reason rather than
  borrow grain-size values.
