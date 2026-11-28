# Plan v2 for the spall test — LOCKED (owner, 2026-11-28)

*Wording (owner, 2026-11-28): "the reference table" is JHU's table. It is not human curation: it was built from Gemini and Claude extractions, kept where the two agreed and hand-checked only where they disagreed. Earlier versions of this document called it the "human table" and its records "human records"; code names and the locked plan files keep their old wording.*

**Locked:** `hypocurate/offline/plans/spall_strength_v2.json`, plan format 2, SHA-256
`16c24bbd30661cd3636d0d212b3b83b9d1bc261b794a1962d0e8f28b67f0a786`, pinned by
`tests/test_offline_plan.py::test_the_locked_spall_plan_v2_is_unchanged` and the register (`spall_plan_v2`), before any
version 2 reading. It records profile `spall_strength_v2` (format 2), fingerprint
`49d739466403…` (`hypocurate/profiles/spall_strength_v2.json`), which holds the owner's decisions 2-5; the Marsh table
and the reading instructions are companion files outside that fingerprint.

Version 2026-11-28 v2: **approved by the owner with two edits** (duplicates; inherited labels) and one statement (reference-table records). Drafted by Claude Code from the owner's decisions of 2026-11-28 (`v2_reader_plan.md`,
`v2_claude_md_drafts.md`, `v2_profile_decisions.md`); no model call. Plan v1 (`94b4ecc6…`) and its results stay as
they are. Plan v2 is locked, and its fingerprint pinned, before the first version 2 reading of any paper.

## 1. What stays from plan v1 (owner: unchanged)

- **The claim and the question as tested:** "Spall strength rises with strain rate"; among metals and alloys whose spall
  was produced by flyer-plate impact (however the flyer was launched) at an initial temperature of 290-300 K, does
  log10 spall strength increase with log10 strain rate, one baseline per material, one shared slope (k > 0)?
- **The model:** log10 spall strength against log10 strain rate, a baseline per material, standard errors clustered by
  paper (informative papers only, small-sample correction), one-sided at 0.05, t on (informative papers - 1) degrees of
  freedom, materials with at least 2 distinct strain rates.
- **Eligibility:** the three rules of plan v1, unchanged: both values finite and positive; the temperature band 290-300
  K with the paper-level rule for an unstated temperature; the loading category with plan v1's label map (explosive
  loading in the primary set).
- **The minimums (decision 5, kept on review):** 30 records, 5 materials, 10 informative papers, 10 residual degrees of
  freedom; the fixed-minimum option. Reviewed after plan v1's results were known; none computed from them.
- **Calibration:** as plan v1.
- **The four runs:** the reader's records and the reference-table records, each under the plan and without it, each
  tested on its own and never pooled; plan v1's results shown beside them.
- **The reference-table records carry no labels** (owner). Their plan v2 runs therefore use plan v1's eligibility and
  are expected to equal the plan v1 results; they are reported, and the report says so.

## 2. What is new: labels

Every value of version 2 carries its source tag and zero or more labels from the fixed list in profile v2. The primary
set takes **every label a human curator would use** (owner's default), which is every label except one:

| Label | What it marks | In the primary set |
|---|---|---|
| `series value` | stated once for a series or condition, carried to each shot | yes |
| `range midpoint` | the midpoint of a stated range is the value used | yes |
| `not strictly the field` | the paper says the quantity is not strictly this field (Paper 13's loading rate) | yes |
| `unit unverified` | code could not confirm the unit | yes |
| `unit reinterpreted` | the printed value was out of range and exactly one unit reread put it in range (decision 3) | yes |
| `unverified` | code could not confirm the quote | yes |
| `derived` | computed by a named formula (spall strength from a pullback, a pullback back-calculated, a strain rate from a slope) | yes |
| `reference value` | a constant from Marsh (1980), used only when the paper gives none | yes |
| `from figure` | a figure point that completed an existing record (matched one record exactly) | yes |
| `possible duplicate` | a figure point that matched several records or none, made a new record | yes, unless it duplicates an eligible record (below) |
| `by eye` | read by the Figure Reader alone (code could not calibrate the figure) | yes |
| `cross-check disagrees` | the trace's vision reading and the pixel measurement disagree beyond the threshold | yes |
| `conflict` | two same-kind candidates disagreed; the first kept (decision 2f) | yes |
| `method: corrected`, `method: two sound speeds`, `method: other` | a stated spall strength not by the acoustic form (decision 2) | yes |
| `outside plausible range` | out of range and no single unit reread fits (decision 3) | **no** |
| `alternate` | the other candidate of a resolved conflict; kept, never the value used | (never used) |

**Labels are inherited (owner).** A derived value carries the labels of every input it was computed from, as well as
`derived` (for example a spall strength from a pullback labelled `by eye` and a density labelled `reference value`
carries `derived`, `by eye` and `reference value`). A sensitivity set that drops a label drops every value carrying it,
inherited or not, and accuracy by label counts inherited labels too.

**Duplicates (owner).** A `possible duplicate` record is left out of the primary set when an eligible record of the
same paper and material already has the same spall strength and strain rate within the duplicate tolerance (profile v2,
2%). It is kept in the records and counted in the report.

## 3. Sensitivity sets (they never change the verdict)

1. **One per label, dropping it:** `series value`, `range midpoint`, `not strictly the field`, `unit unverified`,
   `unit reinterpreted`, `unverified`, `derived`, `reference value`, `from figure`, `possible duplicate`, `by eye`,
   `cross-check disagrees`, `conflict`, and the three method labels together (acoustic spall strengths only): 14 sets.
2. **One adding back** `outside plausible range` (decision 3), and **one putting back the possible duplicates** left out
   by the duplicate rule (owner).
3. **From plan v1:** `exclude_assigned_temperature`, `drop_explosively_driven`, `widen_band_to_600k`,
   `without_most_influential_paper`, and `stated_only` (stated values with no label). Plan v1's `add_figure_by_eye` is
   replaced by the `by eye` set above, since readings by eye now enter the primary set.

## 4. Which claim rests on which papers (owner, decision 5)

- **The test runs on all 30 papers.** Of the 14 papers informative in the reference-table records, 11 are development or
  diagnosed papers (3, 15, 22, 27, 28; 10, 11, 12, 13, 17, 25) and 3 are held out (14, 23, 24). **The test on the
  reader's records is therefore not a blind result**, and the report says so wherever it appears.
- **The 16 held-out papers measure reading accuracy and completeness on unseen papers**: precision, recall, accuracy by
  label (values and agreement with the reference table), and records with both values, against the reference table.
- **The 14 development and diagnosed papers** show what the fixes recover where they were designed; expected by
  construction.

## 5. Record rules (for the report)

- **Values:** chosen per field by profile v2's source priority and conflict preferences; a label never decides a value.
- **Strain rate:** as each paper reports it (per shot, or carried from a series statement), or derived from a trace's
  unloading slope.
- **Spall strength:** the acoustic form preferred where a paper states two methods; non-acoustic values labelled with
  their method and counted in the report.
- **Not copied from the reference table:** no spall strength for a shot the paper says did not spall; no value copied
  from another shot.

## 6. Before the lock

Profile v2 is written (with the labels, ranges, conflict preferences and the Marsh table), its fingerprint goes into
plan v2, the plan format's checks are extended for labels (format 2), and plan v2 is locked with the owner's approval,
then pinned in a test and the register, all before any version 2 reading.
