# Stage A: draft entries for the assumptions register

Version 2026-11-27 v1. **Approved by the owner on 2026-11-27 with one correction (entry 22 reworded, as below) and entered in `hypocurate/assumptions.json`** (CLAUDE.md, "How we work", items 11 and 12). The register code now also accepts the step names "stage-a" and "stage-b" (owner, same day).
Each entry below becomes one entry of `hypocurate/assumptions.json`, in force, in that merge, with the setting it names
checked by `tests/test_assumptions.py` (reference and value). Nothing is in the register yet: a pending entry must name
a sprint build step (5-12) or "pilot-2" (`assumptions.step_ok`), and Stage A is neither; changing that rule is a change
to the register code, so I have not made it. When an entry is approved as written it is added as written.

"Decided" says who decided: **owner** (with the date of the instruction) or **proposed** (set by me in development on the
development papers, for the owner to approve, change or reject). Values are as committed on `stage-a-reader` at
`b249bd8`. The figure tool's decisions 2-4 were made by the owner on 2026-11-27 (entries 26, 27; no plot veto).

## Reader and spending (operational)

| # | Key | Statement | Value; setting | Decided |
|---|---|---|---|---|
| 1 | `stage_a_budget` | Every Stage A model request reserves its largest possible cost against a hard budget for the whole of Stage A before it is sent; a request that would take the total past it is not sent. Recorded in its own hash-chained ledger outside the repository; not counted in `model_call` until Stage B joins the two. | $150; `hypocurate.reader.ledger:BUDGET_USD` | owner, 2026-11-27 (CLAUDE.md rule 12 amendment) |
| 2 | `reader_model` | The paper reader is Claude Sonnet 5.5 at effort high, with up to 64,000 output tokens, given the PDF directly (pymupdf text used only to check quotes). | `hypocurate.reader.read:READER_MODEL`, `READER_EFFORT`, `READER_MAX_TOKENS` | owner, 2026-11-27 (A6: PDF directly, not Docling); model and effort proposed (raised to high after Paper 22's tables were sampled) |
| 3 | `figure_reader_model` | The Figure Reader is Claude Opus 5.5 at effort medium, up to 8,000 output tokens. | `hypocurate.reader.figures.reader_model:FIGURE_MODEL`, `FIGURE_EFFORT`, `FIGURE_MAX_TOKENS` | owner, 2026-11-27 (Opus); effort and limit proposed |
| 4 | `tool_configurations` | What each tool adds is measured as additive passes on one fixed text-only reading: A text only, B plus named formulas, C plus figures. The same design is used in Stage B; there is no separate one-agent demonstrator. | `hypocurate.reader.agent:CONFIGURATIONS`; `hypocurate.reader.figure_pass:CONFIGURATION` | owner, 2026-11-27 |
| 5 | `freeze_before_test_papers` | Each reading configuration is frozen (fingerprinted, pinned in a test) on the development papers before the test papers are read once; no later change may be motivated by a test paper, and a test paper that breaks the code is recorded as a failure, not fixed and re-read. | `hypocurate.reader.freeze:fingerprints`, `formula_pass_fingerprints`, `figure_tool_fingerprints` | owner, 2026-11-27 |

## Profile and test (scientific, statistical)

| # | Key | Statement | Value; setting | Decided |
|---|---|---|---|---|
| 6 | `spall_profile_model` | Spall strength: log10 spall strength against log10 strain rate, one baseline per material, slope shared, standard errors clustered by paper, one-sided k > 0 at alpha 0.05, only materials with at least 2 distinct strain rates. | `profiles/spall_strength.json` test block (fingerprint `1dd3cdb5…`); `hypocurate.pipeline.statistics:MIN_DISTINCT_PREDICTOR_VALUES` = 2 | owner, 2026-11-27 (CLAUDE.md rule 6, profile b) |
| 7 | `model_transformations` | A profile's outcome and predictor transformations are chosen from a fixed list. | identity, log10, inverse square root; `hypocurate.profiles:TRANSFORMATIONS`, `hypocurate.pipeline.statistics:TRANSFORMATIONS` | owner, 2026-11-27 (rule 6) |
| 8 | `spall_fixed_minimums` | The spall test's fixed minimums. | 30 records, 5 materials, 10 papers, 10 residual degrees of freedom; spall profile `test.sufficiency` | owner, 2026-11-27 (A5 plan) |
| 9 | `spall_plan_v1` | The locked spall plan: unstated test temperature assigned as ambient only when the paper states no temperature for any record and reports no heated or cooled tests, else excluded as scope not confirmed (with a sensitivity set excluding assigned temperatures); explosive loading in the primary set by a coded category list and a fixed mapping of the 15 experiment labels, flyer-plate impact one category, a sensitivity set without explosively driven tests, an unmappable label = scope not confirmed; a fourth run on the human records without the plan. | `offline/plans/spall_strength_v1.json`, SHA `94b4ecc6…`; `hypocurate.offline.plan:UNSTATED`, `RUNS` | owner, 2026-11-27 |
| 10 | `material_identity_spall` | Material identity for the spall profile is a normalized label (element names as symbols, words sorted). Known false match: Cu-10Ta = Ta-10Cu. | `hypocurate.scoring.profile_score:material_key` | proposed (A4); the known false match documented |
| 11 | `formula_library` | The reader may use only named formulas from a fixed library in code; no expression a model writes is evaluated. The spall profile allows nine (the acoustic form, the acoustic form with a correction quoted from the paper, the two-sound-speed form, stress and shear stress at the elastic limit two ways, bulk sound speed and elastic moduli from sound speeds, strain rate from the unloading). | profile `reading.formulas`; `hypocurate.reader.formulas:LIBRARY` | owner, 2026-11-27 (rule 14) |

## Reading, checking and choosing values (data handling)

| # | Key | Statement | Value; setting | Decided |
|---|---|---|---|---|
| 12 | `source_tags_priority` | Every value carries a source tag; code chooses among a record's candidates by the profile's priority; candidates of the best tag that disagree beyond the tolerance are a conflict, not averaged. | stated > calculated > figure > figure by eye; `hypocurate.profiles:SOURCE_TAGS`, profile `source_priority` | owner, 2026-11-27 (rule 2) |
| 13 | `quote_required` | A stated value and every formula input need a quote found in the paper's text; a figure value needs its figure identifier and measurement record instead. A value failing its check is kept with its status, never dropped. | `hypocurate.reader.records:check_value`, `STATUSES` | owner, 2026-11-27 (rule 2) |
| 14 | `quote_matching_levels` | A quote is found exactly, then with spaces removed, then (for at least 12 letters and digits) by letters and digits only, for fonts that map symbols to control characters (Paper 22). | `hypocurate.reader.records:ALNUM_MIN` = 12 | proposed (A6) |
| 15 | `powers_of_ten_need_a_caret` | A number is read as a power of ten only when written with a caret or superscript; "105000" is not 10^5000. | `hypocurate.reader.values:parse` (regression tests) | proposed (A6) |
| 16 | `reader_not_told_direction` | The reader is not told the claim, its direction, the plan or other papers' values. | `tests/test_profiles.py::test_the_reading_text_does_not_state_the_claim_or_its_direction`, `tests/test_reader_agent.py::test_the_reader_with_tools_is_not_told_the_claim_or_a_direction` | owner, 2026-11-27 (rule 2) |

## Scoring and split (statistical)

| # | Key | Statement | Value; setting | Decided |
|---|---|---|---|---|
| 17 | `scoring_tolerance` | A reader's value matches the reference within 2% (relative); a side table at 0.5% and 5%. | 0.02; [0.005, 0.05]; profile `scoring` | owner, 2026-11-27 |
| 18 | `field_groups` | Scores are reported in three field groups. | core, external_reference, other; profile `scoring.field_groups` | owner, 2026-11-27 |
| 19 | `development_test_split` | Development papers 3, 7, 15, 16, 18, 22, 27 and 28 (3, 22 and 27 fixed, then a seeded draw of 1 vector and 4 raster papers); the other 22 are test papers. | `hypocurate.scoring.split:SEED`, `FIXED_DEVELOPMENT`, `DRAW_VECTOR` = 1, `DRAW_RASTER` = 4 | owner, 2026-11-27 |

## The figure tool (data handling; all developed on the development papers only)

| # | Key | Statement | Value; setting | Decided |
|---|---|---|---|---|
| 20 | `figure_matching_rule` | A marker or trace is matched to a record only by a quantity the paper states for that record (its x value within max(2 × the reading's spread, 1% of the axis range), or a printed label equal to exactly one record's stated quantity) or a printed label equal to exactly one record's sample ID after normalizing spaces, case and hyphens; otherwise unmatched and counted. The match method is kept with each value. | `hypocurate.reader.figures.plots:match_markers` | owner, 2026-11-27 |
| 21 | `figure_disagreement_recorded` | Every figure value with a stated value of the same field on its record is compared; both values and the gap are recorded, a gap over the scoring tolerance is a disagreement, and the stated value still wins. | `hypocurate.reader.figure_pass:compare` | owner, 2026-11-27 |
| 22 | `overlay_veto_and_by_eye` | The Figure Reader's verdict on code's overlay can only veto it; its own reading by eye is a cross-check (a gap over 5% of the axis range flags the measured value, and a flagged value is withheld with the status "flagged, not used", as entry 29 states) and, when the measurement fails or is vetoed, a fallback under the tag "figure_by_eye", ranked below measured values and never merged. | `hypocurate.reader.figures.traces:BY_EYE_FLAG` = 0.05, `use` | owner, 2026-11-27 (rule 2); the 5% flag proposed; reworded by the owner on approval |
| 23 | `trace_recovery_rule` | A trace gives a pullback only when it rises again after its first prominent minimum by at least 30% of the pullback; a trace with no such rise is recorded as "no recovery" and gives none. | `hypocurate.reader.figures.traces:RECOVERY_SHARE` = 0.3 | proposed (developed on Paper 22 Fig. 2 against its Table I) |
| 24 | `trace_peak_and_minimum` | The peak is the highest point of the trace after a 7-point median smoothing; the minimum is the first after the rise whose prominence is at least 2% of the highest velocity and 8 times the trace's noise; the unloading slope is fitted over the middle 60% of the fall. | `traces:SMOOTH` = 7, `PLATEAU_BAND` = 0.0, `MIN_PROMINENCE` = 0.02, `NOISE_FACTOR` = 8 | proposed (development round 5; the plateau median, 0.15, read 2-9% low) |
| 25 | `trace_following` | Traces are followed from an anchor column by column (the owner's prototype, its pixel sizes scaled to the frame); solid traces may miss 20 columns, dashed 34, dotted 14 (prototype pixels); colours of their own are anchored by code. | `traces:GAP`, `WIDEN`, `FOLLOW_TOL`, `RUN_MAX`, `ERASE`, `CROSSING`, `TRACE_TINT_RESIDUAL` | proposed (development rounds 4-6) |
| 26 | `figure_material_pool` | A plot series whose legend names a material is matched among that material's records only; it narrows the candidates and never assigns by itself. Each value's measurement record says whether it was used. | `hypocurate.reader.figure_pass:MATERIAL_POOL` = true | owner, 2026-11-27 (freeze report, decision 2) |
| 27 | `figure_plain_formula_tag` | Formulas applied to figure inputs (the plain acoustic form for spall strength, the strain rate from the unloading slope) never give a record candidate. They are computed and kept apart under the tag "figure_plain_formula", with their formula and inputs: not a tag the profile's source priority or the locked plan admits, so never in the primary set or any sensitivity set. A11 reports, for development and test papers separately, how many records gain a spall strength or strain rate this way and their error against the human-curated values. No change to the locked plan. | `hypocurate.reader.figure_pass:PLAIN_FORMULA_TAG` = "figure_plain_formula"; `FigureResult.plain_formula` | owner, 2026-11-27 (freeze report, decision 3) |
| 28 | `figure_calibration` | Axis labels are snapped to code's tick candidates (or to the label's centre) within 1.5% and each axis is fitted by consensus; crops are read at 300 dpi with a second reading at 220 dpi for the spread; pages are located at 100 dpi with a margin of 2% × 1.5% of the page. | `plots:FIRST_DPI` = 300, `SECOND_DPI` = 220; `pixels:snap`; `locate:PAGE_DPI` = 100, `MARGIN` | proposed (A9 steps 1-2) |
| 29 | `trace_flagged_withheld` | A measured trace value that the by-eye cross-check flags (a gap of more than 5% of the axis range in the peak or the minimum) is withheld with the status "flagged, not used"; the reading by eye is not used for it either; both readings are kept and counted. Like the veto, it only removes a value. | `hypocurate.reader.figures.traces:use`, `BY_EYE_FLAG` = 0.05 | owner, 2026-11-27 (with the freeze approval) |

## Not entered (for Stage B)

The access layer's vocabularies (`hypocurate.access.allowlist:TRANSFORMATIONS` is still inverse square root only), the
stored grain-size names and the database's value fields stay as they are in Stage A and are on the Stage B list (items
12 and 13 of `docs/sprint2/post_pilot_list.md`).
