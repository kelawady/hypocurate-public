# Plan v2.1 and profile v2.1 for the spall test — LOCKED (owner, 2026-11-28)

*Wording (owner, 2026-11-28): "the reference table" is JHU's table. It is not human curation: it was built from Gemini and Claude extractions, kept where the two agreed and hand-checked only where they disagreed. Earlier versions of this document called it the "human table" and its records "human records"; code names and the locked plan files keep their old wording.*

Version 2026-11-28 v1, for the owner's review. Drafted by Claude Code from the owner's decisions 1-7 after development
round 1; no model call. Files beside the locked ones (which stay as they are):

**Locked** by the owner on 2026-11-28 (approved with one addition: change 7), before any held-out paper was read by
version 2; pinned in `tests/test_offline_plan.py::test_the_locked_spall_plan_v2_1_and_profile_v2_1_are_unchanged` and
the register (`spall_plan_v2_1`).

- `hypocurate/offline/plans/spall_strength_v2_1.json`, SHA-256 `1c37574019371d5d368a69fcefe7b5af63a1ce435320de0e4fc1683c94c1c783`
  (plan v2: `16c24bbd…`, unchanged);
- `hypocurate/profiles/spall_strength_v2_1.json` (version number 3), fingerprint
  `f8f231450673c27de06dc7e93ae02538ecfd56eb74bab9c17c20782b63224f69` (profile v2: `49d73946…`, unchanged). Its
  reading instructions and Marsh table are profile v2's companion files; its figure rules a copy of profile v2's.

## 1. When it was written

**Plan v2.1 was written after development round 1's results on the 14 development and diagnosed papers were known,
including the reader's slope under plan v2 (k = −0.16 ± 0.13, "not supported", on those 14 papers only), and before any
held-out paper was read by version 2.** The report says so wherever plan v2.1's numbers appear.

## 2. What does not change

- **The reference-table records:** nothing changes for them. They carry no labels, so under plan v2.1, as under plan v2,
  they meet plan v1's eligibility and give plan v1's results (none of the changes below touches an unlabelled value).
- **The claim, the model, the eligibility rules and the minimums** are those of plans v1 and v2: the claim and the
  question as tested; log10 spall strength against log10 strain rate, a baseline per material, standard errors clustered
  by paper, one-sided at 0.05; the three eligibility rules (both values finite and positive, the 290-300 K band with the
  paper-level rule for an unstated temperature, the loading category with explosive loading in the primary set); 30
  records, 5 materials, 10 informative papers, 10 residual degrees of freedom; the calibration statement; the four runs;
  the paper groups. A test pins this (`tests/test_offline_plan.py::test_the_plan_v2_1_draft_differs_from_plan_v2_only_as_listed`).

## 3. Every change from plan v2 (and profile v2), with its reason and the round 1 evidence

| # | Change | Where | Reason (owner's decision) | Round 1 evidence |
|---|---|---|---|---|
| 1 | **Duplicate rule:** a possible-duplicate record (made from a figure point) is left out of the primary set when its paper has any record of the same material that did not come from a figure point; a material whose only records are figure-point records keeps them, labelled. `keep_possible_duplicates` puts the left-out ones back | plan: `duplicate_rule.kind` | Decision 1 | 187 new figure records; about 166 are shots already in the papers' tables, unmatched because their labels name a series or condition (follow-up B3). Plan v2's rule (same values within 2%) caught none of them. On round 1's records this leaves out 15 and the primary set falls to 79 records, 9 papers (below the 10-paper minimum) |
| 2 | **New label `readings disagree`** in the primary set, with the set `drop_readings_disagree` | profile: `labels`; plan: `labels_in_primary`, `sensitivity` | Decision 2 (each paper read twice, combined; the first reading's value used where they differ) | One reading lost Papers 11's and 13's strain rates (follow-up B5) |
| 3 | **New label `average slope`**, out of the primary set, with the set `add_average_slope` | profile: `labels`; plan: `sensitivity` | Decision 4 (a trace gives a strain rate for the primary set only by the steepest measured slope) | Against printed strain rates the steepest slope's median ratio was 1.00 (17 records), the average slope's 0.74 (27 records) (follow-up B1); 21 of the 94 eligible records used the average slope. The steepest-slope check rests on two papers: Paper 27 (agrees) and Paper 15 (about 40% low) |
| 4 | **Preference `narrower_series`:** when series values of one field disagree, the one stated for the narrower group wins; the other is `alternate` | profile: `conflict_preferences` | Decision 3 | Paper 13 states its loading rate for all samples (0.13-1.5 × 10⁶ s⁻¹) and for the thin ones (about 10⁶ s⁻¹) |
| 5 | **Preference `not_strictly_last`:** a value labelled `not strictly the field` is used only when the field has no other candidate allowed in the set | profile: `conflict_preferences` | Decision 6 | Paper 10's model-imposed strain rate, against rates derived from its traces |
| 6 | **Label sets act on spall strength and strain rate only** (inherited labels included); other fields use the primary set's rules; rule sets (such as `exclude_assigned_temperature`) unchanged | plan: `label_sets_scope` | Decision 5 | Plan v2's `stated_only` kept 0 records and `drop_series_value` 3, because almost every material, temperature and experiment type carries `series value` (follow-up C) |
| 7 | **Record rule `assumed room temperature`:** when a paper states an initial temperature only for specific named shots, a shot it gives no temperature for gets 295 K, labelled `assumed room temperature` (tag "assumed", ranked below every paper value). Not when the paper describes a heated or cooled series without saying which shots belong to it (it reports a non-ambient test but no record carries a temperature outside the band). The label is in the primary set; `exclude_assigned_temperature` also drops these records (in every field). The plan's eligibility rules and the reference-table records do not change | profile: `record_rules`, `labels`; plan: `labels_in_primary`, `exclude_assigned_temperature.also_drop_labels` | Owner, at the plan v2.1 review | Paper 27 (follow-up B4): the paper states a temperature for one shot only (FY18-30, 73 °C, in a table footnote) and nothing for the other 14, which plan v2's band rule marks "scope not confirmed"; the reference table assigns them room temperature |

**Changes in code and instructions, not in the plan or the profile** (each in the register, each with tests), which
apply to every version 2 reading, under plan v2 and v2.1 alike:
- a possible duplicate is decided when the record is made (A1; a bug: reference values hid it);
- an axis naming several quantities gives a field only through the series' legend (Paper 12's fig. 5a; a bug);
- each paper read twice and the readings combined (decision 2);
- the reading instructions: the caveat narrowed, and a rate standing in for the strain rate recorded (decision 3);
- a bare power of ten followed by a unit read as the power, in version 2 only (decision 6; Stage A's parser frozen);
- labels matched by their words too (decision 7; Paper 10's traces).

**What the changes do to plan v2 itself:** plan v2 stays as locked. Two of the new labels are not in its lists, so
values carrying `readings disagree` (first readings' values where the two readings differ) and `average slope` fall
out of plan v2's sets; plan v2 is reported with that said, and with its two degenerate sets shown as degenerate.

## 4. In the report

Plan v2 and plan v2.1 side by side, each with all its sets; the reference-table records under both (equal to plan v1);
the reader's records under both, with plan v1's results beside them; the three paper groups apart; the test on all 30
papers said to be not blind (11 of the 14 papers informative in the reference-table records are development or diagnosed papers).

## 5. The version 2 freeze

`hypocurate/reader/v2/freeze.py` fingerprints, beyond the profile's own fingerprint: the reading instructions, the
Marsh table (with its mapping rule and the 14 papers' mappings), the mapping code, the figure rules, the version 2
prompts (text reading and by-eye requests), version 2's code and the plan runner, the frozen Stage A tools it runs, and
the locked plan's fingerprint. It is pinned when the owner approves the freeze report, before the held-out read.
