# Reader version 2: the plan (for the owner's approval; no code before it)

*Wording (owner, 2026-11-28): "the reference table" is JHU's table. It is not human curation: it was built from Gemini and Claude extractions, kept where the two agreed and hand-checked only where they disagreed. Earlier versions of this document called it the "human table" and its records "human records"; code names and the locked plan files keep their old wording.*

Version 2026-11-28 v2: **approved by the owner with five changes** (section 0). Branch `reader-v2` from `main` (`838c641`). Principle (owner): collect what a careful human
curator collects; **label, don't discard**. Stage A's numbers, plan v1 and its results stay reported as they are.
Version 2 is reported beside them, never mixed with them, and **its fixes followed the Stage A diagnosis** (gap analysis,
sections 2-8), which looked at 14 of the 30 papers; this will be said plainly wherever version 2 numbers appear.

## 0. The owner's approval and changes (2026-11-28)

1. **Accuracy by label:** for each label, how many values and how many agree with the reference table, on each of the three
   paper groups.
2. **Fix 5, figure points:** before a point becomes a new record, it is matched to an existing record by anything the
   paper prints (shot label, impact velocity, thickness, temperature). A matched point completes that record, labelled
   `from figure`. Only unmatched points become new records, flagged `possible duplicate`.
3. **Plan v2 keeps plan v1's loading categories, temperature rule and model unchanged.** Explosive loading stays in the
   primary set, with the sensitivity set that drops it. Only the label rules and the minimums are open.
4. **Minimums:** options laid out, but not a power-based one computed from plan v1's results. The report says the
   minimums were reviewed after plan v1's results were known.
5. **The test four ways again under plan v2** (reader and reference-table records, each with and without the plan), with plan v1's
   results beside them.

6. **(Owner, 2026-11-28, later.)** In the accuracy-by-label table, `range midpoint` disagreements are shown apart
   from other disagreements, with what the reference table used (the lower end of the range, in Papers 22 and 13).

7. **(Owner, 2026-11-28, decision 3 after round 1.)** The report shows Paper 13's strain rates under `range midpoint`
   and `not strictly the field`, says what the reference table used (the lower end for thick samples, 10^6 for thin), and
   gives Paper 13's share of the slope information.

8. **(Owner, 2026-11-28, decision 4 after round 1.)** The report prints the B1 validation table per paper as it is and
   says plainly that the steepest-slope check rests on two papers: Paper 27, where it agrees, and Paper 15, where it
   is about 40% low. It says which method gave Paper 12's values 2-9 times below the reference table's: in round 1, the
   steepest measured slope for VA0-300 (1.9 times below) and VA0-470 (3.6), the average slope for VA0-610 (8.7).

9. **(Owner, 2026-11-28, decision 5 after round 1.)** Plan v2 is still reported as locked, with its two degenerate
   sets (`stated_only`, `drop_series_value`) shown as degenerate and the reason given (series-labelled context values).

**Budget:** version 2 runs under the Stage A ledger, within the $150 total ($82.15 left), with a hard stop per run; a
round that would pass its stop stops and is reported. **Decisions, one at a time, in this order:** the CLAUDE.md rule 2
wording, the profile v2 conflict preferences, the plausible ranges, the reference table's sources, the plan v2
minimums. Code that depends on none of them (units, quote search, the Stage A bugs) may start now; no push or merge
without the owner's go.

## 1. How version 2 sits beside Stage A

- **Stage A stays frozen.** The text-only reader, the formula pass and the figure tool keep their pinned fingerprints
  and their tests. Version 2 is new code beside them (`hypocurate/reader/v2/`, a profile `spall_strength` version 2 in
  its own file, plan v2 in its own file), with its own freeze. Nothing in Stage A's frozen files changes, so the
  Stage A results remain reproducible.
- **Three paper groups** (register `diagnosed_test_papers`): 8 development and 6 diagnosed papers (14) for developing
  version 2; 16 held-out test papers read once, after the version 2 freeze, never opened before.
- **Model calls only where the change needs the model.** Most fixes are code applied to the model's saved answers
  (units, quote search, conflicts, formulas, labels, figure matching, the reference table), re-run at no cost. The model
  is asked again only for: series-level values (the reader's instructions change), the reader's own reading of a power
  of ten, and figures by eye where code cannot read a figure.

## 2. The fixes, in order of records recovered

"Records recovered" counts reference-table records with both a spall strength and a strain rate that version 2 would
give both values to, on the 14 development and diagnosed papers (gap analysis sections 2, 7 and 8). These are expected
by construction (the fixes were designed on these papers); the held-out 16 will show what they are worth elsewhere.

| # | Fix | What changes | Label on the value | Expected records recovered (14 papers) | Informative papers expected to gain |
|---|---|---|---|---|---|
| 2 | **Series-level values** | A value the paper states once for a series or condition is carried to every shot in it, unless the paper excludes that shot. A range is kept as a range; its midpoint is used. A quantity the paper says is not strictly the field is kept with a second label | `series value`; `range midpoint`; `not strictly the field` | **29** (Paper 13: 25 thick + 4 thin shots, both "not strictly the field") | Paper 13 |
| 1 | **Units** | Accept prefixed units (µs⁻¹ and the like), a multiplier written after the unit ("s−1 × 10^4"), and a power of ten whose caret the text layer lost when the reader itself read it as a power of ten. Plausible ranges per field (profile v2) catch slips. A unit code cannot confirm keeps the value with a label, never a refusal | `unit unverified` (only when unconfirmed) | **29** (Papers 11: 4, 17: 13, 25: 12) | Papers 11, 17, 25 |
| 4 | **Conflicts and formulas** | No conflict drops both values: the profile names the preferred source or method; the other is kept as an alternate. Per-shot spall strength by the plain acoustic formula from printed inputs (and the back-calculation of a pullback from a printed spall strength) | `alternate`; `derived` (with formula and inputs) | **15** (Paper 27; FY17-17 excluded: the paper says it did not spall) | Paper 27 |
| 3 | **Quote check** | Search around the quote (the page and its neighbours, tolerant matching), not only the exact string. A value the check still cannot confirm is kept | `unverified` | 0 records with both values newly complete (Paper 22's 13 magnesium strain rates are fixed by #2 or #3 together; Paper 22 is already informative) | — |
| 5 | **Figures** | Traces: the Figure Reader's vision reading is primary and the pixel measurement the cross-check (the version 2 run showed by eye closer in 27 of 33). Figures code cannot read are read by eye. Points on plots of profile fields that match no record become new records, flagged as possible duplicates. Spall strength and strain rate derived from the trace's pullback and unloading slope | `by eye`; `from figure`; `possible duplicate`; `derived` | **0-17** (Papers 10: 8 and 12: 9; uncertain: their traces and markers did not match records in Stage A, so they may become new records rather than complete these) | Papers 10, 12 (uncertain) |
| 6 | **Reference constants** | A cited table of density, sound speeds and melting point for pure metals and common alloys, used only when the paper gives none | `reference value` (scored separately) | 0 records with both values directly; makes #4's formula possible where a paper prints a pullback but no constants (count UNVERIFIED until the table exists) | — |
| 7 | **Stage A bugs** | `fit_axis` refuses an axis whose labels all snap to one position (5 crashes); a series on an uncalibrated right axis is not read on the left (Paper 25 Fig. 8) | — | 0 records with both values (removes 10 wrong spall strengths on Paper 25 and lets 5 figures be read) | — |

**Total expected on the 14 papers:** about 73-90 more reference-table records with both values (29 + 29 + 15 + 0-17),
and the reader's informative papers rising from 7 to about 12-14 of the 30, if those papers' records pass plan v2's
other rules (UNVERIFIED until the plan is locked and run).

**Not copied from the reference table (owner):** no spall strength for a shot the paper says did not spall (Paper 27's
three "no spall" shots); no value copied from another shot (Paper 22's Al-t-27).

## 3. The labels

Every version 2 value carries its source tag (stated, calculated, figure, by eye) as now, plus zero or more labels from
a fixed list in profile v2: `series value`, `range midpoint`, `not strictly the field`, `unit unverified`,
`unverified`, `alternate`, `derived`, `from figure`, `possible duplicate`, `by eye`, `reference value`. Code chooses
among candidates by the profile's order; labels never decide a value, they travel with it to the plan and the report.

## 4. Plan v2 (drafted for review, locked before any version 2 reading)

- **Primary set (owner's default):** every label a human curator would use enters it.
- **Sensitivity sets:** one per label, dropping that label's values in turn (11 sets), plus plan v1's sets that still
  apply (excluding assigned temperatures, dropping explosively driven tests, widening the band, without the most
  influential paper).
- **Minimums: reviewed, not inherited** (options laid out for the owner; no power-based minimum computed from plan v1's
  results; the report says they were reviewed after plan v1's results were known). Plan v1's minimums stay as they
  were for plan v1.
- **Unchanged from plan v1 (owner):** the model (log10 spall strength against log10 strain rate, baseline per material,
  clustered by paper), the temperature rule and the loading categories; explosive loading stays in the primary set, with
  the sensitivity set that drops it. Only the label rules and the minimums are open.
- Drafted from counts only (the Planner sees no outcome values), reviewed by the owner, locked and pinned before the
  first version 2 reading of any paper.

## 5. Protocol

1. Plan v2 drafted, reviewed, **locked**.
2. Version 2 developed on the 14 development and diagnosed papers. Code-only fixes re-run on the saved answers at no
   cost; model calls only for #2, the reader's power-of-ten reading, and figures by eye.
3. **Freeze** (fingerprints pinned in tests), with the owner's approval of a freeze report.
4. The **16 held-out papers read once** by the frozen version 2. Failures recorded, not fixed and re-read.
5. **Report:** accuracy by label (values and agreement with the reference table, per group); the test four ways under plan
   v2 (reader and reference-table records, each with and without the plan) beside plan v1's results; version 2 beside Stage A,
   for the three groups separately (8 development, 6 diagnosed, 16 held-out),
   scored the same way, with plan v1 and plan v2 results side by side; stated plainly that the fixes followed the
   diagnosis of 14 papers.

## 6. Cost estimate and hard stops (UNVERIFIED; from Stage A's per-paper costs)

| Run | Papers | Estimate | Hard stop |
|---|---|---|---|
| Plan v2 draft (Planner, counts only) | — | $0.10 | $1 |
| Development round: text re-read (series values, power-of-ten reading) | 14 | $5-6 | $8 per round |
| Development round: formula pass | 14 | $1.5-2 | $3 per round |
| Development round: figures (traces by vision primary, unreadable figures by eye) | 14 | $8-11 | $13 per round |
| Development rounds in all (2-3 rounds; code-only changes free) | 14 | **$25-40** | per round as above |
| Held-out read, once (text, formulas, figures) | 16 | **$18-24** | $28 |
| **Total** | | **about $45-65** | |

Stage A's ledger has $82.15 left of its $150 budget. Each run's hard stop works as in the version 2 output run (the
ledger's budget set to the total at the start plus the stop; no request that would pass it is sent).

## 7. Time (hours, approximate)

Profile v2 and the label list 3; plan v2 draft 3; fixes 1-4 10; fix 5 8; fix 6 (the cited table) 3; fix 7 2;
development rounds 6; freeze report 2; held-out read and scoring 3; the version 2 report 4; packet, review and merge 4.
**About 48 hours.**

## 8. Where I need the owner

1. **Approve this plan** (or change it).
2. **CLAUDE.md, rule 2:** three changes need your approval as safeguard text. (a) A stated value without a confirmed quote
   is kept, labelled `unverified`, today "a quote is required for every stated value". (b) For traces the vision reading
   is primary and the pixel measurement the cross-check, today the reverse ("code's measurement of the pixels is the
   primary method"; a reading by eye "ranked below measured figure values"). (c) Values derived from figure inputs enter
   the record, today kept apart ("figure_plain_formula", decision 3). I will draft the wording.
3. **Budget:** whether version 2 runs under the Stage A ledger's remaining $82.15 (CLAUDE.md rule 12 names $150 for
   Stage A), and the hard stops above.
4. **Profile v2:** the plausible range per field, and for each conflict kind which value is preferred (for example the
   paper's corrected spall strength over the acoustic one, or the reverse).
5. **The reference table's sources:** which handbooks to cite (I could not open Kaye & Laby in Stage A; the values must
   come from a source you accept, never from a model's memory, CLAUDE.md rule 10).
6. **Plan v2:** the minimums decision, then the lock.
7. **The freeze report**, before the 16 held-out papers are read.
8. **Push and merge.**
