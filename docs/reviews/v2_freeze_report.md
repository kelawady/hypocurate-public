# Reader version 2: the freeze report (for the owner's approval, before the held-out read)

*Wording (owner, 2026-11-28): "the reference table" is JHU's table. It is not human curation: it was built from Gemini and Claude extractions, kept where the two agreed and hand-checked only where they disagreed. Earlier versions of this document called it the "human table" and its records "human records"; code names and the locked plan files keep their old wording.*

Version 2026-11-28 v2 (v1's fingerprint `8c5dc2c5573e37f4ae5d3e30ea2f38213b4a9c8ed3ef3880d77b08e0da8a46dc` before changes 5 and 6 below). Branch `reader-v2` (unpushed). **No held-out paper has been read by version 2.** After the
owner approves this report, the fingerprint below is pinned in `tests/test_reader_v2_freeze.py` (`V2_FROZEN`); from
then on any change to what it covers fails that test and needs the owner's decision, and the held-out runner refuses to
start unless the fingerprint it computes equals the pin.

## 1. The fingerprint

`hypocurate/reader/v2/freeze.py:fingerprints(profile v2.1, plan v2.1's fingerprint)`, computed on the branch after
this report's commit (v2):

**version 2: `d0bbac372ec54ca8130d88636c4b5cdb561fbd3c7d4147b22bcb40cd669274e1`** (SHA-256 of the parts below)

| Part | SHA-256 | What it covers |
|---|---|---|
| `profile` | `f8f231450673c27de06dc7e93ae02538ecfd56eb74bab9c17c20782b63224f69` | Profile v2.1 (`hypocurate/profiles/spall_strength_v2_1.json`, version 3, LOCKED): fields and units, plausible ranges, labels, source priority, conflict preferences (incl. `narrower_series`, `not_strictly_last`), record rule `assumed room temperature`, duplicate tolerance, trace cross-check share, scoring |
| `instructions` | `889af2889de447b3d6762a8882c6a7c24890416d006defe49867fbe3d84a1b8a` | The reading instructions as sent (`spall_strength_v2.reading.md`, profile v2.1's companion): series values, caveat, spalled, purity, a rate standing in for the strain rate |
| `reference_table` | `238618a69f5c1f6b226423833485c5917442a9fb3dbc743dde7fa33156648d7c` | The Marsh table (`spall_strength_v2.reference.json`): 13 entries with c₀, ρ₀ and pages, the mapping rule B and the 14 papers' mappings |
| `mapping_code` | `3820e00be152b8dbdd05436a0f8893c49c91d2432b8ec0112c054f7c5d581c9b` | `reader/v2/reference.py` (applies the mapping rule) |
| `figure_rules` | `f1b667086b95cc0887aa073b13c0e651a523582423118ddbb1c158c5a50b3b59` | `spall_strength_v2_1.figures.json`: axis titles, units, label units |
| `prompt` | `e27719f640ba3c6591273ce8ecb6e56d73c3e451eaf443496b8879ece31062a6` | The text reading as sent: system prompt, request text, output schema, model `claude-sonnet-5-5`, effort `high`, **output limit 128,000**; the Figure Reader's by-eye requests and schemas |
| `code` | `5b16469300257bfd5a704d2c80968b678eba664b4b83d47fe2681ba09a0b261b` | Version 2's code: `reader/v2/` `__init__`, `units`, `quotes`, `records`, `reference`, `read`, `by_eye`, `figure_pass`, `figures`; the plan runner `offline/run_v2.py`; and **what it relies on outside Stage A's pins** (added in this report, section 3): `profiles/__init__.py`, `offline/plan.py`, `offline/run.py`, `offline/categories.py`, `pipeline/statistics.py` |
| `stage_a_tools` | `db9426c9036e07a5318bfcb465b5ef955f353f05385c75f43d143f864ca55223` | The frozen Stage A pieces version 2 runs: the formula pass's fingerprints (`reader/agent.py`, `reader/formulas.py`, the text-only reader) and the figure tool's files (`reader/figures/plots.py`, `traces.py`, `locate.py`, `reader_model.py`, `pixels.py`, `figure_worker.py`) |
| `plan` | `1c37574019371d5d368a69fcefe7b5af63a1ce435320de0e4fc1683c94c1c783` | Plan v2.1 (`hypocurate/offline/plans/spall_strength_v2_1.json`, LOCKED) |

The pin test will hold the `version_2` value.

**Also relied on, and pinned by Stage A's own freeze** (`tests/test_reader_freeze.py`, unchanged): the text-only reader
`e4ad1252…` (`reader/values.py`, `records.py`, `read.py`, `client.py`, profile v1's instructions), the formula pass
`889de34b…`, the figure tool `1f2b3b87…`, and the scoring code (`scoring/profile_score.py`, `reference_table.py`,
`reader/compare.py`).

**Outside the repository, not in the fingerprint; their SHA-256 recorded here:**

| Script | SHA-256 | Use |
|---|---|---|
| `~/hc-work/spall/scripts/v2_round.py` | `1ba6260c6ecd044f736fe4437e4108836f87135ea726e0eff470f0cdfb18861f` | The runner. Its held-out mode (added before this report) reads the 16 held-out papers only, every part once, and refuses unless version 2's computed fingerprint equals the pinned `V2_FROZEN`; checked to refuse now (no pin) |
| `v2_report.py` | `7569f5d55dcbafd7b88136d01181ec7a1f51d4249b681e2fdd032a9633001a13` | Scoring report (Stage A beside version 2; labels) |
| `v2_report_r2.py` | `af239df422081251700c80996a9c81faf088787ccacdde28576c36c39966143c` | The round 2 tables (plans side by side, Paper 13, B1, Paper 12, agreement, the owner's report-only tables) |
| `v2_recombine.py`, `v2_reread.py` | `3ffc777a52203f4061a9f89ff63ef983aa749b3e81e83c2f50919377e4fbcd04`, `e30687a0c53b716c0c060f30ba42d5cae5c92586e7200d81822fda04d4e730b8` | Round 2 only (re-combination at no cost; the three re-reads) |

The reference tables and the 30 PDFs stay outside the repository. No container image is used by any of this, so no image
digest is recorded.

## 2. What version 2 is at the freeze

Every change since plan v2.1 was locked, each with tests and a register entry:

| Change | Kind | Register |
|---|---|---|
| A range in brackets sharing one power of ten read as a range | bug | `v2_bracketed_range_parse` |
| Readings paired by label (case, spaces, punctuation ignored), then the matcher in either direction, then the safety net | bug (owner's rule) | `v2_two_readings` |
| A bare number in a label counts as an ID when pairing readings | **builder's addition, for the owner's veto** (section 4) | `v2_two_readings` (history) |
| A possible duplicate's flag decided by the reading's own values only | bug | `v2_two_readings` (note) |
| Version 2's output limit 128,000 tokens | owner | `v2_output_limit` |
| The freeze covers what the plan runner relies on | bug (in the freeze) | — (this report) |
| The wrong "affects" text on 8 register entries | text | (the 9th, `v2_label_parts_match`, was right) |
| Scope decided by the quote: the same quote and value on two or more records make a series value | bug (owner's rule) | `v2_scope_by_quote` |
| A derived value counts as the shot's own only when a per-shot input is a value the paper prints | owner ("printed input only") | `v2_scope_by_quote` (history) |

Round 2's final results on the 14 development and diagnosed papers: `docs/reviews/v2_round2_report.md` (v3). In one
line: plan v2.1's primary set 136 records, 11 papers, k = −0.070 ± 0.103, p = 0.74, not supported (reference-table records
k = 0.021 ± 0.074, not supported); these 14 papers shaped the fixes, so this says nothing about unseen papers.

**Known weaknesses carried into the held-out read** (none changed, reported as they are):
1. A range is used at its midpoint; the reference table used the lower end on Papers 13 and 22.
2. A paper that prints only a longitudinal sound speed for an alloy without a Marsh entry gets no rate from its traces
   (Paper 10).
3. Trace-derived strain rates: the steepest-slope check rests on two papers (Paper 27 agrees, Paper 15 about 40% low).
4. Figure records (possible duplicates) carry many values the reference table has no counterpart for (core precision 0.58
   and 0.36 with them, 0.71 and 0.73 without).
5. Plan v2 (locked) is degenerate on two-reading records (2 papers eligible): its label rules act on every field.

## 3. A gap found and fixed while writing this report

`freeze.py` says it hashes everything that decides how version 2's records are checked, chosen and tested, but its
code part left out five files the plan runner imports that no Stage A pin covers (the profile loader and its checks,
the plan checker, plan v1's runner functions, the loading-category classifier, the statistics module). They are now
in the code part. Test: `tests/test_reader_v2_freeze.py::test_the_code_part_covers_what_the_plan_runner_relies_on`
(failed before).

## 4. For the owner before the pin

1. **The builder's addition to the pairing** (section 2): when pairing readings, a bare number counts as an ID. Without
   it the two-direction rule pairs by elimination: once "Shot 1" has paired, "Shot 3 (type I)" fits the one record
   left, "Shot 2", because decision 7's matcher ignores bare numbers. With it, Paper 13's "1" pairs with "Expt. 1"
   and Paper 25's "Shot 1" with "Shot 1 (type I)" (all 29 and 12 checked correct). Keep or remove.
2. **Paper 27's abstract value:** resolved by the owner's rules (scope by quote; derived per shot from printed
   inputs only); Paper 27 now agrees on 15 of 15 (round 2 report, section 3).

## 5. The held-out read, after the pin

The 16 held-out papers (1, 2, 4, 5, 6, 8, 9, 14, 19, 20, 21, 23, 24, 26, 29, 30), read once by the frozen version 2:
two text readings each, combined; Stage A's formula pass; figures (Stage A's saved trace readings reused, data plots
and figures code cannot read read by eye); assembled under profile v2.1; scored; plan v2 and v2.1 run. Failures are
recorded, not fixed and re-read.

| Part | Estimate (UNVERIFIED, from round 2's per-paper costs) | Hard stop |
|---|---|---|
| Text, two readings | $14-17 | $22 |
| Formula pass | about $3.5 | $5 |
| Figures | $3-6 | $9 |
| **Read** | **about $21-26** | **$36** |

Ledger now $97.40 of $150; with the $36 stop at most $133.40.
