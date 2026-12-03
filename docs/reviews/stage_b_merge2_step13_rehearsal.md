# Stage B merge 2, step 13: the rehearsal record (stop 7)

Written for: the owner at stop 7, and the second model reviewing step 13.
Date: 2026-12-02. Merge 2 at a0344b4 (simulated main merge 061b9ce, tree equal). Nothing touched the live site or the
live database. Raw record: `~/hc-work/stage-b/step13/record.jsonl` (93 checks, with every failed attempt kept: 4 failed, each explained below),
saved pages under `step13/pages/`.

## 1. In short

- **Passed:** every effect you listed:
  - the upgrade from the live schema to 0012 on a database built like the live one, with both examples loaded;
  - the examples unchanged after it;
  - a re-read and an upload end to end, with the upload's delete;
  - each of the four caps reached and shown;
  - a stop;
  - signed-out pages unchanged except merge 2's intended wording;
  - the rollback of merge 2 on top of merge 1.
- **Spending:** $1.83 in the rehearsal (line 10 $0.50, line 11 $1.33), within 1.5 times each estimate. The tally
  stands at **$15.34 of the $23 hard stop**.
- **One finding changed the plan:** the rollback as written leaked merge 2's data into merge 1's pages. You chose to
  patch the rollback; the patch, its test and two needed test fixes are in the review
  (`docs/reviews/stage_b_merge2_rollback_review.md`). The patched rollback passed every check. **The second model
  approved the patch at round 2 on `d7988c1` (2026-12-03), for the rehearsed scope**: the two examples and the
  rehearsed rollback paths.
- **Still to do before the merge:**
  - (done) the rollback patch committed as `d66bdf2` on `rollback-m2-sim` after its whole suite passed
    (3,437 passed, 0 failed, 53:16); its image checked equal to the commit;
  - (done) the second model's round 1 (ten items) answered in `d7988c1` (3,439 passed, 0 failed, 57:04); approved at
    round 2 (section 8);
  - correct the plan's rollback paragraph;
  - your decision on merge 2's `status` and `check-files` listing uploads (section 7).

## 2. The images (your question 2)

| Image | Digest | Origin | Content against its commit |
|---|---|---|---|
| live, main-2ada0e7 | sha256:8cccefdc… | **equals the packet** | equal, 290 files |
| merge 1's rollback, db673e7 | sha256:e0226b77… | **equals the packet** | equal, 245 files |
| merge 2, a0344b4 | sha256:ed9d8889… | built today | equal, 307 files |
| merge 2's plain rollback, 3cfd4c2 | sha256:1329867f… | live image + 2 files (your option A) | equal, 291 files |
| merge 2's patched rollback, d66bdf2 | sha256:d40a63d0… | live image + 7 files | equal, 291 files |

**Why the rebuilt digests did not match.** Before the Codespace restart I rebuilt the live and rollback images from
their commits. Their digests came out different (`70eab3e5…`, `2821af1b…`) although their files were equal. A
rebuild writes new file timestamps in the pip layer and a new creation time, so a digest can never be reproduced by
rebuilding. The restart then wiped those rebuilds and brought back the originals, whose digests equal the packet's.
So the rehearsal ran on the exact live and rollback images the packet records.

**What that proves, and what it does not.**
- **It proves** that merge 2's upgrade, and both rollbacks, behave as tested on the very images now live and kept
  for rollback.
- **The content check** compares the git blob hash of every file under `hypocurate/`, `data/` and
  `requirements.lock` in each image with its commit. It proves the code and data match. It does not cover the
  installed packages beyond the lock file they came from.
- **The overlay rollback images** are the live image plus files. They prove the rollback's code on the live image's
  exact packages. They do not prove that a fresh build of the rollback commit installs the same packages: a fresh
  build would be from the same lock file, which this does not test.

## 3. The safeguards on local state (your rule after the restart)

- Before every stage:
  - each image's digest was checked against its recorded value;
  - the scratch database's every table was hashed against what the previous stage left.
- Every check passed; each is in the record.
- There was no further restart after the one reported.
- Disk was checked before the one build (3.3 GB free) and the build cache pruned after it.
- No build ran while a suite ran.

## 4. The stages

| Stage | Database | Result |
|---|---|---|
| Baseline | `hc_m2_live`, built like live: the dev backup at 0010, live's pre-deploy to 0011, run 16 made with merge 1's code, both examples loaded with merge 1's loader | pass. 110 signed-out and 22 signed-in pages saved, all 60 tables hashed. One first attempt failed on my driver (a project's root address answers 303), fixed. |
| Upgrade | the same | pass. Merge 2's pre-deploy: 0011 to 0012. No existing row changed. 5 new tables, empty. |
| Examples after the upgrade | the same | pass. Both re-runs match exactly: grain size 419.7 ± 62.3 on 77 records, all 12 analyses; spall −0.037 ± 0.122 on 178 records. `check-files`: every stored CSV equal. |
| Signed-out pages | the same | 104 of 110 byte-equal to merge 1's once whitespace is set aside. The other 6 differ by merge 2's intended wording: Home's upload card; Help's 3 new entries; the register (294 to 304 entries); the Papers note on both examples. |
| Line 10, re-read of Paper 8 | the same | pass. **$0.50** (estimate $0.70). 3 min 10 s, no request failed. "63 of 74 agree" with the stored reading. The caps card dropped to 2 of 3. |
| Line 11, upload of Paper 28, then delete | the same | pass. **$1.33** (estimate $1.50). 6 min 46 s. Its screens open; the CSV has 14 rows for 14 records; signed out it is hidden. The delete removed the PDF, paper, reading and records, and kept the stub, the job, its 83 events, its 31 calls and the spending. My driver's own query failed once after the paid reading; it was resumed with no second reading. |
| Stop | the same | pass. A queued re-read stopped by its button: no request sent, the screen says "stopped". |
| Caps | `hc_m2_caps`, a copy | pass, all four. **Per-paper at $1.00:** the reading stopped at its first request, $0 spent, its reason on the Reading screen. **Per-visit, total, monthly:** the card says why, every button is off, and a request sent anyway is refused with nothing queued. My driver failed four times on its own bugs; each was fixed and resumed without repeating the token-count request. The monthly cap's $50 test call was added to this copy only, with triggers off for that one statement. |
| Rollback, plain (3cfd4c2) | `hc_m2_rb`, a copy | **FAILED**: section 5. |
| Rollback, patched | `hc_m2_rb`, a fresh copy | pass, 17 of 17: section 6. |

## 5. The finding

The plan said merge 1's screens read only imported readings and example projects. They do not. After the plain
rollback, merge 1 showed:
- **signed out:** the line 10 re-read as part of the spall example ("31 papers", Paper 8 twice, 438 records instead
  of 435);
- **signed in:** the deleted upload as a project, whose Records page failed with a server error.

A re-run after a rollback would also have tested the re-read's records. The live site is not affected today: it holds
no re-read or upload.

## 6. The patched rollback

Your requirements and where each is shown:
- **every merge 1 query listed with whether merge 2's data reaches it:** review paste, section 3;
- **the new test and its mutation checks:** sections 4 and 4b;
- **the rehearsal before and after:** section 7.

In short:
- **Signed out:** every one of the 110 pages is byte for byte merge 1's on the same data without merge 2's rows.
- **Signed in:** every page is the same apart from the month's spending line, which still counts the readings'
  calls. It reads $1.84: the two readings' $1.83, plus $0.0098 recorded by run 16's two calls to the stub provider
  (the baseline's stub run; no model was called). No page errors.
- **An upload, kept or deleted:** not listed; every address answers 404 signed in and 303 signed out.
- **Rows:** reading every page changed no row, and merge 2's rows are where they were.
- **Re-runs:** both examples, with the re-reads in the database, match their stored results exactly.

**What a signed-in visitor sees after the rollback for an upload that existed (your question):** nothing. It is not
listed, and each of its addresses answers "no project". Its rows stay in the database unchanged.

## 7. For your decision, and what remains

1. **Merge 2's `examples status` and `examples check-files`** list uploads too. `check-files` would show each upload
   as having no stored CSV and as not equal; `status` would show an upload with 0 readings. Neither is a page, and live
   has no uploads at deploy. **Recommendation:** limit both to examples in merge 2, with a test.
2. **The delete confirmation** says "its 7 records" (the records shown). The upload stored 14: the 7 others are
   possible duplicates, hidden on Records and listed in the CSV. All 14 were deleted. **Recommendation:** "its 14
   records (7 shown, 7 possible duplicates)".
3. **To finish step 13:**
   - (done) the rollback branch's whole suite: 3,437 passed; committed `d66bdf2`; image content equal;
   - correct the plan's rollback paragraph, with the review paste, in step 14's packet.

## 8. The second model's review of the rollback patch (owner, 2026-12-03)

- **Round 1** (on `d66bdf2`): question 3, whether the rehearsal proves the effect, was answered yes. Questions 1 and 2
  were answered no, on evidence and test strength, with ten items. The audit was not shown as a search, and it grouped
  statements. Nothing stopped a bundle from naming an upload's slug. Some signed-in assertions could pass on an error
  page. The command-line tools filtered by version rather than by slug.
- **The answer** (`d7988c1` on `rollback-m2-sim`): every statement on the six tables, from a parse of 2ada0e7. Of the
  18 application reads, 13 were changed and five were retained. Also:
  - the command-line tools hide a slug whole, as the website does;
  - the loader refuses a bundle whose slug holds a project of another kind;
  - the stronger test lines;
  - 5 more mutation checks, each caught.

  Whole suite: 3,439 passed.
- **Round 2: approved** ("I approve the rollback patch for the rehearsed scope"). Nine of the ten items were resolved,
  with no further defect found. Item 1 needed three wording edits in the review and the packet, with no code change.
- **Scope of the approval:** the two examples and the rehearsed rollback paths (a re-read, a stopped re-read, a kept
  and a deleted upload, on a database at 0012). The rehearsal itself ran on the image of `d66bdf2`. Round 2's changes
  (the command-line tools and the loader's refusal) are covered by the whole suite, not by an image. The rollback is
  made again on the real main after the merge, with every proof repeated, before it is called ready (packet, owner's
  step L10).
- **Applied to merge 2 as well** (owner, 2026-12-03): the loader's refusal (item 3), and `status` and `check-files`
  hiding a slug whole (item 8).
