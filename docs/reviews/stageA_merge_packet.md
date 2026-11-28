# Review packet: merging Stage A (the offline reader) to main

Branch `stage-a-reader`, from main `552bdb6`. Prepared 2026-11-27 for the owner's review and then a second-model
review (ChatGPT). The review is advice; the tests decide. Aggregate numbers only; no per-record values of the
human-curated table and none of the 30 papers are in the repository or its history.

## 0. What this packet covers

Stage A built a self-contained paper reader (a paper and a property profile in, labelled records out) and evaluated it
offline on 30 spall papers, 22 of them test papers. With all its tools, the reader's records gave 62 eligible records
from 7 papers, below the locked plan's minimum of 10 papers. **No reader, figure or offline module runs on the live
site.** The merge changes the live app only in the places listed in sections 1-4. One of them is live code shared with
Stage A: `hypocurate/pipeline/profile.py` loads the grain-size profile (`hypocurate/profiles/`, `profiles.load`) when a
run's pipeline imports it (not at web or worker start-up). Everything in section 5 is offline code that no live path loads: importing the web app
(`hypocurate.web.main`), the worker, the command line (`hypocurate.cli`, `hypocurate.cli_runs`) and every module of
`hypocurate.pipeline` loads none of `hypocurate.reader`, `hypocurate.offline` or the new scorer, reference-table and
split modules; only `hypocurate.profiles` (checked at `b48a67f`). That shows what is imported, not every dynamic call, so
it is reported as unreachable rather than proven.

| Touches the live app | Where | Approval | Section |
|---|---|---|---|
| A1: statistics and eligibility take the property profile (a safeguard) | `hypocurate/pipeline/{statistics,eligibility,profile,analysis}.py`, `hypocurate/profiles/` | owner, 2026-11-27, on condition of the byte-identical run-11 rerun (passed) | 1 |
| The register: 30 new entries (29 for Stage A settings and decisions, plus `diagnosed_test_papers`); "stage-a" and "stage-b" accepted as step names | `hypocurate/assumptions.json`, `hypocurate/assumptions.py` | owner, 2026-11-27 | 2 |
| CLAUDE.md rules 2, 6, 12 and 14 and the threat model, amended | `CLAUDE.md` | owner, 2026-11-27 | 3 |
| The public-copy scan and its push (C2) | `scripts/publish/` | owner, 2026-11-27 | 4 |
| The Anthropic SDK, development extra only | `pyproject.toml`, `requirements-dev.lock` (the runtime lock is unchanged) | owner, 2026-11-27 | 4 |

**Not changed:** the access layer, the agent path and its spending code, migrations (still 0001-0010), the Docker
files, `render.yaml` and `.github/workflows/` (CLAUDE.md items 9 and 10 do not apply to this merge).

## 1. A1, the safeguard change (statistics and eligibility take the profile)

Described and approved in `docs/reviews/stageA_a1_safeguard_description.md`. Grain size became profile 1; the spall
profile is profile 2 (CLAUDE.md rule 6). **Proof that grain size is unchanged** (all from that document):
- the plan fingerprints are unchanged and pinned (`tests/test_a1_profiles.py`: reference plan `830b5343…`, default plan
  `c7390f24…`), and every `pipeline/profile.py` constant keeps its value and type;
- **a run-11-shaped rerun is byte-identical** with the code before A1 (3498ee0) and with A1 (0883608): two 9,348,877-
  byte dumps of the run, plan, tags, snapshot, sources, records, analyses, calibration, flags, stage results, model
  calls and summary, SHA-256 `bb229152…` both; its pooled result is run 11's (k = 419.73…, ± 62.31, p = 9.74e-7);
- the six reference-run dumps of step 10a are byte-identical;
- four mutation checks, each caught.

**After 0883608 the live path changed once:** the duplicate-tolerance fix of section 1a (`pipeline/profile.py`, `profiles/__init__.py`, the grain-size profile). The proofs were re-run on that head and pass (section 1a), so they cover the merge head. The deferred parts (the stored grain-size names; the access layer's vocabularies) are Stage B items 12 and
13. Appendix A has the diffs.

**What a rerun would not show (ChatGPT's review, question 1):**
- **Changed error messages:** four `StatisticsError` messages now say "predictor" where they said "grain size", and one
  new message ("no positive outcome for its transformation") can be raised only for a log-transformed outcome, which no
  grain-size plan has. Nothing in the pipeline catches these by their text.
- **Callers of the old names:** a search of `hypocurate/`, `scripts/` and `tests/` finds no use of
  `Observation(grain_size=…)`, `.grain_size` on an observation, or `MODEL_MIN_GRAIN_SIZES` outside the A1 tests and a
  comment.
- **Plans stored before A1:** analysis now reads the predictor from the locked plan's `variables.predictor.field`. Plans
  have carried that field since step 6 (`pipeline/plan.py` on main). In the development database 12 of 12 stored plans
  have it. **Live database:** 8 of 8 stored plans have it (counted by the owner in a read-only session, 2026-11-28).

## 1a. Fix from the owner's packet review: the duplicate tolerance's own key (2026-11-27)

`DUPLICATE_TOLERANCE` (register `values_disagree_tolerance`: the 2% within which two records' values are the same) was
read from the grain-size profile's `scoring.tolerance_relative`, the scorer's tolerance. **It now has its own key,
`duplicates.tolerance` (0.02, unchanged)**, in `hypocurate/profiles/grain_size_strengthening.json`; the profile format
checks the key when a profile has it (`profiles.check`); the spall profile has none and is byte-identical (its
fingerprint `1dd3cdb5…`, recorded in the locked plan, is unchanged). The register entry names the new key as a second
setting, pinned by value.

- **Tests:** `tests/test_a1_profiles.py::test_the_duplicate_tolerance_has_its_own_key_not_the_scorer_s` (the module
  re-imported with the scorer's tolerance changed to 0.07 keeps 0.02; a mutation that reads the scorer's key again is
  caught) and `test_a_malformed_duplicates_section_is_refused`.
- **The A1 proofs, re-run on the fixed head** (`144b966`) against the code before A1 (`3498ee0`), every model call to the
  local stub, fresh test databases and two throwaway copies of the development database (dropped afterwards):
  1. the A1, statistics, reference-number, plan, register, profile and scoring tests: 253 passed;
  2. the plan fingerprints pinned by `tests/test_a1_profiles.py` (reference plan `830b5343…`, default plan `c7390f24…`):
     unchanged;
  3. **the run-11-shaped rerun: byte-identical**, 9,348,877 bytes, SHA-256 `bb229152…` on both sides, as in A1's proof;
  4. A1's four mutation checks, each caught again (outcome transformed twice: 2 failing tests; `descriptive_fit`
     returning a p-value: 1; a grain-size value changed in the profile: 17; analysis reading the predictor from a
     constant: 1);
  5. **the six step-10a reference-run dumps: byte-identical** (fixed plan, Planner FCC, Planner BCC, partly sufficient
     and its narrower question, the reference runs). The dumps and their SHA-256 list are kept in
     `~/hc-work/a1-run11/proof_duplicate_key/`.
- The three freezes and the locked spall plan's tests pass unchanged.

## 2. The register

- **30 new entries:** 29 for every Stage A setting and decision, approved by the owner (2026-11-27; entry 22 reworded on
  approval so that the cross-check flag withholds the value, as entry 29 states), and `diagnosed_test_papers` (the owner's decision to open six test papers for diagnosis; not
  applied in code, step "stage-b"). Each applied entry names its setting,
  pinned by value where it has one, and its regression tests (`tests/test_assumptions.py`). Drafts and the approval:
  `docs/reviews/stageA_register_drafts.md`.
- **Step names:** `assumptions.step_ok` also accepts "stage-a" and "stage-b" (owner's permission, 2026-11-27); the
  build and pilot steps read as before. The rule's message (`STEP_RULE`) now names the two stages after the old text,
  which is kept as its start, so the existing test that matches the old text still passes unchanged (new test
  `test_the_final_phase_stages_are_accepted_as_steps`).
- **Live effect:** the /assumptions page (generated from the file) lists 250 entries instead of 220 (the 30 new entries).
- A mutation (the material-narrowing setting switched off) is caught by the register test.

## 3. CLAUDE.md

Rules 2 (the Reader and the Figure Reader), 6 (one model form set per property by its profile; two approved profiles),
12 (the Stage A ledger and its $150 budget) and 14 (two fixed tools) and the threat model, as drafted in
`docs/reviews/stageA_claude_md_drafts.md` and approved with the owner's edits.

## 4. The public copy (C2) and dependencies

- `scripts/publish/scan.py` takes an outside forbidden list (`~/hc-work/spall/private/forbidden.txt`), reports hits by
  number only, refuses an unknown document, and leaves a push guard tied to the scanned commit; `public_copy.sh --push`
  uses the owner's own GitHub sign-in (rehearsed locally; the real push is the owner's). `tests/test_publish_scan.py`
  and the private-material guard `tests/test_no_private_material.py`.
- `anthropic` is in the development extra only; the runtime dependency lock (`requirements.lock`) is unchanged. The
  runtime image's code does change: it now holds `hypocurate/profiles/` (six files), which the live grain-size path
  loads.
- **The deployment check (owner's approval, 2026-11-27):** the default image built locally exactly as CI and Render
  build it (`docker build --file ./Dockerfile --tag hypocurate:default .` at `b48a67f`; image
  `sha256:a8dc51d00df8…`). Inside it, with no network: `import hypocurate.pipeline.profile` succeeds and reads
  `DUPLICATE_TOLERANCE` = 0.02; both profiles load (grain size `61b9a747…`, spall strength `1dd3cdb5…`, the
  fingerprint the locked plan records); `hypocurate/profiles/` holds all six files; the image holds no `tests/` or
  `docs/`. The build cache and the image were removed afterwards. CI's own smoke and health steps would not have shown a
  missing profile: the web app and the worker do not import the profile loader at start-up.

## 5. Offline, inert on the live site: the reader and its results

`hypocurate/reader/` (reader, ledger, checks, formulas, the tool loop, the figure tool and figure pass, the freeze),
`hypocurate/offline/` (the spall plan and the offline evidence run), `hypocurate/scoring/{profile_score,reference_table,
split}.py`, `hypocurate/profiles/spall_strength.*`. The results, each in its own review document:

| Step | What | Document |
|---|---|---|
| A2, A5 | The spall profile; the spall plan, locked before any extraction (`94b4ecc6…`) | `stageA_spall_plan_v1.md` |
| A6 | Text-only reader: PDF given directly; frozen (`e4ad1252…`) then the 22 test papers read once: test core P/R 0.88/0.53 | `stageA_a6_two_papers.md`, `stageA_text_only_freeze.md`, `stageA_text_only_baseline.md` |
| A7 | The test four ways: reader insufficient (6 papers); human records sufficient, not supported (k = 0.059 ± 0.072, p = 0.21); C3 reproduced (194.73 ± 44.99) | `stageA_a7_test_three_ways.md` |
| A8 | Formula tool (configuration B), frozen (`889de34b…`): 185 of 188 calculated test values right | `stageA_a8_formula_tool.md` |
| — | Reading-to-reading variation (development papers) | `stageA_reading_variation.md` |
| A9 | Figure tool, frozen (`1f2b3b87…`), the test papers' figure pass once; the diagnosis of three failures, separate | `stageA_a9_figure_tool_freeze.md`, `stageA_a9_figure_pass_results.md`, `stageA_a9_diagnosis.md` |
| A10 | One reader with tools: built as additive passes on one reading (owner's design; no separate demonstrator) | `stageA_a8_formula_tool.md`, this packet |
| A11 | What each tool adds. On the 22 test papers, rounded core precision / recall: 0.88 / 0.53 (A), 0.88 / 0.54 (B), 0.86 / 0.55 (C): recall rose at each step and precision fell at the figure step; the figures alone establish neither a reliable overall improvement nor its size on new papers. The test is still insufficient with all three (62 records, 7 papers). The measured-against-by-eye comparison is a separate version 2 run (Appendix B) | `stageA_a11_what_each_tool_adds.md` |
| — | Gap analysis (development papers, diagnosis only): where the human table's missing strain rates and spall strengths come from | `stageA_gap_analysis.md` |

**Spending:** Stage A's own ledger, $67.85 of the $150 budget, hash-chained and verified. The site's `model_call` and
its caps are untouched. One overrun is reported: the test figure pass cost $11.17 against $8-10 approved. Stage B
item 15 adds a hard stop per run; the version 2 run had one ($15) and cost $14.04.

**Rules kept, as a reported protocol:** each configuration was developed and tuned on the development papers only and
frozen (fingerprinted, pinned in a test) before its own test pass; each test paper was read once per configuration;
failures were recorded, not fixed and re-read; fixes found afterwards are Stage B version 2 (items 14-16), never mixed
with the Stage A numbers. The ledger's timestamps confirm the order: each freeze precedes its first test-paper request
(Appendix C).

**What the fingerprints cannot show (stated plainly):** a fingerprint shows that nothing changed after the freeze, not
what informed the choices before it. The A6 and A7 results on all 30 papers, including the test papers' finding that
strain rates were missing from the text, were known before A8 and A9 were designed. Their tuning used the development
papers only, but their priorities were set knowing that test result. The A, B and C comparisons are made on the same
22 test papers. This is a reported development-only tuning protocol, not an independent hold-out for each
configuration.

## 6. Tests and the suite

- **Added:** tests for the reader core and ledger, the profiles and A1, the plan and offline run, the scorer and split,
  the formulas and tool loop, the figure tool (pixels, plots, traces, figure pass), the freezes (three pinned
  fingerprints), the register, the scan and the private-material guard. No test was weakened, skipped or removed. The
  test diff against main removes three lines, each replaced in place: an observation's `grain_size` attribute read as
  `predictor` (`tests/test_influential_paper.py`), the constant `MODEL_MIN_GRAIN_SIZES` renamed
  `MIN_DISTINCT_PREDICTOR_VALUES` (same value, 2), and the transformation assertion widened to the three of the
  amended rule 6 (`tests/test_statistics.py::test_the_model_is_the_one_supported_model`; approved with A1).
- **The whole suite** on head `144b966` (the duplicate-tolerance fix; the packet edits after it are documentation
  only), in the Codespace's environment: **2873 passed, 0 failed, 0 skipped, in 48:02** (2026-11-27). The earlier run
  on `6fa6c25` (before the fix) gave 2871 passed in 47:19; the two added tests are the fix's.
- **GitHub:** the job limit is 60 minutes; the last main run (10b) took 38 minutes. The suite here has grown by about
  280 tests since; the GitHub time is reported after the push.

## 7. Deploy and revert

A merge to main deploys to Render after the checks pass. Expected live change: the /assumptions page's 30 new entries (29 Stage A entries and `diagnosed_test_papers`);
nothing else visible (A1 is byte-identical for grain size). Revert: revert the merge commit on main and push. No
schema migration or reversal is required; reverting the code does not undo ordinary writes (runs, plans, model calls)
made while the merged version was running.

## 8. Questions for the reviewer

1. Does anything in sections 1-4 change grain-size behaviour in a way the byte-identical rerun would not show?
2. Is any Stage A module reachable from a live route, worker job or command?
3. Is any claim in the A6-A11 documents stronger than its numbers (in particular A11 sections 2 and 6, and the plain-
   formula comparison in A11 section 5)?
4. Are the freezes sound: could any test-paper result have influenced a frozen component?

## Appendix B. A11 sections 2, 5 and 6 (aggregates only)

From `docs/reviews/stageA_a11_what_each_tool_adds.md` as committed; section 6's per-trace table is left out here (it lists errors per trace, no values; see A11).

### 2. Accuracy, A to B to C

| Papers | Configuration | Core P / R (2%) | All P / R (2%) | Correct / wrong / missing / extra (2%) | All P / R at 0.5% | All P / R at 5% |
|---|---|---|---|---|---|---|
| development | A | 0.96 / 0.74 | 0.79 / 0.48 | 1543 / 388 / 1258 / 32 | 0.78 / 0.48 | 0.80 / 0.49 |
| development | B | 0.96 / 0.76 | 0.81 / 0.56 | 1780 / 388 / 1021 / 32 | 0.80 / 0.55 | 0.82 / 0.56 |
| development | C | 0.95 / 0.77 | 0.81 / 0.56 | 1791 / 390 / 1008 / 36 | 0.80 / 0.56 | 0.82 / 0.57 |
| test | A | 0.88 / 0.53 | 0.78 / 0.38 | 3178 / 792 / 4388 / 101 | 0.78 / 0.38 | 0.79 / 0.38 |
| test | B | 0.88 / 0.54 | 0.79 / 0.40 | 3363 / 795 / 4200 / 101 | 0.79 / 0.40 | 0.79 / 0.40 |
| test | C | 0.86 / 0.55 | 0.78 / 0.40 | 3357 / 800 / 4201 / 133 | 0.78 / 0.40 | 0.79 / 0.40 |

- **B over A:** 237 calculated values on the development papers (0 wrong) and 185 on the test papers (3 wrong); recall
  of all fields rises by 8 points (development) and 2 points (test); core fields by 2 and 1 points. (A8.)
- **C over B:** the figure values themselves score 11 right, 2 wrong and 3 extra on the development papers, and 10 right,
  15 wrong and 3 extra on the test papers (the scorer's outcomes tagged figure or figure by eye). Core recall rises by 1
  point on both; core precision falls by 1 (development) and 2 (test) points.
- **A scoring effect, not a tool effect:** C also changes the outcomes of some stated values (test papers: 16 fewer
  correct, 10 fewer wrong, 26 more extra). The frozen scorer pairs reader records with human records partly by their
  values, so new figure values move some pairings. The figure-tagged outcomes above are the tool's own contribution.
- **By field (test papers, B to C, correct / wrong):** spall strength 145 / 0 to 152 / 1; strain rate 33 / 1 to
  33 / 10; pullback velocity 103 / 0 to 106 / 5. On the development papers: spall strength 74 / 0 to 78 / 0, strain
  rate 49 / 1 to 52 / 1, pullback velocity 44 / 0 to 48 / 2.

### 5. Values from figure inputs by a plain formula (kept apart; never in the test)

Owner, 2026-11-27 (freeze report, decision 3). Errors are (plain - human) / human; "records that gain the field" have no
used value of that field from text, formulas or figure values.

| Papers | Field | From | Values | Records | Records that gain the field | Compared with the human table | Relative error: median (median of absolute) | Within 2% | Within 5% | Within 20% |
|---|---|---|---|---|---|---|---|---|---|---|
| development | spall_strength | figure | 28 | 27 | 13 | 27 | +0.2% (2.0%) | 13 | 17 | 23 |
| development | spall_strength | figure_by_eye | 7 | 6 | 2 | 7 | -9.0% (9.0%) | 3 | 3 | 4 |
| development | strain_rate | figure | 28 | 27 | 7 | 22 | +2.5% (9.2%) | 4 | 10 | 17 |
| test | spall_strength | figure | 14 | 14 | 5 | 12 | -13.3% (21.3%) | 3 | 3 | 6 |
| test | spall_strength | figure_by_eye | 5 | 5 | 4 | 5 | -99.9% (99.9%) | 0 | 0 | 0 |
| test | strain_rate | figure | 14 | 14 | 12 | 4 | -57.7% (57.7%) | 0 | 0 | 1 |

- On the development papers the plain acoustic form agrees with the human table (median +0.2%), though it reads
  10-30% below several papers' own stated values; that suggests the human table computed those spall strengths the
  same plain way (UNVERIFIED).
- On the test papers the large errors come mostly from inputs, not figures: Papers 1 and 2 print their densities with
  the unit "kg/m3", which makes their plain spall strengths about 1,000 times too small (3 of the 5 values in the test by-eye row
  are Paper 2's, the other 2 Paper 6's; diagnosis section 3).
- If they were admitted, they would give a spall strength to up to 24 records that have none (15 development, 9 test,
  counting those from readings by eye) and a strain rate to up to 19 (7 development, 12 test). They are not admitted.

### 6. Measured against by eye, every trace with a stated pullback (version 2 run; separate)

The owner asked for both readings side by side. The frozen run saved only the reading it used, so the frozen code ran
once more on all 30 papers with only its output widened (both readings of every trace saved; no value or decision
changed; a hard stop at $15; it cost $14.04). These are **version 2 numbers**: the Figure Reader's answers vary
between runs, so a trace's readings here can differ from the frozen run's, and they are never mixed with the Stage A
test numbers. Errors are against the paper's stated pullback. "Frozen run used" is what the frozen run put in the
record for that trace; for a trace without a value the frozen run kept only per-figure counts, so the figure's count
of flagged-withheld traces is shown beside it. -100% = the measurement found no pullback (a trace with no recovery, or
a wrong track).


**Development papers** (41 traces with a stated pullback)

**Development papers** (41 traces with a stated pullback)
Median absolute error: measured 1.5% (35 traces), by eye 0.7% (35 traces). Both readings: 33 traces; the measured reading closer in 6. Flagged in version 2 with both readings: 3; the measured reading closer in 0, the by-eye reading closer in 3.
**Test papers** (11 traces with a stated pullback)
Median absolute error: measured 1.9% (11 traces), by eye 1.8% (11 traces). Both readings: 11 traces; the measured reading closer in 5. Flagged in version 2 with both readings: 1; the measured reading closer in 0, the by-eye reading closer in 1.

**What this shows.**
- **The reading by eye was closer than code's measurement more often than not:** on the development papers in 27 of the
  33 traces with both readings (ties counted as not closer for the measurement) (median absolute error 0.7% by eye against 1.5% measured); on the test papers in 6 of
  11 (1.8% against 1.9%). Code's measurement is more often exact where it follows the trace well, and fails badly (a
  wrong track, -60% to -100%) where it does not; the reading by eye rarely fails badly.
- **In the flagged cases the reading by eye was the closer one every time** (3 development, 1 test in this run; the
  measured values were wrong tracks, -94% to -100%). Withholding the flagged measured value was right in each. Two of
  the four were withheld as flagged (Paper 27 Fig. 11 FY16-49 and Paper 24 Fig. 4a "170"; the other two were also
  vetoed or showed no recovery): withholding the reading by eye as well lost a value that was within 5% of the stated
  one in both.
- **Caveat (UNVERIFIED):** I have not checked whether any of these figures print the pullback values themselves (in
  the plot or its caption), which would make a reading by eye easier than a measurement of pixels.
- **For Stage B (not a change to the frozen tool):** rule 2 ranks the reading by eye below measured values and makes
  the measurement primary. This table suggests the order may be the wrong way round for traces; any change is the
  owner's decision and would be a version 2.

## Appendix C. The dated sequence of locks, freezes and test passes (UTC, 2026-11-27)

From the commits (committer time) and the Stage A ledger (each request's reservation time). "Test paper" means one of
the 22; the four synthetic reference charts used to develop the figure tool are not papers.

| Time | Event | Evidence |
|---|---|---|
| 01:38:51 | The Planner drafts the spall plan from counts only (no paper read) | ledger, purpose `plan_draft` |
| 01:52:46 | **The spall plan locked** (v1, `94b4ecc6…`, pinned by a test) | commit `5dd2bc4` |
| 01:53:02 | First reading of any paper (Paper 22, a development paper) | ledger, purpose `read_paper` |
| 02:56:38 | **Text-only reader frozen** (`e4ad1252…`) | commit `10565a5` |
| 02:56:56 | First test-paper reading (Paper 1); all 22 read once by 03:11:25 | ledger |
| 03:15:29 | A6 test baseline committed (core P/R 0.88 / 0.53) | commit `3498ee0` |
| 03:30 | A7 written up (reader insufficient; human records not supported) | commit `77355a3` |
| 03:45-04:22 | A8 formula tool and tool loop developed on the development papers | commits `6c64b68` … `388da6f` |
| 04:28:13 | **Formula pass frozen** (`889de34b…`) | commit `a6d089f` |
| 04:28:29 | First test-paper formula-pass request (Paper 1); last at 04:30:59 | ledger, purpose `tool_turn` |
| 04:32:09 | A8 test result committed (185 of 188 calculated test values right) | commit `265dba0` |
| 04:36-04:37 | The figure tool's four synthetic reference charts read (not papers) | ledger, `chart_01`-`chart_04` |
| 04:38-13:44 | A9 figure tool developed on the development papers' figures only | commits `cca981c` … `ae9276b` |
| 13:45:20 | **Figure tool frozen** (`1f2b3b87…`) | commit `008802e` |
| 13:57:49 | First test-paper figure request (Paper 1) | ledger, purpose `figure_reader` |
| 14:51:00 | A9 test results committed | commit `6d95be6` |
| 15:31 | Diagnosis of three test-paper failures (no fix) | commit `813e3d3` |
| later | Version 2 output run (separate); six test papers opened for diagnosis (owner) | A11 section 6; gap analysis section 8 |

## Appendix A. The live-path diffs against main (at `144b966`)

### `hypocurate/pipeline/statistics.py`

```diff
diff --git a/hypocurate/pipeline/statistics.py b/hypocurate/pipeline/statistics.py
index 545047e..83ec4e2 100644
--- a/hypocurate/pipeline/statistics.py
+++ b/hypocurate/pipeline/statistics.py
@@ -12,7 +12,7 @@ distribution with G - 1 degrees of freedom, G the informative groups, at the pla
 "supported" exactly when p < alpha (register 'p_threshold_comparison').
 
 **Which records a fit uses** (owner, 2026-10-05, decision 7): only alloys with at least
-`MODEL_MIN_GRAIN_SIZES` distinct grain sizes among the analysis's own records, distinct after the
+`MIN_DISTINCT_PREDICTOR_VALUES` distinct predictor values (grain sizes) among the analysis's own records, distinct after the
 transformation by more than the numerical zero (review finding 3: 9.0 and 9.000000000000002 µm give
 the same d^-1/2). This is the model's own condition, applied to grain sizes only; the frozen set is
 not changed and the others are reported as "not used in this fit". **The minimums are counted on
@@ -69,17 +69,24 @@ from typing import Iterable, Mapping, Sequence
 import numpy as np
 from scipy import stats
 
-# The model's own alloy condition (CLAUDE.md rule 6; PRD 5.7 "which alloys can be used").
-MODEL_MIN_GRAIN_SIZES = 2
+# The model's own alloy condition (CLAUDE.md rule 6; PRD 5.7 "which alloys can be used"): at least two distinct
+# predictor values per alloy or material, for every profile (it was MODEL_MIN_GRAIN_SIZES before A1, 2026-11-27).
+MIN_DISTINCT_PREDICTOR_VALUES = 2
 # A quantity at most this fraction of its natural scale is numerically zero (register 'numerical_zero').
 RELATIVE_ZERO = 1e-10
 # Residuals at most this fraction of the largest outcome magnitude are rounding (register 'numerical_zero').
 ARITHMETIC_ZERO = 1e-12
 # Validity check 2: the effective number of papers at least this (owner, 2026-10-06; register 'effective_papers').
 MIN_EFFECTIVE_PAPERS = 2.0
-# The predictor's transformation, by the locked plan's code (register
-# 'grain_size_transformation_at_analysis').
-TRANSFORMATIONS = MappingProxyType({"inverse_square_root": lambda d: d ** -0.5})
+# The predictor's and the outcome's transformations, by name (register 'grain_size_transformation_at_analysis';
+# CLAUDE.md rule 6: the fixed list identity, log10, inverse square root; A1, 2026-11-27). The grain-size profile uses
+# inverse_square_root on the predictor and identity on the outcome; the spall profile log10 on both.
+TRANSFORMATIONS = MappingProxyType({"inverse_square_root": lambda d: d ** -0.5,
+                                    "log10": lambda v: math.log10(v),
+                                    "identity": lambda v: v})
+# Transformations that need a positive value.
+POSITIVE_ONLY = frozenset({"inverse_square_root", "log10"})
+DESCRIPTIVE_LABEL = "descriptive; not the plan's test"
 
 # Wording (CLAUDE.md rule 13: outcomes are stated "in the sources searched").
 VERDICT_WORDING = MappingProxyType({
@@ -149,7 +156,7 @@ class Observation:
     identity: str  # stable identity: the sort key, never a database id
     alloy: str
     group: str
-    grain_size: float  # µm
+    predictor: float  # in the profile's unit (grain size in µm; strain rate in s⁻¹)
     outcome: float
 
 
@@ -199,24 +206,30 @@ class Design:
         return None
 
 
-def design(observations: Iterable[Observation], transformation: str) -> Design:
-    """The fit's records: alloys with at least two distinct grain sizes among these records."""
+def design(observations: Iterable[Observation], transformation: str,
+           outcome_transformation: str = "identity") -> Design:
+    """The fit's records: alloys with at least two distinct predictor values among these records. The predictor
+    and the outcome are transformed by name (the outcome is untransformed unless the profile says otherwise)."""
     obs = sorted(observations, key=lambda o: o.identity)
     if len({o.identity for o in obs}) != len(obs):
         raise StatisticsError("two records share one stable identity")
     transform = TRANSFORMATIONS[transformation]
+    outcome_of = TRANSFORMATIONS[outcome_transformation]
+    positive_outcome = outcome_transformation in POSITIVE_ONLY
     values: dict[str, list] = {}
     for o in obs:
-        if not (math.isfinite(o.grain_size) and o.grain_size > 0 and math.isfinite(o.outcome)):
-            raise StatisticsError("a record in a frozen set has no finite positive grain size or finite outcome")
-        values.setdefault(o.alloy, []).append(transform(o.grain_size))
-    used_alloys = sorted(a for a, v in values.items() if has_contrast(v))  # MODEL_MIN_GRAIN_SIZES = 2
+        if not (math.isfinite(o.predictor) and o.predictor > 0 and math.isfinite(o.outcome)):
+            raise StatisticsError("a record in a frozen set has no finite positive predictor or finite outcome")
+        if positive_outcome and not o.outcome > 0:
+            raise StatisticsError("a record in a frozen set has no positive outcome for its transformation")
+        values.setdefault(o.alloy, []).append(transform(o.predictor))
+    used_alloys = sorted(a for a, v in values.items() if has_contrast(v))  # MIN_DISTINCT_PREDICTOR_VALUES = 2
     keep = set(used_alloys)
     used = [o for o in obs if o.alloy in keep]
     groups = sorted({o.group for o in used})
     alloy_index = {a: i for i, a in enumerate(used_alloys)}
     group_index = {g: i for i, g in enumerate(groups)}
-    x = np.array([transform(o.grain_size) for o in used], dtype=float)
+    x = np.array([transform(o.predictor) for o in used], dtype=float)
     alloy = np.array([alloy_index[o.alloy] for o in used], dtype=int)
     informative: set = set()
     effective, largest = 0.0, None
@@ -229,7 +242,7 @@ def design(observations: Iterable[Observation], transformation: str) -> Design:
         if total > 0:
             effective, largest = total ** 2 / float(info @ info), float(info.max()) / total
     return Design(
-        x=x, y=np.array([o.outcome for o in used], dtype=float), alloy=alloy,
+        x=x, y=np.array([outcome_of(o.outcome) for o in used], dtype=float), alloy=alloy,
         group=np.array([group_index[o.group] for o in used], dtype=int),
         n_alloys=len(used_alloys), n_groups=len(groups), n_records_in_set=len(obs),
         n_alloys_not_used=len(values) - len(used_alloys), n_groups_informative=len(informative),
@@ -256,7 +269,7 @@ def slope_information(items: Iterable[tuple], transformation: str) -> dict[str,
     values: dict[str, list] = {}
     for _, alloy, _, d in rows:
         if not (math.isfinite(d) and d > 0):
-            raise StatisticsError("a record has no finite positive grain size")
+            raise StatisticsError("a record has no finite positive predictor")
         values.setdefault(alloy, []).append(transform(d))
     used_alloys = sorted(a for a, v in values.items() if has_contrast(v))
     keep = set(used_alloys)
@@ -335,7 +348,7 @@ def fit(d: Design) -> Fit | None:
     yd = demeaned(d.y, d.alloy, d.n_alloys)
     sxx = float(xd @ xd)
     if not (math.isfinite(sxx) and sxx > 0):  # excluded by the alloy rule; never divide by it
-        raise StatisticsError("the transformed grain sizes have no variation within any alloy")
+        raise StatisticsError("the transformed predictor has no variation within any alloy")
     k = float(xd @ yd) / sxx
     if not math.isfinite(k):
         raise StatisticsError("the coefficient is not finite")
@@ -474,3 +487,21 @@ def analyses_of(plan: Mapping, sets: Mapping[str, Sequence[int]], sources: Mappi
     for key in plan["sensitivity_analyses"]:
         out.append((f"sensitivity:{key}", "sensitivity", key, None))
     return out
+
+
+def descriptive_fit(observations: Iterable[Observation], transformation: str,
+                    outcome_transformation: str = "identity") -> dict:
+    """The plan-free descriptive comparison (C3; the 'without the plan' runs; owner, 2026-11-27): the same model and
+    the same fit as the plan's test (`design`, `fit`, unchanged) on whatever records it is given, reported as the
+    coefficient, its cluster-robust standard error and the counts. Labelled `DESCRIPTIVE_LABEL`. It is not the plan's
+    test: no p-value, no minimums, no verdict and no evidence level are returned, and it never changes a verdict."""
+    d = design(observations, transformation, outcome_transformation)
+    f = fit(d)
+    return {"label": DESCRIPTIVE_LABEL,
+            "n_records_given": d.n_records_in_set, "n_records_used": d.n, "n_alloys_used": d.n_alloys,
+            "n_alloys_not_used": d.n_alloys_not_used, "n_groups": d.n_groups,
+            "n_groups_informative": d.n_groups_informative, "resid_df": d.resid_df,
+            "estimate": None if f is None else f.estimate,
+            "std_error": None if f is None else f.std_error,
+            "no_uncertainty_because": None if f is None else f.reason,
+            "transformations": {"predictor": transformation, "outcome": outcome_transformation}}
```

### `hypocurate/pipeline/eligibility.py`

```diff
diff --git a/hypocurate/pipeline/eligibility.py b/hypocurate/pipeline/eligibility.py
index bda86c2..ad3a599 100644
--- a/hypocurate/pipeline/eligibility.py
+++ b/hypocurate/pipeline/eligibility.py
@@ -72,8 +72,9 @@ INFLUENCE_RULE = "most_influential_paper"
 # a dataset or a batch, and its share is of within-alloy grain-size contrast, not necessarily the group
 # whose removal changes the slope most. The internal key and rule keep their names.
 INFLUENCE_DISPLAY_NAME = "without the group with the largest share of slope information"
-# Sprint 1 supports one model (CLAUDE.md rule 6): its outcome is yield strength. Plan validation
-# refuses any other (re-check finding 2b; register 'supported_outcomes').
+# The outcomes the web pipeline runs (CLAUDE.md rule 6): yield strength, the grain-size profile's. A fixed list, not
+# read from the profile: decision code reads its settings from the locked plan only, and this list guards plan
+# validation (re-check finding 2b; register 'supported_outcomes'). The spall profile runs offline in Stage A.
 SUPPORTED_OUTCOMES = ("yield_strength",)
 FLAG_STAGE_RULES = ("identity_unresolved", "conflict_unresolved", "duplicate_counted_once")
 
@@ -279,8 +280,8 @@ def _excluded(rec: Mapping, st: Settings) -> bool:
     for items in st.exclusions:
         e = dict(items)
         lo, hi = e.get("min", -math.inf), e.get("max", math.inf)
-        if e["rule"] == "grain_size_range":
-            g = rec["values"].get("grain_size")
+        if e["rule"] == "grain_size_range":  # the stored rule name; it bounds the plan's predictor
+            g = rec["values"].get(st.predictor)
             if g is not None and not lo <= g <= hi:
                 return True
         elif e["rule"] == "temperature_range":
```

### `hypocurate/pipeline/profile.py`

```diff
diff --git a/hypocurate/pipeline/profile.py b/hypocurate/pipeline/profile.py
index e07a7e5..c7c8bfc 100644
--- a/hypocurate/pipeline/profile.py
+++ b/hypocurate/pipeline/profile.py
@@ -16,39 +16,50 @@ from __future__ import annotations
 from types import MappingProxyType
 from typing import Mapping
 
+from hypocurate import profiles as _profiles
 from hypocurate.sources.normalize import SAME_ALLOY_DECIMALS
 
-PROFILE_NAME = "grain_size_strengthening"
-PROFILE_VERSION = 2  # 2: the calibration defaults (step 7)
+# Since A1 (owner, 2026-11-27) the property's settings are the grain-size profile's
+# (`hypocurate/profiles/grain_size_strengthening.json`), read here under the names the code and the register have
+# always used, with the same values. What the profile format does not hold (sources, survivor order, tags, the
+# sensitivity sets' names) stays below as this profile's app settings.
+GRAIN = _profiles.load("grain_size_strengthening")
+_T = GRAIN["test"]
+_RULES = {r["rule"]: r for r in GRAIN["eligibility"]}
+_UNIT = {f["name"]: f["unit"] for f in GRAIN["fields"]}
+
+PROFILE_NAME = GRAIN["profile"]
+PROFILE_VERSION = GRAIN["version"]  # 2: the calibration defaults (step 7)
 
 # --- Variables and the supported model (PRD 5.7) ---------------------------------------
-OUTCOME = ("yield_strength", "MPa")
-PREDICTOR = ("grain_size", "µm")
-TRANSFORMATION = "inverse_square_root"
-MODEL = "hall_petch_alloy_intercepts"
-ALPHA = 0.05  # one-sided test of k > 0 (register 'significance_threshold'; p < alpha)
+OUTCOME = (_T["outcome"]["field"], _UNIT[_T["outcome"]["field"]])
+PREDICTOR = (_T["predictor"]["field"], _UNIT[_T["predictor"]["field"]])
+TRANSFORMATION = _T["predictor"]["transformation"]
+MODEL = _T["model"]
+ALPHA = _T["alpha"]  # one-sided test of k > 0 (register 'significance_threshold'; p < alpha)
 FIELDS_TO_EXTRACT = ("composition", "grain_size", "yield_strength", "ultimate_tensile_strength", "test_type",
                      "test_temperature", "test_temperature_band", "phase_class", "microstructure")
 
 # --- Scope -------------------------------------------------------------------------------
 ALLOY_CLASSES = ("multi-principal-element (high-entropy) alloy",)
-PERMITTED_TEST_TYPES = ("tension",)  # register 'permitted_test_types' (owner, 2026-10-05)
+PERMITTED_TEST_TYPES = tuple(_RULES["allowed_values"]["values"])  # register 'permitted_test_types' (owner, 2026-10-05)
 TEMPERATURE_BANDS = ("room temperature",)
-ROOM_TEMPERATURE_C = (20.0, 25.0)  # register 'room_temperature_scope': reported 20 to 25 °C
+ROOM_TEMPERATURE_C = (_RULES["band"]["low"], _RULES["band"]["high"])  # register 'room_temperature_scope': 20 to 25 °C
 PHASE_CLASSES = ("FCC",)
 # Single phase (register 'fcc_microstructure_scope'): the microstructure is exactly the phase
 # class ("FCC"), not the phase column.
 SINGLE_PHASE = "required"
 
 # --- Exclusion rule from the menu (PRD 5.2) ----------------------------------------------
-GRAIN_SIZE_FLOOR_UM = 0.1  # register 'grain_size_floor': exclude below 0.1 µm
+GRAIN_SIZE_FLOOR_UM = _RULES["floor"]["minimum"]  # register 'grain_size_floor': exclude below 0.1 µm
 
 # --- Eligibility and duplicates (PRD 5.3) ------------------------------------------------
-MIN_GRAIN_SIZES_PER_ALLOY = 2  # register 'alloy_eligibility'
+MIN_GRAIN_SIZES_PER_ALLOY = _T["min_distinct_predictor_values"]  # register 'alloy_eligibility'
 SAME_ALLOY_DECIMALS_DEFAULT = SAME_ALLOY_DECIMALS  # register 'same_alloy_rule': 0.1 at.%
 # Register 'values_disagree_tolerance': |a - b| / min(|a|, |b|). A matching tolerance for
 # grain size, a duplicate-or-conflict threshold for yield strength.
-DUPLICATE_TOLERANCE = 0.02
+# Its own key in the profile (owner, 2026-11-27, merge packet review), not the scorer's tolerance.
+DUPLICATE_TOLERANCE = GRAIN["duplicates"]["tolerance"]
 # Register 'duplicate_survivor_rule', rule 2: the fixed source order.
 SURVIVOR_SOURCE_ORDER = ("mpea", "tamu_fcc", "controlled_duplicates")
 # Register 'assigned_value_statuses': the statuses whose values the default plan accepts.
@@ -66,22 +77,25 @@ PILOT_SOURCES = MappingProxyType({"extracted_pilot": "paper"})
 PILOT_REREPORT_SURVIVOR = "compilation"
 
 # --- Data sufficiency (PRD 5.8; register 'fixed_minimums', 'sufficiency_options') ---------
-SUFFICIENCY_OPTION = "fixed_minimum"
-FIXED_MINIMUMS = MappingProxyType({"min_records": 30, "min_alloys": 5, "min_groups": 10, "min_resid_df": 10})
+SUFFICIENCY_OPTION = _T["sufficiency"]["option"]
+_M = _T["sufficiency"]["minimums"]  # the profile format says materials; this app's plans say alloys
+FIXED_MINIMUMS = MappingProxyType({"min_records": _M["min_records"], "min_alloys": _M["min_materials"],
+                                   "min_groups": _M["min_groups"], "min_resid_df": _M["min_resid_df"]})
 
 # --- Calibration on generated data (PRD 5.10; owner, 2026-10-05; step 7) ----------------
 # Reported both ways, each method fixed at the rules lock (register 'calibration_both_ways'):
 # 'fixed' uses the scatter and per-paper shift below (PRD 5.10's illustrative values, register
 # 'calibration_simulation'); 'estimated' estimates them by code from the frozen residuals with
 # Henderson's method III (register 'calibration_noise_levels'). A flag, never a gate.
-CALIBRATION_METHODS = ("fixed", "estimated")
-CALIBRATION_SIMULATIONS = 2000  # per simulated world
-CALIBRATION_SCATTER_MPA = 60.0  # per record, fixed method
-CALIBRATION_SHIFT_MPA = 40.0  # per group (paper), fixed method
-CALIBRATION_ESTIMATION = "henderson_iii"
+_C = _T["calibration"]
+CALIBRATION_METHODS = tuple(_C["methods"])
+CALIBRATION_SIMULATIONS = _C["simulations"]  # per simulated world
+CALIBRATION_SCATTER_MPA = _C["scatter"]  # per record, fixed method
+CALIBRATION_SHIFT_MPA = _C["shift"]  # per group (paper), fixed method
+CALIBRATION_ESTIMATION = _C["estimation"]
 # The smallest effect that matters (register 'smallest_effect'): a query setting, in MPa·µm^0.5.
 # The effect world of the calibration and the estimated power use it.
-SMALLEST_EFFECT = 150.0
+SMALLEST_EFFECT = _C["smallest_effect"]
 
 # --- Sensitivity analyses (owner, 2026-10-05; register 'sensitivity_one_change') ---------
 # Each differs from the primary set in exactly one named respect; descriptive only, never
```

### `hypocurate/pipeline/analysis.py`

```diff
diff --git a/hypocurate/pipeline/analysis.py b/hypocurate/pipeline/analysis.py
index a3def2f..34cbbdb 100644
--- a/hypocurate/pipeline/analysis.py
+++ b/hypocurate/pipeline/analysis.py
@@ -60,14 +60,15 @@ def observations(records: list[Mapping], plan: Mapping, set_key: str) -> list[st
     without_group = sum(el.group(r, settings) is None for r in records)
     if without_group:
         raise RecordsWithoutGroup(without_group)
+    predictor = plan["variables"]["predictor"]["field"]  # the profile's predictor, as the locked plan names it
     out = []
     for r in records:
         group = el.group(r, settings)
         alloy = el.alloy(r, settings.decimals)
-        if alloy is None or r["grain_size"] is None or r["outcome"] is None:
-            raise st.StatisticsError("a record in a frozen set lacks its composition, grain size or outcome")
+        if alloy is None or r[predictor] is None or r["outcome"] is None:
+            raise st.StatisticsError("a record in a frozen set lacks its composition, predictor or outcome")
         out.append(st.Observation(record_identity(r["version_fingerprint"], r["origin"], r["item_index"]),
-                                  alloy, group, r["grain_size"], r["outcome"]))
+                                  alloy, group, r[predictor], r["outcome"]))
     return out
 
 
```

### `hypocurate/assumptions.py`

```diff
diff --git a/hypocurate/assumptions.py b/hypocurate/assumptions.py
index 1ca511c..4d57898 100644
--- a/hypocurate/assumptions.py
+++ b/hypocurate/assumptions.py
@@ -60,11 +60,14 @@ BUILD_STEPS = range(5, 13)  # PRD 15, steps still to come
 # Sprint 2's pilot (owner, 2026-10-22): its entries name the pilot as their step; BUILD_STEPS is unchanged, so no
 # Sprint 1 entry is read differently.
 PILOT_STEPS = ("pilot-2",)
-STEP_RULE = "a build step from 5 to 12, or the pilot step 'pilot-2'"
+# The final phase (owner, 2026-11-27): its two stages may be named as steps.
+STAGE_STEPS = ("stage-a", "stage-b")
+STEP_RULE = "a build step from 5 to 12, or the pilot step 'pilot-2', or a final-phase stage 'stage-a' or 'stage-b'"
 
 
 def step_ok(step: Any) -> bool:
-    return (isinstance(step, int) and not isinstance(step, bool) and step in BUILD_STEPS) or step in PILOT_STEPS
+    return ((isinstance(step, int) and not isinstance(step, bool) and step in BUILD_STEPS) or step in PILOT_STEPS
+            or step in STAGE_STEPS)
 
 FIELDS = {"key", "name", "state", "statement", "value", "category", "affects", "reason", "evidence",
           "decided", "expert_review", "sensitivity", "applied", "tests", "history", "notes"}
```
