# Stage B merge 2, step 2: the site's reading runner and the replay report (stop 2)

Version 2026-11-30 v1. Branch `stage-b-merge2`. For the owner, at stop 2 of the merge 2 plan
(`docs/sprint2/stage_b_merge2_plan.md`). No model was called and nothing was spent.

## 1. What step 2 built

- **`hypocurate/reading/runner.py`:** one paper read by reader version 2, in five stages. It calls the frozen functions
  in the order of the outside runner that produced the stored readings
  (`~/hc-work/spall/scripts/v2_round.py`, SHA-256 `1ba6260c…`):
  1. the first text reading;
  2. the second text reading, and the two combined;
  3. Stage A's formula pass;
  4. the figures;
  5. assembly.

  Each stage's output is written and read back, as the outside runner does between its parts, so the frozen functions
  receive exactly what they received there.
- **`hypocurate/reading/freeze.py`:** the site's copy of the version 2 pin (`d0bbac37…`).
  - **Why a copy:** the deployed image holds no `tests/`, where the pin lives today.
  - **What it checks:** a reading is refused before any request unless the fingerprint computed from the deployed
    files equals the pin.
- **No reader file changed.** The version 2 fingerprint is still `d0bbac37…`. A test checks this, and another checks
  that the site's pin equals the freeze test's.

## 2. The replay proof

**How it was run:**
- **The script:** `~/hc-work/stage-b/m2_replay/replay_proof.py`, outside the repository, because it runs the outside
  runner, which is not in the repository.
- **The stand-in for the model:** one deterministic stand-in, used by both runners, that records every request.
  - **The text readings:** it replays Stage A's saved answers, built as the outside runner's own rehearsal mode builds
    them.
  - **The formula pass:** it adds nothing.
  - **Every Figure Reader request:** it gets the same fixed empty answer.
- **The inputs:** both runners got the same saved figure locations and saved trace readings, which is what the stored
  rounds used.
- **What was compared, per paper:**
  - a hash of everything each request sent, in order;
  - every file each runner saved: both text readings, the combined reading, the formula pass, the figure readings,
    and the final records. The outside runner's development or held-out label is set aside; it is not part of a
    reading.

**The result:** equal for all 14 development and diagnosed papers (the only papers the outside runner may read
outside its held-out mode). That is 127 requests, the same in the same order, and every saved file equal.

| Paper | Requests (outside / site) | Same in order | Files |
|---|---|---|---|
| 3 | 8 / 8 | yes | all equal |
| 7 | 6 / 6 | yes | all equal |
| 10 | 20 / 20 | yes | all equal |
| 11 | 6 / 6 | yes | all equal |
| 12 | 11 / 11 | yes | all equal |
| 13 | 7 / 7 | yes | all equal |
| 15 | 11 / 11 | yes | all equal |
| 16 | 6 / 6 | yes | all equal |
| 17 | 8 / 8 | yes | all equal |
| 18 | 3 / 3 | yes | all equal |
| 22 | 10 / 10 | yes | all equal |
| 25 | 10 / 10 | yes | all equal |
| 27 | 8 / 8 | yes | all equal |
| 28 | 8 / 8 | yes | all equal |

**A first run differed, and why.** My first run of the proof left the outside runner on its default profile,
`spall_strength_v2`. The stored rounds and the held-out read set it to `spall_strength_v2_1`, which the site uses.
The only difference was the profile's fingerprint inside each text reading. With the same profile on both sides,
every file is equal. The record is in `~/hc-work/stage-b/m2_replay/replay_run1.log` (the first run),
`replay_run3.log` (the 14 papers) and `replay_report_14.json`.

**What the proof does not show:**
- **The stand-in's answers are not the model's.** The proof shows that the two runners do the same thing with the
  same answers. It does not show that a real reading reproduces the stored values; the model's answers vary from one
  reading to the next. The re-read's comparison (step 5) and the paid rehearsal (step 9) show that.
- **The Figure Reader's answers were empty,** so every data plot took the frozen code's failure path, the same on
  both sides. Readings of real figure answers are not compared here; step 9's paid reads exercise them.
- **The fresh path is not compared:** locating figures, and reading every trace again. The outside runner never did
  either, because it reused saved results, so there is nothing to compare against. The site calls Stage A's frozen
  locator exactly as Stage A's own figure pass called it (`reader/figure_pass.py`), and version 2's figure pass with
  no saved traces. Both paths are frozen code; step 9 reads them for real.

## 3. Two differences from the outside runner, neither of which changes a record

1. **Order across papers.**
   - **The outside runner:** it reads every paper's text, then every paper's formulas, then every paper's figures.
   - **The site:** one paper goes through all five stages.

   Within a paper the requests are the same and in the same order (table above).
2. **No usable text reading.**
   - **The outside runner:** when neither text reading of a paper is usable, it still read the paper's figures, then
     discarded them at assembly.
   - **The site:** the reading ends after stage 2, with no records, and sends no figure request. This saves money and
     changes nothing a visitor could see. A test covers it.

**One more thing the site does differently: the figures one at a time.**
- **What changes:** the site calls version 2's figure pass with one figure at a time, so the Reading screen can show
  "figure k of m".
- **Why it changes nothing:** the replay compares this against the outside runner's single call for all of a paper's
  figures, and the requests and saved files are equal.

## 4. Tests added (all passing; mutation checks)

In `tests/test_reading_runner.py`, 9 tests:
- the site's pin equals the freeze test's;
- the deployed files give it;
- a changed reading-instructions file is refused before any request;
- the five stages run in the frozen order, and the figures one at a time with an event each;
- saved locations are used without locating;
- every event carries counts, stage numbers and figure names only;
- a paper with no usable text reading ends after stage 2 with no figure request;
- a refusal from the client stops the reading after the finished stages' files are written.

**The helper Python is replaced in these tests.** It renders pages and extracts page text (pymupdf), and it is not in
the test image until step 8. So these tests fix the page text and the figure locations. Everything else runs as on
the site, including the frozen text reading of a real PDF (Paper 3) and the assembly. Step 8 adds the end-to-end test
inside the image.

**Mutation checks, each caught:**
- a wrong pin (3 tests fail);
- all figures in one call (1 fails);
- no early end without a usable text reading (2 fail).

**Register:** new entry `site_reading_runner`.

**The helper Python in the Codespace:** it was gone (the files under `/tmp` are wiped on a restart). It was recreated
with only the three packages the frozen code uses there, at the versions in `requirements-parse.lock`, checked by
hash: pymupdf 2.0, Pillow 12.3.0, numpy 2.5.4.

## 5. The question at stop 2: the Figure Reader's input

**What CLAUDE.md rule 2 says:** the Figure Reader "sees one figure crop that trusted code cut from the paper, with its
caption".

**What frozen version 2 sends:**
- **Reading a figure's axes** (tick values) **and inspecting a trace overlay:** the crop and the request's own
  instructions only.
- **Identifying a plot's markers, describing a trace's curves, and every reading by eye:** the crop, the request's
  instructions, and the first 500 characters of the paper's first page (`plots.paper_head`). The code's own comment
  gives the reason: "so that a series credited to the paper's own authors is not taken for other work".
- **The caption:** never sent. The functions accept one, but version 2's figure pass passes none
  (`reader/v2/figure_pass.py`, `reader/figures/traces.py`).
- **The locator:** sees whole pages at 100 dpi, so it sees the captions printed on them.

I first wrote that only a reading by eye gets the first-page text. A check of the code before sending this report
showed the two measurement requests above get it too; this section is corrected.

**What it means for merge 2:** under decision B the reader runs as frozen, so the `figure_reader` access role (step 7)
is written for what the frozen code sends.

**The question:** which wording should rule 2 have?
- **Option a, keep it as frozen and reword rule 2 to match** (my recommendation):
  > The Figure Reader sees one figure crop that trusted code cut from the paper. When it identifies a plot's markers,
  > describes a trace's curves or reads a figure by eye, it also sees the first 500 characters of the paper's first
  > page (its title and authors), so that a series credited to the paper's own authors is not taken for other work.
  > The locator sees whole pages. It is never told the claim, its direction, the plan or other papers' values.
- **Option b, leave rule 2 as it is, and record the difference as a Stage B list item for a reader version 3** (with
  item 29). The access role and its tests still describe what the frozen code sends.

**Why a:** it makes the rule say what the code does, and no reader change is needed. The first 500 characters of page
1 are the title, the authors and usually the start of the abstract. An abstract can state the paper's own finding;
it never states this project's claim, its direction or the plan, which is what rule 2 keeps from the reader. The
planted-value tests of step 7 check that none of those reaches any request.

## 6. The owner's answer (2026-12-01)

Option a: rule 2 is reworded to say what the frozen code sends, as proposed in section 5. The CLAUDE.md edit goes in
this merge's packet for the owner's approval.
