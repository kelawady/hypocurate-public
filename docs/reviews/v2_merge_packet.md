# Review packet: merging reader version 2 to main

Version 2026-11-28 v1. Branch `reader-v2` (unpushed), from `main` at `838c641`. Written for the second-model review
(ChatGPT); its review is advice, and the tests decide. **No push or merge without the owner's go.**

**The reference table.** Every comparison in this packet is against JHU's spall table, called **"the reference table"**.
It is not human curation: it was built from Gemini and Claude extractions, kept where the two agreed and hand-checked
only where they disagreed. It is one of the existing tools, not ground truth.
- **Agreement on figure values:** where the reference table gives a value read from a figure, agreement with it is
  agreement between two AI readings.
- **Tolerance:** a 2% tolerance is tighter than a figure reading can support, so every accuracy table below shows 5%
  and 10% beside it.
- **Wording:** the version 2 documents called it the "human table" and its records "human records" until this packet.
  They have been reworded, each with a one-line note. Code names (`reference_records`, `human_both` in the report
  scripts' output) and the locked plan and frozen profile files keep their old wording, because changing them would
  change locked or frozen fingerprints. The register's entries and the Stage A documents are not reworded either.

## 0. What this packet covers

| Part | Where | Status |
|---|---|---|
| Reader version 2 ("label, don't discard") | `hypocurate/reader/v2/` (9 modules), `hypocurate/offline/run_v2.py` | **frozen** (owner, 2026-11-28): fingerprint `d0bbac372ec54ca8130d88636c4b5cdb561fbd3c7d4147b22bcb40cd669274e1`, pinned in `tests/test_reader_v2_freeze.py` (`V2_FROZEN`) |
| Profiles v2 and v2.1 (spall, format 2) | `hypocurate/profiles/spall_strength_v2*.json`, `.reading.md`, `.reference.json`, `.figures.json` | locked |
| Plans v2 and v2.1 | `hypocurate/offline/plans/spall_strength_v2.json` (`16c24bbd…`), `spall_strength_v2_1.json` (`1c37574019371d5d368a69fcefe7b5af63a1ce435320de0e4fc1683c94c1c783`) | locked |
| The profile loader accepts format 2 | `hypocurate/profiles/__init__.py` | **the one change on the live path** (section 3) |
| Plan checker for v2 plans | `hypocurate/offline/plan.py` | offline only |
| CLAUDE.md rule 2: Reader and Figure Reader, version 2 | `CLAUDE.md` | approved by the owner; **for review** (section 4) |
| The register: 29 new entries, none changed | `hypocurate/assumptions.json` | each entered in the merge that made it |
| Reports | `docs/reviews/v2_*.md` | aggregates only |

The branch has 47 commits and changes 48 files (+10,241 / −7). Nothing under `.github/workflows/` or `render.yaml`
changes. The human-made tables and the 30 PDFs are not in the repository.

## 1. The results, stated plainly

The full numbers are in `v2_heldout_report.md` (the held-out read) and `v2_strain_rate_classes.md` (the strain-rate
analysis).

### 1.1 On unseen papers, version 2 is no better than Stage A

On the 16 held-out papers:
- The reference table has both values (spall strength and strain rate) for 54 records.
- Version 2 gives both values for **39** of them and agrees on **31** (2%). Stage A gives **38** and agrees on **31**.

| Group | Reference table with both | Stage A given / agree | Version 2 given / agree |
|---|---|---|---|
| Development (8 papers) | 69 | 38 / 37 | 64 / 49 |
| Diagnosed (6 papers) | 75 | 0 / 0 | 69 / 33 |
| **Held out (16 papers)** | **54** | **38 / 31** | **39 / 31** |

**The gains are on the 14 papers the fixes were designed on.** On the held-out set Stage A had already got 31 of the 54
right. Of the 23 left:
- **22 are in Papers 1 and 2**, the only held-out papers with room to improve:
  - Paper 1: 4 records, none given by Stage A;
  - Paper 2: 18 records, 6 given, none agreeing.
- **The 23rd** is a single disagreement on Paper 24, the same under both.

Version 2 gained 1: a Paper 1 record now given both values. It does not agree, so agreement stays at 31.

### 1.2 Held-out core values

**Version 2:** 746 correct, 104 wrong, 480 missing, 1,195 extra. Recall 0.56, the same as Stage A's.

| Precision | Version 2 | Stage A |
|---|---|---|
| As scored: correct / (correct + wrong + extra) | 746 / 2,045 = **0.365** | 746 / 859 = 0.868 |
| With possible duplicates set aside (710 correct, 93 wrong, 295 extra; recall 0.53) | 710 / 1,098 = **0.647** | — |
| Among values the reference table has an entry for: correct / (correct + wrong) | 746 / 850 = **0.878** | 746 / 817 = 0.913 |

Most of the 1,195 extra values sit on records version 2 made from figure points, which the reference table has no row
for, and on Paper 29's yield-strength plots.

### 1.3 The test on all 30 papers

**The reader's test is not blind,** for two reasons:
- 11 of the 14 papers informative in the reference-table records are development or diagnosed papers, which version
  2's fixes followed.
- **Plan v2.1 was written after round 1's results on those 14 papers were known.**

Both verdicts are "not supported in the sources searched".

| Records | Plan | Eligible | Papers | k ± SE | p | Without Paper 22 |
|---|---|---|---|---|---|---|
| Reference table | v1 = v2 = v2.1 | 157 | 14 | 0.059 ± 0.072 | 0.21 | **0.146 ± 0.029** (139 records, 13 papers, p 0.0001) |
| Version 2 | v2.1 | 178 | 17 | −0.037 ± 0.122 | 0.62 | **0.067 ± 0.136** (153 records, 16 papers, p 0.31) |
| Version 2 | v2 | 16 | 3 | — | — | insufficient ("data found; not enough to test") |
| Stage A | v1 | — | 7 | — | — | insufficient |

- **Without Paper 22:** this is the "without the most influential paper" set. For the reference table it equals
  "drop explosively driven".
- **Standard errors:** each "±" is one cluster-robust standard error, grouped by paper.
- **Papers:** counts informative papers.

### 1.4 The strain-rate analysis: a new analysis, made after the results were known

**The finding (owner, from digitizing the papers' figures):** the reference table's strain-rate column mixes
quantities. I then classed every reference-table strain rate by what its paper says it is, reading the saved paper
texts after every result was known. The classification is not blind and was not fixed in advance.

Of 214 rates in 16 papers:
- **163 tensile or unloading;**
- **43 compressive or plastic-wave** (Papers 1, 2, 12);
- **8 model** (Paper 10, an imposed strain rate from the modelling section).

The two judgement calls:
- **Paper 11:** its "initial damage rate" is the unloading slope over twice the bulk sound speed, so it is classed as
  tensile.
- **Paper 13:** classed as tensile, but the paper says it does not interpret its quantity as a strain rate, and the
  reference table gives a paper-wide range's ends. It is shown both ways.

With only tensile or unloading rates:

| Records | Paper 13 | Eligible | Papers | k ± SE | p | Outcome |
|---|---|---|---|---|---|---|
| Reference table (plans v1 = v2 = v2.1) | tensile | 139 | 12 | 0.058 ± 0.081 | 0.24 | not supported |
| Reference table | unclear, removed | 110 | 11 | 0.032 ± 0.097 | 0.38 | not supported |
| Version 2 (plan v2.1), compressive and model candidates removed | tensile | 170 | 17 | −0.037 ± 0.122 | 0.62 | not supported |
| Version 2 (plan v2.1) | unclear, removed | 141 | 16 | −0.048 ± 0.133 | 0.64 | not supported |

- **Without Paper 22, reference table:** 0.162 ± 0.030 (p 0.0001), and 0.187 ± 0.038 with Paper 13 removed.
- **Without Paper 22, version 2:** 0.067 ± 0.136 (p 0.31).
- **Version 2's candidates:** they are removed from the record's values, and the frozen `V2.choose` chooses among the
  rest. Only Paper 10's 8 records leave the primary set, and they carried no slope information.
- **Stage B list item 21 (owner):** the spall profile defines strain rate as the tensile (unloading) rate; a
  compressive, plastic-wave or model rate is recorded with its own label and kept out of the primary set.

### 1.5 Accuracy by label, at 2%, 5% and 10%

These are the figure-related labels on values version 2 used on records paired with the reference table. Each cell:
values agreeing at 2% / 5% / 10%, of all values with that label.

| Label | Development | Diagnosed | Held out |
|---|---|---|---|
| derived | 217 / 250 / 251 of 255 | 27 / 40 / 40 of 58 | 168 / 183 / 187 of 197 |
| from figure | 12 / 13 / 13 of 22 | 0 / 1 / 1 of 7 | 8 / 13 / 19 of 31 |
| by eye | 1 / 3 / 4 of 12 | — | 2 / 3 / 3 of 3 |
| possible duplicate | 6 / 7 / 8 of 9 | — | 130 / 143 / 148 of 148 |
| cross-check disagrees | — | 0 / 0 / 0 of 2 | 0 / 2 / 4 of 6 |
| average slope | 0 / 0 / 0 of 1 | 0 / 0 / 0 of 1 | 0 / 0 / 0 of 4 |
| reference value | 0 / 66 / 67 of 68 | 0 / 6 / 16 of 23 | — |
| range midpoint | 9 / 27 / 39 of 39 | 3 / 3 / 3 of 27 | 10 / 10 / 10 of 51 |
| (no label) | 412 / 416 / 416 of 438 | 371 / 371 / 371 of 371 | 595 / 596 / 596 of 596 |

- **"Reference value"** (Marsh's sound speeds and densities): 0 of 68 agree at 2% but 66 at 5% on the development
  papers. Why the 2% column is empty has not been checked value by value.
- **"Range midpoint":** the reference table took a range's lower end where version 2 takes its midpoint (a known
  weakness, carried into the freeze).
- All labels are in the held-out report, section 4.

### 1.6 The held-out failures, as recorded (not fixed, not re-read)

1. **Paper 5:** no record paired. The two readings name the material differently ("Mo shot 1" against "Molybdenum shot
   1 of 4"), so each of its 8 shots is in the records twice.
2. **Paper 6:** 4 records unpaired ("~375 m/s in-situ spall" against "~375 m/s spall experiment (Fig. 1, blue)").
3. **Paper 26:** 2 records unpaired (one reading gave 2 records, the other 4).
4. **Paper 2:** all 6 strain rates disagree with the reference table. Version 2 uses rates derived from the traces
   (3.6–14×10^4 s⁻¹) or the paper's "about 10^5". **The reference table's Paper 2 rates are compressive**: they are
   Fig. 7's "strain rate at the midpoint of the plastic wave" (section 1.4), not the tensile rate.
5. **Extra values** on figure records and on Paper 29.

No reading was truncated. The held-out read cost $16.59 (hard stop $36), and version 2 in all cost $46.14. The Stage A
ledger stands at $114.00 of its $150 budget.

## 2. What version 2 is

The principle (owner): **label, don't discard.**
- A value code cannot confirm is kept with a label, not dropped: "unverified", "unit unverified", "series value",
  "derived", "from figure", "by eye", "cross-check disagrees", "possible duplicate", and the others in profile
  v2.1's list.
- A label never decides a value. Code applies the profile's source priority.
- The locked plan decides whether each label's values enter a set, and each label has a sensitivity set that drops
  it.

How version 2 reads and assembles a paper:
- **Two text readings:** two independent readings per paper, combined by code. Pairing works in three steps: by label
  (case, spaces and punctuation ignored), then the label matcher in both directions, then a safety net (material,
  spall strength and strain rate within 2%). A disagreement is labelled "readings disagree".
- **Tools reused:** Stage A's formula pass and figure tool, frozen and pinned by Stage A's freeze test.
- **Velocity traces:** the Figure Reader's reading is primary and code's pixel measurement is the cross-check.
- **Derived values:** a value derived from a figure by a named formula is labelled "derived" and carries its formula
  and inputs. Code does the arithmetic.
- **Scope:** decided by the quote. The same quote supporting the same value on two or more records makes it a series
  value. A derived value counts as the shot's own only when one of its per-shot inputs is printed (owner: "printed
  input only").

**The freeze** (`hypocurate/reader/v2/freeze.py`) hashes everything that decides how version 2's records are read,
checked, chosen and tested:
- the profile, instructions, reference table, mapping code, figure rules and prompt (output limit 128,000 tokens);
- the version 2 code, and the files it relies on outside Stage A's pins;
- Stage A's tools and the plan.

`tests/test_reader_v2_freeze.py::test_version_2_is_as_frozen` fails on any change to them. The held-out runner refused
to start unless the computed fingerprint equalled the pin.

**After the held-out read nothing in the reader, profile or plans changed** (owner, 2026-11-28). Version 2 is merged as
frozen.

### 2.1 Known weaknesses (carried into the freeze; none changed after it)

1. A range is used at its midpoint; the reference table used the lower end on Papers 13 and 22.
2. A paper that prints only a longitudinal sound speed, for an alloy without a Marsh entry, gets no strain rate from
   its traces (Paper 10).
3. Version 2's trace-derived strain rate is a fit over the middle 60% of the drop, mislabelled "steepest". Against
   printed per-shot rates it is 10 to 51% low on Papers 12, 14 and 15 and within 12% on Paper 27. A steepest-window
   rule fixed on Paper 14 closes the gap on Papers 12 and 14 and part of 15 but overshoots Papers 24 and 27 by up to
   47%. Papers define the unloading slope differently, so no single rule reproduces all of them.
   - **Sensitivity set:** `drop_derived` leaves the derived values out. Under plan v2.1 on all 30 papers it gives 153
     records, 12 papers, k = 0.020 ± 0.132, p 0.44, not supported (primary: −0.037 ± 0.122, p 0.62).
   - **Paper 12's comparison values:** the owner digitized them from Fig. 5c and assigned them to the 300, 470 and
     610 m/s shots in rising order by assumption; the figure does not label them.
   - **The analysis:** an experiment beside the frozen reader, on the saved pixel traces, with no model call.
4. Figure records (possible duplicates) carry many values the reference table has no counterpart for (section 1.2).
5. Plan v2 (locked) is degenerate on records combined from two readings, with 3 papers eligible on all 30: its label
   rules act on every field.
6. Pairing fails when the two readings write a material as its symbol in one and its name in the other (Paper 5;
   section 1.6).
7. A bulk sound speed printed in km/s can be kept unconverted with "unit unverified" (Paper 24), so no trace rate is
   derived.

**Stage B items** (`docs/sprint2/post_pilot_list.md`; owner, 2026-11-28). None is built here.

| Item | What |
|---|---|
| 21 | Strain rate is the tensile (unloading) rate; compressive, plastic-wave and model rates are kept out of the primary set |
| 22 | Rename the trace slope's "steepest" label |
| 23 | Convert a bulk speed printed in km/s |
| 24 | A strain rate from a trace is an estimate: the overall fit and the steepest-window slope as a range, labelled unverified, kept out of the primary set; a paper's own printed or plotted tensile rate is always preferred |
| 25 | Matching figure points, panels and insets to shots (Paper 3 Fig. 6, Paper 18 Fig. 4c, Paper 8's inset) |

## 3. The one change on the live path: the profile loader accepts format 2

`hypocurate/profiles/__init__.py` (diff in Appendix A):
- `check` accepts `format` 1 or 2.
- Every format-2 rule lives in a new `_check_v2`, called only when `format == 2`.
- A format-1 profile, grain size included, goes through exactly the checks it went through before.

**Proof that grain size is unchanged** (A1's byte-identical proofs, re-run on this branch, 2026-11-28): the head
(`e81f44d`) against the code before A1 (`3498ee0`).
- **Setup:** every model call went to the local stub, on two scratch databases restored from a fresh backup of the
  development database (dropped afterwards).
- **The seven dumps are byte-identical on both sides, and identical to those recorded on 2026-11-27:** the run-11-shaped
  rerun, the fixed plan, Planner FCC, Planner BCC, partly sufficient, its narrower question, and the reference runs.

  | Dump | Bytes | SHA-256 |
  |---|---|---|
  | `run11.json` | 9,348,877 | `bb229152100d3d65b6dc4b5b164cf23285f904b3be5191aec01cdda918bcbb5d` |
  | `fixed_plan.json` | 9,904,390 | `5c5b27e97c5c8db35d112e1a7876216a6c5134fe70df956ef3fb2542c182ca50` |
  | `planner_fcc.json` | 9,914,276 | `83cc064c7a00cc92b4e44d6a3eac90269445f5d96f6e9c2bd71ec6633412a5bd` |
  | `planner_bcc.json` | 9,801,305 | `d9f86be9db1670dfaf4aa754e948bebcde278dbb9937964bbb27fa03d2acf4a6` |
  | `partly_original.json` | 21,131 | `31f30687de7cad23a1a613aee3001e9acf8ed552dfaf8e5d33d2b76ebac12826` |
  | `narrower.json` | 9,905,161 | `b172fd484f572a2c675f46078e0e68c2598793513fdd5211d5b4df4993320c4c` |
  | `reference.json` | 227,135 | `4797b3c17da38ae50d9954f38406c5639992ca1097e389faae363d6f5257345f` |

  The dumps and their SHA-256 list are kept in `~/hc-work/a1-run11/proof_v2/`.
- **The plan fingerprints** pinned by `tests/test_a1_profiles.py` (reference plan `830b5343…`, default plan
  `c7390f24…`) pass in the whole suite (section 5).
- **No container image** is used by the proof or the read, so no image digest is recorded.

**A local problem met on the way, not in the code under review:** after the Codespace restart, Postgres crashed (a
server process exited with code 2) each time it copied the development database with `CREATE DATABASE … TEMPLATE`.
- Each time it recovered on its own.
- The development database was then read in full (`pg_dump`) and checked with `pg_amcheck`; both were clean.
- A backup was taken: `~/hc-work/devdb/devdb_0010_before_v2_proofs_20261128T2035.dump`, SHA-256 `3d63a7f6…72cc`.
- The scratch copies were made by restoring that backup instead.

## 4. CLAUDE.md rule 2: for review

The owner approved the version 2 wording of the Reader and Figure Reader in rule 2 (Appendix B). **The question for the
reviewer:** does the wording match what the code does? In particular:
1. **"A label never decides a value":** check `v2/records.choose` and `offline/run_v2._values_for`.
2. **"Nothing the paper does not print is copied from another shot":** check `v2/records._series_by_repetition`,
   `is_series` and how series values are carried to shots.
3. **"Never merged or averaged"** (the trace cross-check): check `v2/figure_pass` and `v2/figures`.
4. **"A figure point completes an existing record only when the printed quantities identify exactly one record":**
   check `v2/figure_pass.label_parts` and its matcher.

The threat model is unchanged: the reader returns text only, and its two tools are trusted code (rule 14).

## 5. Tests and the suite

- **New tests:** 100 test functions in `tests/test_reader_v2_*.py` and `tests/test_offline_run_v2.py`, plus additions
  to `tests/test_offline_plan.py` and `tests/test_profiles.py`. The fixes were written with failing tests first, and the
  mutation checks are named in the commit messages.
- **The freeze pin:** `test_version_2_is_as_frozen`.
- **Register:** 29 new entries, each naming its setting and the tests it relies on; `tests/test_assumptions.py`
  checks each reference and value.
- **The whole suite, locally:** **3,032 passed, 0 failed, 1 warning** (pydantic's `ReadOnly` warning, as in Stage A's runs) in 47 min 14 s, on `e81f44d` plus this packet's document changes. Twelve tracebacks print after the last test: SQLAlchemy finalising pooled connections after the suite's teardown had dropped its test databases (`AdminShutdown`, "terminating connection due to administrator command"). They are not failures, but Stage A's suite logs had none; reported, not investigated. The documents changed after the run started (this packet, the Stage B list, a note in `v2_strain_rate_classes.md`); the private-material test was re-run on them and passes.

## 6. Deploy and revert

- **On the live site** the merge changes only what `/assumptions` shows: 29 more entries, 279 in all.
  - The reader, its tools and its ledger are offline and are not in the deployed path.
  - The profile loader's change is proven inert for grain size (section 3).
  - No migration, no workflow change, no `render.yaml` change.
- **Revert:** revert the merge commit on main and push.
- **CI time:** the GitHub suite step was 30–46 minutes against a 90-minute job limit, and this branch adds about 1,600
  lines of tests.

## 7. Questions for the reviewer

1. Does anything in section 3 change grain-size behaviour in a way the byte-identical dumps would not show?
2. Does CLAUDE.md rule 2's version 2 wording (section 4) claim anything the code does not do?
3. Are the conclusions in section 1 stated no more strongly than the numbers allow? In particular:
   - the held-out comparison (1.1);
   - the post hoc strain-rate analysis (1.4);
   - the reference table's status as one tool among others.
4. **The pairing failures (1.6):** a material written as its symbol in one reading and its name in the other defeats
   all three pairing steps. The fix is a Stage B question, since version 2 is frozen. Is there a pairing rule you would
   expect to fail similarly?
5. Is any register entry's wording out of step with what its named setting and tests show?

## 8. The version 2 documents

| Document | What it is |
|---|---|
| `v2_reader_plan.md` | The plan, approved with five changes |
| `v2_profile_decisions.md`, `v2_plan_draft.md`, `v2_1_plan_draft.md` | The profile's decisions; plans v2 and v2.1 as drafted before their locks |
| `v2_code_rules_for_review.md`, `v2_claude_md_drafts.md`, `v2_marsh_check.md` | Code rules, the CLAUDE.md drafts, the Marsh reference-table check |
| `v2_round1_report.md`, `v2_round1_followup.md`, `v2_round2_report.md` | Development rounds on the 14 development and diagnosed papers |
| `v2_freeze_report.md` | The freeze and its fingerprint |
| `v2_heldout_report.md` | The held-out read, the three groups, the test on all 30 papers |
| `v2_strain_rate_classes.md` | The strain-rate analysis (new, after the results) |

## Appendix A. `hypocurate/profiles/__init__.py` against main

```diff
diff --git a/hypocurate/profiles/__init__.py b/hypocurate/profiles/__init__.py
index 6856d16..32bc233 100644
--- a/hypocurate/profiles/__init__.py
+++ b/hypocurate/profiles/__init__.py
@@ -30,6 +30,15 @@ from typing import Any, Mapping
 
 HERE = Path(__file__).resolve().parent
 FORMAT_VERSION = 1
+# Format 2 (reader version 2; owner, 2026-11-28): format 1 plus the version 2 settings checked by `_check_v2`.
+FORMAT_VERSIONS = (1, 2)
+V2_KEYS = ("labels", "plausible_ranges", "unit_reread_groups", "conflict_preferences", "duplicates",
+           "trace_cross_check", "reference_table", "label_inheritance")
+CONFLICT_KINDS = ("spall_strength_two_methods", "per_shot_vs_series", "two_places", "stated_vs_derived",
+                  "trace_vision_vs_pixel", "same_kind_same_place")
+# Profile v2.1 (owner, 2026-11-28, decisions 3 and 6 after round 1): a series value stated for the narrower group
+# wins; a value labelled "not strictly the field" is used only when the field has no other allowed candidate.
+CONFLICT_KINDS_OPTIONAL = ("narrower_series", "not_strictly_last")
 
 # The coded menus. A profile may use only these names.
 UNITS = MappingProxyType({  # unit: what it measures (conversions live with the code that converts)
@@ -89,7 +98,7 @@ def _need(cond: bool, message: str) -> None:
 
 def check(p: Mapping) -> None:
     """Every rule of the format. Raises ProfileError with the first broken rule."""
-    _need(p.get("format") == FORMAT_VERSION, f"format must be {FORMAT_VERSION}")
+    _need(p.get("format") in FORMAT_VERSIONS, f"format must be one of {FORMAT_VERSIONS}")
     _need(isinstance(p.get("profile"), str) and NAME.match(p["profile"]), "profile: a lower-case name")
     _need(isinstance(p.get("version"), int) and p["version"] >= 1, "version: a positive integer")
     fields = p.get("fields")
@@ -183,6 +192,55 @@ def check(p: Mapping) -> None:
 
     d = p.get("display", {})
     _need(all(isinstance(d.get(k), str) and d[k] for k in ("property", "model_words")), "display: property, model_words")
+    if p["format"] == 2:
+        _check_v2(p, by_name)
+
+
+def _check_v2(p: Mapping, by_name: Mapping) -> None:
+    """Format 2's settings (reader version 2; owner, 2026-11-28)."""
+    missing = [k for k in V2_KEYS if k not in p]
+    _need(not missing, f"format 2: missing {missing}")
+    labels = p["labels"]
+    _need(isinstance(labels, list) and labels and all(isinstance(x, str) and x.strip() for x in labels)
+          and len(set(labels)) == len(labels), "labels: a list of distinct names")
+    for must in ("derived", "possible duplicate", "outside plausible range", "alternate"):
+        _need(must in labels, f"labels: {must!r} is required")
+    ranges = p["plausible_ranges"]
+    _need(isinstance(ranges, dict) and ranges, "plausible_ranges: {field: [low, high]}")
+    for f, r in ranges.items():
+        _need(f in by_name and by_name[f]["kind"] == "number", f"plausible_ranges: {f!r} is not a number field")
+        _need(isinstance(r, list) and len(r) == 2 and all(isinstance(x, (int, float)) for x in r) and 0 < r[0] < r[1],
+              f"plausible_ranges.{f}: [low, high] with 0 < low < high")
+    groups = p["unit_reread_groups"]
+    _need(isinstance(groups, list) and all(isinstance(g, list) and len(g) >= 2 and all(isinstance(u, str) for u in g)
+                                           for g in groups), "unit_reread_groups: lists of two or more units")
+    flat = [u for g in groups for u in g]
+    _need(len(flat) == len(set(flat)), "unit_reread_groups: a unit in one group only")
+    prefs = p["conflict_preferences"]
+    kinds = [x.get("kind") for x in prefs] if isinstance(prefs, list) else []
+    _need(isinstance(prefs, list) and sorted(k for k in kinds if k not in CONFLICT_KINDS_OPTIONAL)
+          == sorted(CONFLICT_KINDS) and all(kinds.count(k) <= 1 for k in CONFLICT_KINDS_OPTIONAL),
+          f"conflict_preferences: exactly one entry for each of {CONFLICT_KINDS}, and at most one of each of "
+          f"{CONFLICT_KINDS_OPTIONAL}")
+    _need(all(isinstance(x.get("prefer"), str) for x in prefs), "conflict_preferences: each names what it prefers")
+    dup = p["duplicates"]
+    _need(set(dup) == {"tolerance"} and isinstance(dup["tolerance"], float) and 0 < dup["tolerance"] < 1,
+          "duplicates: {tolerance: a fraction}")
+    tc = p["trace_cross_check"]
+    _need(set(tc) == {"share_of_axis"} and isinstance(tc["share_of_axis"], float) and 0 < tc["share_of_axis"] < 1,
+          "trace_cross_check: {share_of_axis: a fraction}")
+    _need(isinstance(p["reference_table"], str) and (HERE / p["reference_table"]).is_file(),
+          "reference_table: a file beside the profile")
+    _need(isinstance(p["label_inheritance"], str) and p["label_inheritance"].strip(), "label_inheritance: a statement")
+    rr = p.get("record_rules", {})     # optional; profile v2.1 (owner, 2026-11-28)
+    _need(isinstance(rr, dict) and set(rr) <= {"assumed_room_temperature"}, "record_rules: only assumed_room_temperature")
+    if "assumed_room_temperature" in rr:
+        a = rr["assumed_room_temperature"]
+        _need(set(a) == {"value", "unit", "band", "label", "statement"} and a["unit"] == "K"
+              and isinstance(a["value"], (int, float)) and isinstance(a["band"], list) and len(a["band"]) == 2
+              and a["band"][0] <= a["value"] <= a["band"][1] and a["label"] in p["labels"],
+              "record_rules.assumed_room_temperature: value, unit K, band [low, high] holding it, a profile label, "
+              "statement")
 
 
 def load(name: str) -> Mapping:
```

## Appendix B. CLAUDE.md rule 2 against main

```diff
diff --git a/CLAUDE.md b/CLAUDE.md
index 9e0825f..80efe39 100644
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -35,8 +35,8 @@ The full specification is `docs/PRD_sprint1.md`. Read the relevant section befor
    - Critic: classifies flags from sources and metadata; is told the kind of flag, not the numbers; never sees outcomes.
    - Analyst: explains results that code has already computed.
    - Commentator: outside the decision path; a different model; optional. Its numbers are checked against the run record; label: "numbers checked against the run record".
-   - Reader (final phase, Stage A, offline; `hypocurate/reader/`; owner, 2026-11-27): extraction from one paper only. Receives the paper and the profile's field definitions and reading instructions; never the claim, its direction, the plan or other papers' values. Reports every candidate value with its source tag (stated, calculated, figure or figure by eye) and its location. A quote is required for every stated value and for every formula input; a figure value carries its figure identifier and the measurement record instead of a quote. No say over inclusion or over which candidate is used: code applies the profile's source priority.
-   - Figure Reader (final phase, Stage A, offline): sees one figure crop that trusted code cut from the paper, with its caption. Reads what code is bad at: axis labels, tick values, exponents and multipliers, the legend, which curves exist and a starting point on each. Code's measurement of the pixels is the primary method; when the Figure Reader inspects an overlay of it, its verdict can only veto that reading. It may also give its own reading of a value in two labelled roles: as a cross-check (a large disagreement with code's measurement flags the value) and as a fallback (when measurement fails or the overlay is vetoed, its reading is kept under the separate tag "figure, by eye", ranked below measured figure values and reported separately in scoring). A reading by eye is never merged with measured values.
+   - Reader (final phase, Stage A, offline; `hypocurate/reader/`; owner, 2026-11-27): extraction from one paper only. Receives the paper and the profile's field definitions and reading instructions; never the claim, its direction, the plan or other papers' values. Reports every candidate value with its source tag (stated, calculated, figure or figure by eye) and its location. A quote is required for every stated value and for every formula input; a figure value carries its figure identifier and the measurement record instead of a quote. No say over inclusion or over which candidate is used: code applies the profile's source priority. **Version 2** (`hypocurate/reader/v2/`; owner, 2026-11-28): label, don't discard. A stated value whose quote code cannot confirm in the paper's text is kept with the label "unverified"; a value whose unit code cannot confirm is kept with the label "unit unverified"; a value the paper states once for a series or condition is carried to every shot in it, with the label "series value", unless the paper excludes that shot. Nothing the paper does not print is copied from another shot. A label never decides a value: code still applies the profile's source priority, and the locked plan decides whether each label's values enter a set (each label has a sensitivity set that drops it). The reader is still never told the claim, its direction, the plan or other papers' values, and has no say over inclusion or over which candidate is used.
+   - Figure Reader (final phase, Stage A, offline): sees one figure crop that trusted code cut from the paper, with its caption. Reads what code is bad at: axis labels, tick values, exponents and multipliers, the legend, which curves exist and a starting point on each. Code's measurement of the pixels is the primary method; when the Figure Reader inspects an overlay of it, its verdict can only veto that reading. It may also give its own reading of a value in two labelled roles: as a cross-check (a large disagreement with code's measurement flags the value) and as a fallback (when measurement fails or the overlay is vetoed, its reading is kept under the separate tag "figure, by eye", ranked below measured figure values and reported separately in scoring). A reading by eye is never merged with measured values. **Version 2** (owner, 2026-11-28): for velocity traces the Figure Reader's reading is primary and code's pixel measurement is the cross-check. When the two disagree by more than the profile's threshold, the primary value is kept with the label "cross-check disagrees" and both readings are recorded; they are never merged or averaged. A figure that code cannot calibrate is read by the Figure Reader alone, with the label "by eye". For data plots code's measurement stays primary, as in Stage A. A spall strength or a strain rate derived from a figure reading (a pullback or an unloading slope) by a named formula, with inputs the paper prints or the cited reference table gives, enters the record with the label "derived" and its formula and inputs; code does the arithmetic. A figure point completes an existing record, with the label "from figure", only when the printed quantities it matches (shot label, impact velocity, thickness, temperature) identify exactly one record; a point that matches several records or none becomes a new record with the label "possible duplicate".
 3. **Two checkpoints (PRD 5.6).** *Rules lock* before curation: the model, scope, exclusion rules and data-sufficiency option are fixed. *Dataset freeze* before analysis: the record set is fixed and fingerprinted. Nothing changes after its checkpoint, by agent or by person. Later removals are sensitivity analyses only and never change the verdict.
 4. **Stored is not analysed (PRD 5.3).** Every record found is kept. Eligibility for the test is a separate decision by code under the locked rules. Conflicting records are preserved, not automatically pooled.
 5. **Two validity checks that can never be waived (PRD 5.7).** (1) Can a coefficient be fitted? (2) Is inference valid (at least 1 residual degree of freedom and at least 2 independent groups)? If 1 passes and 2 fails: report the coefficient only, with no uncertainty, no p-value and no verdict.
```
