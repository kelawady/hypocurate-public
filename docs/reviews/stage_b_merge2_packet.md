# Review packet: Stage B, merge 2 (live readings: the re-read and the light upload) to main

2026-12-03, for the owner and the second model. Branch `stage-b-merge2`: the pause switch `1a95d73`; the second
model's paste 2 and 3 items `72120d6`; `e8c3244`, which adds this packet with the second model's next corrections
(section 9, items 6 to 8); `0ea518e`, which changes only this packet (section 9, items 9 and 10); then the final commit, which changes only
this packet (the second model's approval and the final image). The branches are on the private repository as a backup; nothing is on main or the public copy.
Nothing in this draft has touched the live site or the live database.

Sources: the plan (`docs/sprint2/stage_b_merge2_plan.md`, v1.1, approved 2026-11-30), the per-step reviews
(`docs/reviews/stage_b_merge2_*.md`), the rollback patch review (`docs/reviews/stage_b_merge2_rollback_review.md`, approved at
round 2) and the commits from `2ada0e7` to the final commit. Where a source does not give a value, it is written
TO FILL.

## 0. What this packet covers

Merge 2 runs the paper reader on the live site, for signed-in visitors only:
- **The live reader:** reader version 2, exactly as frozen (fingerprint `d0bbac37…`), in five stages, in the order of
  the outside runner that produced the stored readings.
- **"Re-read a paper" on the spall example:** a signed-in visitor picks one of the 30 papers, watches the five stages
  on the Reading screen, and sees how many of the matched records' shared values agree within 2%, the values that
  differ side by side, and the records that could not be matched, listed by name. A re-read never changes the stored
  records or the result.
- **The light upload:** a signed-in visitor uploads one PDF (up to 50 MB, nothing to tick), watches it read, sees its
  labelled records read-only with their sources, and exports a CSV. It is kept until a signed-in visitor deletes it,
  with one confirmation; a stub is left in its place. **Before creating any database rows, the site requires a
  nonempty .pdf file within the size limit whose bytes start with %PDF-. An accepted file can still be unreadable**
  (the second model's review, paste 2): if it cannot be opened, or has no pages, its reading fails before any request
  is sent, with "The PDF could not be opened." or "The PDF has no pages." on the Reading screen. The second model's
  point on the acceptance claim led to finding the zero-page case: a valid PDF with no pages opened without error and
  went on to the provider's token count. It now fails before stage 1 (commit `72120d6`). The same check found that a
  PDF that could not be opened showed the server's file paths on the Reading screen (the helper's command, scrubbed of
  quotes but not of paths); it now shows "The PDF could not be opened." only.
- **Caps on live readings:** per paper, per visit and in total, as Render settings, recorded by the site when they
  change. The code's defaults are $3, 3 readings and $15; the owner's chosen launch values (2026-12-03) are **$5 per
  paper, 3 per visit, $30 in total** (L2), live once L4 has passed; the site's $50 a month now counts readings too.
- **A pause switch** (owner, 2026-12-03): `HYPOCURATE_READINGS_PAUSED=1` on the web service stops any reading from
  being queued; Stop still works. It is used by the owner's reading check and at launch (sections 6 and 7.3a).
- **Migration 0012** (plan, appendix A).
- **Stage B items 4 and 28** (the error reason on a failed provider call; Home's 503 on a database never migrated).

Signed-out visitors see the two examples as loaded. Re-reads, comparisons and uploads are seen by signed-in visitors
only (plan, stop 1). A paper read live is not used by any claim's test.

## 1. The results, stated plainly

- **The whole suite on `a0344b4`:** 3,663 passed, in 54:06 (step 12 review, section 7). **The whole suite on `72120d6`,
  the second model's paste 2 and 3 items:** 3,690 passed, 0 failed, in 54:08 (log
  `~/hc-work/stage-b/step14/suite_batch3.log`). **On `e8c3244`:** 3,690 passed, 0 failed, in 58:21. **The final
  commit,** which changes only this packet after the second model's review of `e8c3244`: its whole suite is given in
  its commit message and in the pull request's description, since it runs on the tree that holds this file.
- **The GitHub suite step on this branch:** 46:13 on `a0344b4` (four branch runs at once, 2026-12-03), 39:22 on
  `693d77f`; both passed. `3575986`, `10c6c79`, `1a95d73` and `72120d6` passed too.
- **The AdminShutdown tracebacks (Stage B item 27, deferred):** 12 in the log of `10c6c79`'s whole suite, as on
  `3575986`; none failed a test.
- **The merge approved by the second model** (2026-12-03): "The /projects must-fix is resolved. I approve Stage B
  merge 2." No further findings. Its stated basis: this packet as sent (its last state is commit `0ea518e`, which
  changes only this packet) and the reported results on the scratch database and the two images. It did not rerun
  the suite or the live Render procedure. Review rounds on this packet: the first three pastes, the answer paste,
  then `e8c3244`, the drain paste and the one-page paste; every must-fix was resolved (section 9, items 6 to 10).
- **Both safeguards approved by the second model at round 3:**
  - safeguard 1, the spending path, on commit `2deb9f1` (description v6; section 3.1);
  - safeguard 2, what the reader and the Figure Reader may see, on commit `3586f05` (description v4; section 3.2).
- **The replay proof (step 2):** on the 14 development and diagnosed papers, the site's runner and the outside runner
  sent the same 127 requests in the same order and saved the same files, on the same recorded answers. No model call.
  It does not show that a real reading reproduces the stored values (step 2 review, section 2).
- **The rehearsal (step 13, stop 7):** on a scratch database built like the live one, merge 2's upgrade, a paid
  re-read and a paid upload, each of the four caps reached, a stop, and the signed-out pages all passed. Signed out,
  104 of 110 pages are byte-equal to merge 1's (whitespace set aside); the other 6 differ by merge 2's intended
  wording (section 5.2).
- **One finding changed the plan: the rollback as written was wrong.** The plan said merge 1's screens read only
  imported readings and example projects. They do not. After the plain rollback, merge 1's code showed merge 2's
  re-read as part of the spall example (signed out: "31 papers", Paper 8 twice, 438 records instead of 435) and the
  deleted upload as a project (signed in, its Records page a server error). The owner chose to patch the rollback.
  The patched rollback passed every check, 17 of 17 (section 7.3). The second model approved the patch at round 2 on
  `d7988c1`, for the rehearsed scope. The plan's rollback paragraph (section 12) is
  corrected by this packet.
- **Spending in the testing budget:** the rehearsal spent $1.83 (line 10, the re-read of Paper 8: $0.50, estimate
  $0.70; line 11, the upload of Paper 28: $1.33, estimate $1.50). The tally stands at **$15.34 of the $23 hard stop**
  (`~/hc-work/stage-b/m2_budget.jsonl`). Lines 12 and 13 (the live re-read and upload) are the owner's, on the live
  caps.
- **In the step 9 measurements, on a copy of the site** (as the README states it): a reading cost $0.59 to $2.87 and
  took 4 to 17 minutes. The step 13 rehearsal's re-read cost $0.50 and took 3 min 10 s.
- **The image (step 8):** a practice reading of Paper 10 under 2 GB and 1 CPU took 20 s, peak 913 MiB. The 30 papers'
  text and 100-dpi page renders are identical to the proven helper's (257 files).
- **Two stop 7 proposals, taken by the owner (2026-12-03):** `examples status` and `check-files` list the examples
  only, and the delete confirmation counts every record it deletes, possible duplicates included (section 9).

## 2. What changes on the live site

- **Pages (signed in only):**
  - the spall example's **Papers** screen: a Re-read button per paper; the upload card "Add your own paper", with the
    uploads listed and the line "N stored PDFs total X" (the sum of the PDFs' sizes, not the database's disk); the
    caps card "Live readings" (section 3.1), with every reading queued or running across projects, and, while
    readings are paused, "Readings are paused by the site's owner" at its top and every Re-read and upload button
    off;
  - the **Reading** screen for a live reading: the five stages from the worker's events, figure by figure, the time
    since it started, "Spending on this paper" from its `model_call` rows, a "Stop this reading" button, and for a
    re-read the comparison with the stored reading;
  - a re-read's **Records**, and the figure crop in the Records side panel;
  - each upload as a project of its own, "Paper: <file name>", with four steps (Papers, Reading, Records, Export).
    Its Records carry a fixed line: "This reader does not check whether a strain rate is tensile, compressive or a
    model rate, and does not check that a figure point belongs to the right panel or inset." Its CSV is built from its
    reading when asked for;
  - `/projects` lists uploads under "Uploaded papers", deleted ones marked. Home lists the examples only.
- **Pages (open to all):**
  - Home gains one card below the two examples, "Read a paper of your own"; signed out it says "Sign in to upload a
    paper.";
  - Help gains three entries (Re-read, Your own paper, Caps on live readings), each with its information button on
    the Papers screen;
  - the register (/assumptions) grows from 294 to 304 entries (step 13 review, section 4);
  - the Papers note on both examples says what a re-read does.
  - The step pages take a new parameter, `job`, which is ignored without signing in (section 3.2).
- **Home and `/projects` on a database never migrated** (any missing relation met on that query path, PostgreSQL's
  code 42P01; the page does not say which relation or why) answer 503 "The database is not ready: it has not been brought
  up to this version of the site." instead of 500 (item 28). On Render the normal deploy runs the migration before
  serving the new release.
- **Migration 0012** runs at deploy (section 3.3).
- **The image** gains `anthropic`, pymupdf 2.0 and Pillow 12.3.0 in the runtime lock, and a link from the frozen helper
  path `/tmp/hc-parse/venv/bin/python` to the image's own Python (`Dockerfile`). No frozen file changes. The web service
  loads none of anthropic, pymupdf or fitz (`tests/test_web_isolation.py`). pymupdf's licence is AGPL; the public copy
  publishes the code, which I believe meets it (UNVERIFIED; not legal advice; plan section 6).
- **The worker** takes a second kind of work, a reading job, one item at a time with the runs: a query run started
  during a reading waits for it (Help says so). A reading runs in its own process, outside the file guard, and stops
  after 45 minutes. It is never resumed after a restart.
- **Render settings, not `render.yaml`:** the three caps (`HYPOCURATE_CAP_PER_PAPER_USD`, `HYPOCURATE_CAP_PER_VISIT`,
  `HYPOCURATE_CAP_TOTAL_USD`) and the worker's `ANTHROPIC_API_KEY` (section 6, L1 and L2).
- **README:** the live readings section, the caps in words, and the two "no live paper reading" lines corrected.
- **Unchanged:** `render.yaml`, the workflow (CI's smoke step still checks `/queries`), the analysis runs' spending code
  and caps ($2 a run, $50 a month), the Stage A ledger and its $150, the reader (decision B).
- **CLAUDE.md:** two amendments approved by the owner (rules 2 and 12; section 3.6). At `a0344b4` CLAUDE.md is not yet
  changed. Commit that applies them: `10c6c79`.

## 3. Safeguard changes

### 3.1 Safeguard 1: the spending path (stop 3)

`docs/reviews/stage_b_merge2_safeguard1_spending.md`, v6. Approved by the second model at round 3 on `2deb9f1`, with
two follow-ups folded in with no further round; v6 is the owner's cap-refusal wording only.
- **A change since the approval: the pause switch** (owner, 2026-12-03, approved by the owner; sent to the second
  model in the short paste after paste 1). When `HYPOCURATE_READINGS_PAUSED` is "1", `live.check_caps` refuses a new
  reading before any cap, with an audit row, and nothing is queued. It only adds a refusal at queueing. A request's
  reservation, its counting and the caps themselves are unchanged. It is a change to this safeguard's admission
  path, so it is reviewed as one. Register entry `readings_paused`; tests `tests/test_readings_paused.py` (17), each
  failing first, and 9 mutation checks, each caught.
- **Every request of a live reading is one `model_call` row**, written before it is sent, with the role `reader` or
  `figure_reader` and its reading job; finished exactly once.
- **Before each request,** in one transaction (the job's row lock, then the site's month lock, then the totals), code
  reserves the request's largest possible cost (the counted input plus a 1,000-token framing allowance, at the highest
  input rate it can be billed, plus the whole output limit). It refuses the request if it would pass the job's
  per-paper limit, the total for all live readings ever, or the site's $50 monthly cap. A refusal reserves and streams
  nothing; the authorized token-count request may already have reached the provider (the token count is not billed).
  It is written to `audit_log` and ends the reading "stopped" with the cap's name.
- **A request the provider refused before the stream opened** (only the SDK's own HTTP status error, 400 or above)
  counts at zero; any other failure counts at its reserved amount. Two refusals in a row end the reading "failed",
  with the reason.
- **Item 4:** a refused call's row keeps the HTTP status, the error type (at most 80 characters) and the provider's
  message (at most 200 characters, quoted text removed). An unquoted echo of request content could remain in it
  (owner, round 2).
- **The per-visit cap** is checked by the web service when a reading is queued; it is a courtesy limit tied to a
  sign-in. The total is the real bound.
- **The caps card** (step 11) only reads; enforcement is unchanged by it.
- **What the record shows, not a guarantee:** in the 2,407 requests of the Stage A ledger the provider never billed
  more input than it counted; the largest actual/reserved ratio was 0.9947.
- **Tests:** `tests/test_reading_spending.py`, 55 tests, with mutation checks in each round.

### 3.2 Safeguard 2: what the reader and the Figure Reader may see (stop 4)

`docs/reviews/stage_b_merge2_safeguard2_access.md`, v4. Approved by the second model at round 3 on `3586f05`.
- **Two roles,** `reader` and `figure_reader`, at a new stage `reading`, each reading exactly two fields: the job's
  paper (`reading_paper`) and the locked profile (`reading_profile`). No other role reads anything at `reading`, and
  neither role reads anything at another stage.
- **A binding** by the trusted dispatcher (`dispatch.bind_reading`) to one running reading job with no stop asked.
  Every request goes through its binding; one without it sends nothing and is logged.
- **Tests on the outbound requests of a real reading,** through the reading process (`child.do_job`): every field of
  every request equals what the frozen code builds, images byte for byte; no planted value reaches any request or
  token count; and a reading twice, with everything rule 2 keeps from the reader different (claim, direction, plan,
  stored values, requester), sends byte-identical requests.
- **Readings run outside the file guard** (owner, 2026-12-01): the frozen reader must read the PDF, write crops and
  start its helper Python. The reading process takes one job number only, and dies with the worker (tested, within
  two seconds). Analysis runs still start under the guard. The guard is a tripwire, not a sandbox (CLAUDE.md, threat
  model).
- **Merge 1's open pages:** the step pages' new `job` parameter is read only signed in; signed out, the page is the
  same whatever `job` holds (tested).
- **Tests:** `tests/test_reading_access.py`, 28 tests.

### 3.3 Migration 0012

`hypocurate/db/migrations/versions/0012_live_readings.py`, as in the plan's appendix A, with the four changes the
owner approved on 2026-11-30 (commit `fe013b0`).
- **New tables:** `reading_job` (updated as it moves, never deleted), `reading_event` (append-only), `uploaded_pdf`
  (at most 50 MB), `upload_removal`, `cap_value_seen`.
- **Changed:** `project` gains the kind `uploaded_paper`; `project_paper` a third source; `reading` the kinds
  `re_read` and `first_read`, each tied to its job; `model_call` gains `reading_job_id`, the two roles and
  `error_detail`. `hc_model_call_insert` is replaced; the downgrade restores 0010's text, and a test checks the copy.
- **The delete exception** (the one exception to append-only, plan section 5.3): rows of `project_paper`, `reading`,
  `reader_record`, `reader_value` and `uploaded_pdf` may be deleted only for an uploaded paper with a removal row,
  never while it is being read. Never an update, a truncate, an example's rows, the project row (the stub), the
  spending rows or the events.
- **The downgrade** refuses while anything 0012 added holds data.
- **Tests:** `tests/test_migrations_step0012.py` (89 at step 1), each refusal of the plan's appendix A.4.

### 3.4 The image's test rule (stop 5)

`tests/test_skeleton.py`: pymupdf alone of the parse packages may be in a project lock; Docling, torch and torchvision
stay refused. httpx2 may be in the runtime lock only as the anthropic SDK's dependency, and pyyaml also as pymupdf's,
never as ours (commit `c462f3f`).

### 3.5 Readings' cost

A live reading's cost is summed from its `model_call` rows each time it is shown and never stored a second time
(migration 0011's check refuses a cost on a live reading).

### 3.6 The amendments to CLAUDE.md (approved; applied in `10c6c79`)

- **Rule 2, the Figure Reader** (owner, 2026-12-01; safeguard 2 review, section 4): "with its caption" is replaced by
  > The Figure Reader sees one figure crop that trusted code cut from the paper. For the specified figure tasks
  > (identifying a plot's markers, describing a trace's curves, reading a figure by eye) it also receives up to 500
  > characters of whitespace-normalized text from the paper's first page. The locator receives whole pages. The
  > application does not add the project claim, its direction, the plan or values from stored readings of other papers.

  and one sentence is added to rule 2's first paragraph: "In Stage B a live reading's roles, the reader and the Figure
  Reader, are bound by the trusted dispatcher to one reading job (no run) and read only the job's paper and the locked
  profile; readings run in their own process, outside the file guard, which analysis runs keep."
- **Rule 12, live readings** (owner, 2026-11-30, reworded 2026-12-01 and 2026-12-02): the paragraph in the safeguard 1
  review, section 4, quoted there in full. One parenthesis differs, by the owner's choice of 2026-12-03, because the
  launch values are not the code's defaults. "(per paper, per visit, total; $3, 3, $15 to start)" became "(per paper,
  per visit, total; the code's defaults are $3, 3, $15, used only where a setting is missing; the live values are set
  in Render and shown on the caps card)".

## 4. Existing tests changed

Tests that exist on main (`2ada0e7`) and were changed by this merge. None was skipped or deleted, and no tolerance was
widened.

**The new head, 0012** (step 1, "as approved", commit `fe013b0`):
- `test_migrations.py`: 0012's triggers in the expected list (0011's update-or-delete trigger on the upload rows
  becomes an update trigger and a delete guard).
- `test_migrations_step0011.py`: the cost test now runs on a database at 0011, where it was written (0012's own test of
  the same rule is in `test_migrations_step0012.py`); the refused downgrade stays at the head, not at "0011".
- `test_example_bundle.py`, `test_example_load_safety.py`, `test_web_projects.py`: a test bundle records the database's
  head revision, not "0011"; one trigger name (`hc_reader_record_no_update`).
- `test_web_open_pages.py::make_kind`: also drops 0012's kind-dependent constraints on its own test database.

**The safeguards:**
- `test_access_layer.py::test_the_allow_list_matches_the_owners_table`: the two roles at `reading`, and no other role
  reads there (step 7; plan section 5.1).
- `test_web_open_pages.py`: `job` added to the open parameters and exercised, good and malformed (step 4; safeguard 2,
  point 6).
- `test_skeleton.py`: the lock rules of section 3.4, and two new tests (the helper's packages at the proven versions;
  the link in the image). The changed rules allow pymupdf, and httpx2 and pyyaml as dependencies, in the runtime lock:
  a loosening, approved at stop 5.
- `test_web_isolation.py`: the web service must also not load anthropic, pymupdf or fitz (narrower).

**The rest:**
- `test_project_papers.py`: the Papers screen's sentence "Re-reading a paper and adding papers come in a later
  version" is now "A re-read sends one paper through the agent again", with the Re-read button (step 4).
- `test_assumptions.py`: `upload_keeping_and_removal` taken off the partly-applied set (step 10; stricter).

**Merge 2's own tests, changed within the merge:** `test_reading_screens.py::test_a_finished_re_read_says_what_it_produced_and_shows_the_comparison`
checks the new comparison headline (step 10a; its other checks unchanged).

## 5. The image and the rehearsal

### 5.1 The image

- **Step 8** (stop 5): `sha256:79a851fa…4f1b`, 1.71 GB. A practice reading of Paper 10 under 2 GB and 1 CPU: 20 s,
  peak 913 MiB. The 30 papers' text and 100-dpi renders identical to the proven helper (257 files).
- **The rehearsal's image of `a0344b4`:** `sha256:ed9d8889…`; every file under `hypocurate/`, `data/` and
  `requirements.lock` equal to its commit by git blob hash (307 files).
- **The image of `10c6c79`** (built 2026-12-02, 10:30 PM PST, with free disk checked first: 4.5 GB; the build cache
  pruned after, back to 3.1 GB free): `hypocurate:m2-10c6c79`, `sha256:943b50a7582d…`, 1.71 GB.
  - **Content:** every file under `hypocurate/`, `data/` and `requirements.lock` equal to the commit by git blob hash
    (307 files).
  - **The image test rule's checks, as CI runs them:** user `app`; command `uvicorn hypocurate.web.main:app`;
    `scripts/check_runtime_image.py` on the exported `/app`: "runtime image OK"; no `.env` file.
  - **`/app` holds only** `data`, `hypocurate` and `requirements.lock` (103 MB).
  - **Not the final image.** After it, `1a95d73` (the pause switch) and `72120d6` (the second model's paste 2 and 3
    items) changed application code. It was not built overnight on 2026-12-03 because free disk was below the 3 GB
    floor. On the owner's decision (2026-12-03, 5:51 AM PST) this image, the rehearsal's image of `a0344b4` and the
    plain rollback's image of `3cfd4c2` were removed; their IDs above are kept in
    `~/hc-work/stage-b/step14/disk_cleanup_2026-12-03.log`.
- **The image of `72120d6`** (built 2026-12-03, 5:51 to 5:55 AM PST, from `git archive 72120d6`,
  so only the commit's files reached the build; free disk checked first: 5.9 GB; the build cache pruned after: 3.5 GB
  free): `hypocurate:m2-72120d6`, `sha256:f29c2817381b51cc2d93c22e9c1d496d9b35e3d01ebf315b5fa5c7713403a781`, 1.71 GB.
  - **Content:** every file under `hypocurate/`, `data/` and `requirements.lock` equal to the commit by git blob hash
    (307 files).
  - **The image test rule's checks, as CI runs them:** user `app`; command `uvicorn hypocurate.web.main:app`;
    `scripts/check_runtime_image.py` on the exported `/app`: "runtime image OK"; no `.env` file.
  - **`/app` holds only** `data`, `hypocurate` and `requirements.lock` (103 MB).
  - Render builds its own image from the merge commit; this one shows what that commit's code and data produce.
  - **After it, `e8c3244` changed two files the image holds:** the upload card's sentence
    (`hypocurate/web/templates/project_step.html`) and a docstring in `hypocurate/reading/caps.py`. So this image is
    not file for file the final commit's. It was removed on the owner's decision (2026-12-03, 8:23 AM PST); its
    digest stays recorded here and in `~/hc-work/stage-b/step14/disk_cleanup_2026-12-03.log`. It is the image the
    drain and route tests of section 7.3(a) ran in; the files those tests use did not change after it.
- **The final image, built from `0ea518e`** (built 2026-12-03, 9:10 to 9:13 AM PST, from `git archive 0ea518e`, so
  only the commit's files reached the build; free disk checked first: 3.9 GB; the build cache pruned after: 2.9 GB
  free): `hypocurate:m2-0ea518e`,
  `sha256:0f7f7a81cef068f065c5c1af7fd44ee0e9becaf6dc2e9abcad85dd82a91896d7`, 1.71 GB.
  - **Content:** every file under `hypocurate/`, `data/` and `requirements.lock` equal to `0ea518e` by git blob hash
    (307 files). Those files are the same in `e8c3244` and in the final commit, which changes only this packet.
  - **The image test rule's checks, as CI runs them:** user `app`; command `uvicorn hypocurate.web.main:app`;
    `scripts/check_runtime_image.py` on the exported `/app`: "runtime image OK"; no `.env` file.
  - **`/app` holds only** `data`, `hypocurate` and `requirements.lock` (103 MB).
- **What a digest cannot show:** a rebuild writes new timestamps, so a digest is never reproduced by rebuilding; the
  content check covers the code and data, not the installed packages beyond the lock file (step 13 review, section 2).

### 5.2 The rehearsal (step 13, stop 7)

`docs/reviews/stage_b_merge2_step13_rehearsal.md`. Merge 2 at `a0344b4`, on a simulated main merge `061b9ce` (tree
equal). Raw record `~/hc-work/stage-b/step13/record.jsonl`: 93 checks, with every failed attempt kept (4 failed, each
explained in the review). Before every stage each image's digest and every table's hash were checked against
what the previous stage left.

The live and merge 1 rollback images were the packet's own: `main-2ada0e7` `sha256:8cccefdc…` (290 files) and
`db673e7` `sha256:e0226b77…` (245 files).

| Stage | Result |
|---|---|
| Baseline, `hc_m2_live` built like live (dev backup at 0010, live's pre-deploy to 0011, run 16, both examples loaded with merge 1's loader) | pass; 110 signed-out and 22 signed-in pages saved, all 60 tables hashed |
| Upgrade 0011 to 0012 with merge 2's pre-deploy | pass; no existing row changed; 5 new tables, empty |
| Examples after the upgrade | pass; re-runs match exactly (grain size 419.7 ± 62.3 on 77 records, all 12 analyses; spall −0.037 ± 0.122 on 178 records); `check-files` every stored CSV equal |
| Signed-out pages | 104 of 110 byte-equal to merge 1's (whitespace set aside); 6 differ by the intended wording: Home's upload card, Help's 3 new entries, the register (294 to 304 entries), the Papers note on both examples |
| Line 10, re-read of Paper 8 | pass; $0.50, 3 min 10 s, no request failed; "63 of 74 agree"; the caps card dropped to 2 of 3 |
| Line 11, upload of Paper 28, then delete | pass; $1.33, 6 min 46 s; CSV 14 rows for 14 records; hidden signed out; the delete removed the PDF, paper, reading and records, and kept the stub, the job, 83 events, 31 calls and the spending |
| Stop | pass; a queued re-read stopped by its button, no request sent |
| Caps, on a copy `hc_m2_caps` | pass, all four; per paper at $1.00 stopped at the first request with $0 spent; per visit, total and month: the card says why, every button off, a request sent anyway refused with nothing queued |
| Rollback, plain (`3cfd4c2`) | **failed** (section 1) |
| Rollback, patched | pass, 17 of 17 (section 7.3). Signed in, the month's spending line read $1.84: the readings' $1.83, plus $0.0098 from run 16's two calls to the stub provider in the baseline |

The 2% comparison is the one corrected in step 10a: records are paired one to one by label, then by label with a
leading word and punctuation set aside; nothing else pairs. On Paper 13 that changed "0 of the 0 values" to "29 of the
29 stored records were matched … 375 of 471 agree within 2%".

**What a rehearsal does not show:** the live database's contents, Render's machine and time, and Render's build.
Those are checked on the day (section 6, L4 to L6).

## 6. Steps for the owner (deploy)

From the plan's section 10, rewritten after the second model's review of this packet (paste 1, 2026-12-03). Nothing
here is done by me on the live site. **The reading check** (section 7.3a) is always in this order: pause, and wait 10
minutes after its deploy is live; stop every reading listed; reload until "None", then twice more a minute apart; make
the change; run its checks; unpause. If something private may be showing, section 7.3, case (a), comes first.

**Before the merge:**
- **L1, the provider key on the worker: look only; change nothing.** In Render, open **hypocurate-worker**, then
  **Environment**. Check that a variable named `ANTHROPIC_API_KEY` is listed; do not reveal its value. Write down
  "present" or "missing". **Do not add, edit or save anything on this page now:** a missing key is added in L2's one
  save of the worker, right after its Runs check. Whether the key still works is found at L6. If the provider refuses
  a request before its answer starts, that request counts at zero; a failure later in a reading can follow requests
  that were paid for, and a request whose outcome is unknown counts at its reserved amount (safeguard 1).
- **L2, the caps and the pause, as variables set directly on each service** (owner, 2026-12-03; no environment group).
  One save per service, in this order (rewritten after the second model's review of the answer paste, 2026-12-03):
  1. **The web service:** in Render, open **hypocurate-web**, then **Environment**. Add these four variables:
     ```
     HYPOCURATE_CAP_PER_PAPER_USD=5
     HYPOCURATE_CAP_PER_VISIT=3
     HYPOCURATE_CAP_TOTAL_USD=30
     HYPOCURATE_READINGS_PAUSED=1
     ```
     Save. This restarts the web service only; analysis runs are done by the worker and carry on.
  2. **Immediately before the worker's save, check that no analysis run is active:** signed in, open Runs (`/runs`).
     No run's Status may say "queued", "waiting at the rules lock" or "running". If one does, wait until it has ended
     and check again. Saving the worker's settings restarts the worker, and a running analysis run would be stopped
     and taken up again.
  3. **The worker, in one save, straight after step 2:** open **hypocurate-worker**, then **Environment**. Add these
     three variables:
     ```
     HYPOCURATE_CAP_PER_PAPER_USD=5
     HYPOCURATE_CAP_PER_VISIT=3
     HYPOCURATE_CAP_TOTAL_USD=30
     ```
     and, **only if L1 found it missing,** `ANTHROPIC_API_KEY` with your own key. Then Save, once. If more than a few
     minutes have passed since step 2, check Runs again first. This is the only save of the worker's settings in L1
     and L2.
  - Each save restarts that service (L2 has exactly two saves: the web service's, then the worker's). Today's code
    (merge 1) does not read these variables, so their values have no
    effect until the merge. Live readings do not exist before it. After the deploy, `HYPOCURATE_READINGS_PAUSED=1`
    means nobody can queue a reading until L4 and L5 have passed.
  - The code's defaults ($3, 3, $15; not paused) are unchanged. They apply only where a variable is missing. Render's
    documentation says a Blueprint sync keeps variables set on a service in the dashboard (L4).
  - **Why $5 per paper:**
    - the highest amount reserved at any moment in the rehearsal was $3.01 (Paper 13);
    - a reservation can sit about $1.37 above what is spent;
    - only 8 of the 30 papers were measured.
- **The rollback commit is not ready yet.** It is simulated as `d7988c1` on the pre-merge branch (approved at round 2).
  It is called ready only at L10, after the merge.

**The merge:**
- **L3.** On the pull request, **every GitHub check must have passed on its final commit before you merge.** Then
  merge it with "Create a merge commit". After the merge:
  - both services' Events pages show a latest deploy that is live and names the merge commit;
  - `/health` shows schema `0012`, at head.

**After the deploy (readings paused):**
- **L4, the caps and the pause as the site recorded them.** Signed in, open the spall example's Papers screen. The
  caps card must say "Readings are paused by the site's owner" at its top, and show **$5.00** per paper, **3** per
  visit and **$30.00** in total. Its history ("The caps' history") has one line for each cap from the web service and
  one from the worker, each with those values and marked "set". The per-visit value equals its default (3), so for it
  the check is the "set" mark, not the number.
  **You stop before any reading if any value on either service is missing, differs from $5.00, 3 or $30.00, or is
  not marked "set", or if the card does not say paused.** Nothing has been spent.
  **What Render's documentation says about a Blueprint sync** (read 2026-12-03; the pages carry no date):
  - **Variables set on a service in the dashboard are kept:** "Render preserves existing environment variables,
    even if you omit them from the Blueprint file" (render.com/docs/blueprint-spec, "Setting environment
    variables").
  - **Removing a definition from the Blueprint deletes nothing,** except read replicas: "With one exception,
    removing a definition from a Blueprint file does not delete the corresponding resource"
    (render.com/docs/infrastructure-as-code, "Deleting resources").
  - **Not stated:** whether a sync keeps a dashboard-made environment group linked to a service. For that reason
    the caps are set as variables on each service, which the documentation does cover, and not in a group
    (owner, 2026-12-03).
- **L5, the frozen reader.** The Reading screen's footer shows "reader version 2, `d0bbac372ec5…`". If it differs, the
  worker refuses to read, and the reading shows that reason.
- **L5b, unpause.** On the web service's Environment page, set `HYPOCURATE_READINGS_PAUSED=0` (or remove it) and save.
  When the web service has restarted, the caps card no longer says paused, and the Re-read buttons are on.
- **L6, one live re-read (budget line 12). This is a paid check.** Re-read Paper 8 and watch the five stages. At the
  end, check the comparison, the cost from its model calls under the per-paper limit, and the total spent. Note the
  time (Render's own) and the job number in the Reading screen's address (`?job=N`). **If it fails, you stop: no L7
  and no retry until we have looked at its reason** (on the Reading screen).
- **L7, one live upload, and what a visitor who has not signed in sees (budget line 13).**
  1. Signed in, upload a **public** test PDF (one that may be seen by anyone). Watch it read; open its Records;
     export the CSV. Note its address: `/projects/upload-…`.
  2. **While it exists,** open a separate private browser window, not signed in, and open each address below.
     - The upload's Reading, Records and Export screens and its CSV: `/projects/upload-…/reading`,
       `/projects/upload-…/records`, `/projects/upload-…/export` and `/projects/upload-…/export/records.csv`.
       **Each must show the sign-in page** (the address sends you to `/login`). Nothing of the upload may appear.
     - The re-read's address with L6's job number: `/projects/spall-strength-30-papers/reading?job=N`. It must show
       the spall example's Reading screen **exactly as it is without `?job=N`**: the stored reading, with no mention
       of the re-read.
     - `/projects`: it must list only the two examples.
  3. Back in the signed-in window, delete the upload with its confirmation. Check that the stub remains ("… was
     deleted on …"), and that the spending still shows its calls.
- **L8, what is left.** Note the total left on the caps card after L6 and L7.
- **L10, the rollback made again on the real main, before it is called ready.** I do this locally after the merge.
  Nothing touches the live site or the live database. You accept it before it is called ready. It repeats the proofs
  of the simulated rollback (section 7.3), on the real main. **The reference is `d7988c1`**, the simulated rollback
  approved at round 2. `d66bdf2` remains only as the origin of the overlay image the rehearsal ran on.
  - **The commit:** on top of the post-merge main. It reverts merge 2's application changes and keeps 0012, its
    models and their tests, plus every change in `d7988c1` and its parent `d66bdf2`: the kind filters, the
    whole-slug rule for the command-line tools, the loader's refusal, the tests and the test changes.
  - **The tree check:** the files it changes from main, against `d7988c1`'s changes from `061b9ce`. Any difference
    is named and explained.
  - **The whole suite**, with its count and time.
  - **The image:** built from the commit, with the free disk checked first. Its digest is recorded, and its content
    is checked file by file against the commit.
  - **The loaded-database check:** on a fresh copy of the rehearsal database `hc_m2_rb`, which holds a re-read, a
    stopped re-read, a deleted upload and a stopped upload:
    - the pre-deploy recognises 0012 and changes nothing;
    - **signed out, every page byte for byte equal** to merge 1's own image on the same data with merge 2's rows taken
      out;
    - signed in, every page equal apart from the month's spending line, and no page errors;
    - each upload's every address answers 404 signed in and 303 signed out;
    - every table's hash is unchanged by reading the pages;
    - both examples' re-runs match their stored results, and `check-files` lists the examples only, each equal.
  - **Round 2's cases, on the rebuilt rollback:** the loader refuses a bundle naming an upload's slug and writes
    nothing; `examples status` and `check-files` hide a slug with a version of another kind, and list the examples.

  **Rehearsed before the merge** (2026-12-03, local only, never pushed): a simulated pull-request merge of `72120d6`
  into main `2ada0e7` (`9ac8887`); the rollback made on it as above. The plain revert's tree equals `3cfd4c2`'s
  (`5cde2aef…`), and the final rollback's tree equals `d7988c1`'s (`5b672f42…`), the approved rollback, byte for
  byte. Its whole suite: 3,439 passed, 0 failed, 52:39 (as `d7988c1`). Script `~/hc-work/stage-b/step14/l10_dry_run.sh`; the real L10 runs it on the real
  merge commit.

  Until L10 is accepted, a rollback would need the same work first (section 7.3, "If merge 2 must be undone").
- **The public copy:** prepared after the live steps; the push is yours.

**Owner's standing notes, after the merge:**
- **After any Blueprint sync,** open the caps card (signed in, the spall example's Papers screen) and confirm the
  three values are still the set ones: $5.00 per paper, 3 per visit and $30.00 in total, each marked "set" in the
  history for both services.
- **Before any deploy, change of settings or rollback,** the reading check (section 7.3a), in its order: pause, and wait
  10 minutes after its deploy is live; stop every reading listed; reload until "None", then twice more a minute apart;
  make the change; run its checks; unpause. If something private may be showing, section 7.3, case (a), first.

## 7. Deploy and revert

### 7.1 Who runs the migration at deploy

As for merge 1 (its packet, section 7.1): `render.yaml`, unchanged, gives both services the pre-deploy command
`python -m hypocurate.db.migrate upgrade`, under an advisory lock. In the rehearsal, merge 2's pre-deploy took the
live-like database from 0011 to 0012 with no existing row changed.

### 7.2 Why not a downgrade

0012's downgrade refuses once a live reading, an upload or a cap record exists (plan section 12). The services record
the caps at their start (L4), so after the deploy the downgrade will refuse. A rollback keeps 0012.

### 7.3 The rollback: a commit on top of the post-merge main, keeping 0012, patched

**What the plan said, corrected.** The plan (section 12) said a rollback would revert merge 2's code and keep
migration 0012, its models and their tests, and that merge 2's rows would stay unused because "merge 1's screens read
only `kind = 'imported'` readings and `kind = 'example'` projects". The rehearsal showed that statement false. Merge 1's
queries join `reading` with no filter on its kind, and list projects of every kind to signed-in visitors. The plain
rollback (`3cfd4c2`) showed, on a copy of the rehearsal database:
- signed out, 73 of 110 pages differing from merge 1's ("31 papers", Paper 8 twice, 438 records instead of 435, Paper 8
  with 6 records instead of 3);
- signed in, the deleted upload listed as a third project; its Records page a 500, its `/remove` address resetting the
  connection;
- not on a page but worse: a re-run of the spall example would have tested re-read records.

The live site is not affected today: it holds no re-read or upload.

**Second-model review: approved at round 2 on `d7988c1` (2026-12-03), for the rehearsed scope**: the two examples
and the rehearsed rollback paths (a re-read, a stopped re-read, a kept and a deleted upload, on a database at 0012).
Nine of its ten round-1 items were resolved at round 2, with no further defect found. Item 1 needed three wording
edits, made in the review and here, with no code change and no new round. The review:
`~/hc-work/stage-b/step13/rollback_patch_review.md`, section 8.

**The patch** (owner's choice, 2026-12-02):
- **In merge 1's code**, two named settings in `hypocurate/projects/view.py`:
  `SHOWN_PROJECT_KINDS = ("example",)` and `SHOWN_READING_KINDS = ("imported",)`. Each query merge 2's rows could
  reach now filters on them (`view.py`, `records.py`, `results.py`, `steps.py`, `bundle.py`). A project with a
  version of another kind is "not found" (404). The review lists every merge 1 statement on the six tables, from a
  parse of the whole repository (second model's round 1). Of the 18 application reads, 13 were changed and five were
  retained; the review gives each one's reason. Round 2 also made the command-line `status` and `check-files`
  hide a slug whole, as the website does (`view.HIDDEN_SLUGS`), and made the loader refuse a bundle whose slug holds a project of another kind
  (before, a version-2 bundle could load onto an upload's slug).
- **A new test,** `tests/test_rollback_m2_kinds.py::test_merge_1_s_code_does_not_see_the_rows_merge_2_left`, with a
  mutation check on each filter (8, each caught); round 2 added 5 more, each caught (the re-run mutation at the
  reconstructed-records comparison).
- **Two test-helper fixes** (the first full suite on the rollback found 114 failures and errors of 3,437; none from
  the patch):
  - `tests/test_web_projects.py::load`: the rollback keeps merge 2's version, which marks a bundle with the database's
    head revision;
  - `tests/test_web_open_pages.py::make_kind`: also drops 0012's kind-dependent constraints (that hunk only).
- **Four signed-in assertions in `test_web_open_pages.py` changed by the owner's decision** (2026-12-02): after a
  rollback a signed-in visitor sees nothing of a project of another kind. They now assert a 404 signed in (line 163),
  its absence from `/projects` (lines 189 and 203), and the planted-value test's proof by a database query followed by
  the signed-in absence (line 672). Every signed-out assertion is unchanged.

After these changes the six affected files and the new test pass (155 tests).

**The patched rollback, rehearsed** (image `rollback-m2-wip`, `sha256:d40a63d0…`: the live image plus 0012, the models
and the five patched files; database `hc_m2_rb`, a fresh copy holding the line 10 re-read, a stopped re-read, the
deleted upload and a stopped upload). The reference is merge 1's own image on a copy with merge 2's rows taken out.
17 of 17 passed, among them:
- the pre-deploy recognises 0012 and changes nothing;
- signed out, all 110 pages byte for byte equal to merge 1's: 0 differ;
- signed in, every page equal apart from the month's spending line, which still counts the readings' calls ($1.84:
  the readings' $1.83, plus $0.0098 from run 16's two calls to the stub provider in the baseline; no model was
  called for them);
  no page errors;
- both uploads, kept and deleted: not listed; every address 404 signed in, 303 signed out;
- a re-read value's number gives the same page as one that does not exist;
- `examples check-files`: the two examples only, every stored CSV equal;
- re-runs of both examples, with the re-reads in the database, match their stored results exactly;
- no row changed by reading the pages; the worker idles; no error in the web log.

**What the overlay image does not prove:** that a fresh build of the rollback commit installs the same packages.

**Still to finish:**
- the rollback commit: `d7988c1` on `rollback-m2-sim` (round 2, on `d66bdf2`; simulated; made again on the real main
  after the merge);
- its whole suite: 3,439 passed, 0 failed, 57:04 (`d66bdf2`: 3,437 passed, 53:16);
- the patched image's content checked against `d66bdf2`: equal, 291 files (sha256:d40a63d0…). **The rehearsal ran on
  that image, so round 2's changes were not rehearsed on an image.** Those changes are the command-line tools hiding
  a slug whole, and the loader's refusal. They are covered by the whole suite. L10 builds the image from the real
  commit and repeats every rehearsal check on it;
- after the real merge, the rollback made again on the real main, with the same proofs, before it is called ready
  (owner's step L10, section 6): TO FILL.

**If merge 2 must be undone.** Two cases, kept apart (rewritten after the second model's review, paste 1, point 4,
and its review of the answer paste, 2026-12-03, item 1; the owner's choice of controls, 2026-12-03):
**(a) something private may be showing**, and **(b) any other reason**. Render's own words for every control used
here are in section 7.3b.

**(a) Something private may be showing (disclosure suspected).** First close the site, and keep it closed until a
signed-out check, made while it is still closed, shows that nothing private is reachable. Pausing readings alone is
not enough: existing pages and downloads stay reachable. Under maintenance mode nobody can open the site, you
included: no sign-in, no caps card and no Stop until step 7. While the site is closed, the suspended worker and two
lines run from the web service's shell take the place of Stop and the caps card. None of this has been rehearsed on
Render; the two lines were tested in the images (below).

**The checks used in steps 6 and 7** (the same before and after reopening; the second model's reviews of `e8c3244`
and of the drain paste). Each expectation is what the final image and the rollback image returned, signed out, in the
table below:
- **an upload's direct addresses,** kept or deleted (`/projects/upload-…` and its `/papers`, `/reading`, `/records`,
  `/export`, `/export/records.csv` and `/remove`): **303 to `/login`**, showing nothing of the upload;
- **`/projects`:** signed out, `/projects` returns 200, lists only the two examples, and shows no upload name, slug,
  or private content;
- **Home (`/`), `/health`, `/login`, each example's step pages and its CSV, and the re-read's `?job=` address:**
  **200**, showing no upload name, slug or private content. The `?job=` address shows exactly the page without
  `?job=`;
- **an example's own address** (`/projects/grain-size-fcc-run-11`, `/projects/spall-strength-30-papers`): **303 to its
  Result page** (`/projects/<example>/result`), which is public.
**Any other response, or a check you cannot complete, means: stay closed** (before reopening) **or close again**
(after: step 1).

**What both images returned** (2026-12-03, before the merge). The owner's check line of step 6, run as pasted inside
each image's web service (`sh -c`, readings paused, production settings), against the scratch database `hc_m2_drain`
(both examples; a kept upload, `upload-1aa12bfe833b`, file `Paper28.pdf`; a deleted upload, `upload-198b8c94e205`;
re-read job 1). Every address was run five times, with the words: each upload's slug, the kept upload's file name, and
each example's slug. No upload's slug or file name appeared on any page, under either code; `/projects` showed both
examples' slugs under both. The rollback image is `rollback-m2-d66bdf2` (the patched rollback as rehearsed). Records:
`~/hc-work/stage-b/step14/routes/` (`merge2.tsv`, `rollback.tsv`, the scripts).

| Address (signed out) | Merge 2 (`m2-72120d6`) | Rollback (`rollback-m2-d66bdf2`) | Upload slug or file name on the page |
|---|---|---|---|
| `/` | 200 | 200 | none |
| `/projects` | 200 | 200 | none |
| `/health` | 200 | 200 | none |
| `/login` | 200 | 200 | none |
| `/projects/grain-size-fcc-run-11` | 303 /projects/grain-size-fcc-run-11/result | 303 /projects/grain-size-fcc-run-11/result | none |
| `/projects/grain-size-fcc-run-11/claim` | 200 | 200 | none |
| `/projects/grain-size-fcc-run-11/plan` | 200 | 200 | none |
| `/projects/grain-size-fcc-run-11/papers` | 200 | 200 | none |
| `/projects/grain-size-fcc-run-11/reading` | 200 | 200 | none |
| `/projects/grain-size-fcc-run-11/records` | 200 | 200 | none |
| `/projects/grain-size-fcc-run-11/dataset` | 200 | 200 | none |
| `/projects/grain-size-fcc-run-11/result` | 200 | 200 | none |
| `/projects/grain-size-fcc-run-11/export` | 200 | 200 | none |
| `/projects/grain-size-fcc-run-11/export/records.csv` | 200 | 200 | none |
| `/projects/spall-strength-30-papers` | 303 /projects/spall-strength-30-papers/result | 303 /projects/spall-strength-30-papers/result | none |
| `/projects/spall-strength-30-papers/claim` | 200 | 200 | none |
| `/projects/spall-strength-30-papers/plan` | 200 | 200 | none |
| `/projects/spall-strength-30-papers/papers` | 200 | 200 | none |
| `/projects/spall-strength-30-papers/reading` | 200 | 200 | none |
| `/projects/spall-strength-30-papers/records` | 200 | 200 | none |
| `/projects/spall-strength-30-papers/dataset` | 200 | 200 | none |
| `/projects/spall-strength-30-papers/result` | 200 | 200 | none |
| `/projects/spall-strength-30-papers/export` | 200 | 200 | none |
| `/projects/spall-strength-30-papers/export/records.csv` | 200 | 200 | none |
| `/projects/spall-strength-30-papers/reading?job=1` | 200 | 200 | none |
| `/projects/upload-1aa12bfe833b` | 303 /login | 303 /login | none |
| `/projects/upload-1aa12bfe833b/papers` | 303 /login | 303 /login | none |
| `/projects/upload-1aa12bfe833b/reading` | 303 /login | 303 /login | none |
| `/projects/upload-1aa12bfe833b/records` | 303 /login | 303 /login | none |
| `/projects/upload-1aa12bfe833b/export` | 303 /login | 303 /login | none |
| `/projects/upload-1aa12bfe833b/export/records.csv` | 303 /login | 303 /login | none |
| `/projects/upload-1aa12bfe833b/remove` | 303 /login | 303 /login | none |
| `/projects/upload-198b8c94e205` | 303 /login | 303 /login | none |
| `/projects/upload-198b8c94e205/papers` | 303 /login | 303 /login | none |
| `/projects/upload-198b8c94e205/reading` | 303 /login | 303 /login | none |
| `/projects/upload-198b8c94e205/records` | 303 /login | 303 /login | none |
| `/projects/upload-198b8c94e205/export` | 303 /login | 303 /login | none |
| `/projects/upload-198b8c94e205/export/records.csv` | 303 /login | 303 /login | none |
| `/projects/upload-198b8c94e205/remove` | 303 /login | 303 /login | none |

- **The `?job=` address,** compared byte for byte with the page without `?job=`, signed out, for `?job=1` (a finished
  re-read), `?job=6` (a stopped one), `?job=99` (none) and `?job=abc`: identical, under both codes.
- **Signed in** (a throwaway password made for the local container): under the rollback, each upload's address
  answers 404 "no project …" and `/projects` lists no upload; under merge 2, uploads are visible signed in, as
  designed.
- No error or traceback in either web service's log.

**The two shell lines** (open **hypocurate-web**, then **Shell**; paste a line as it is and press Enter). They use the
service's own `DATABASE_URL`; neither prints it.
- **Line (a), read only: every reading queued or running** (job, kind, state, who asked, when, project), then the
  counts. It reads the tables directly, so it works under merge 2's code and under the rollback's, which keeps
  migration 0012:
  ```
  cd /app && python -c 'import os,psycopg; c=psycopg.connect(os.environ["DATABASE_URL"]); c.read_only=True; rows=c.execute("SELECT j.id, j.kind, j.status, j.stop_requested_at IS NOT NULL, j.requested_by, j.requested_at, p.slug FROM reading_job j JOIN project p ON p.id = j.project_id WHERE j.status IN (%s, %s) ORDER BY j.requested_at", ("queued", "running")).fetchall(); [print(r[0], r[1], r[2] + (", stop asked" if r[3] else ""), "|", r[4], "|", r[5].isoformat(timespec="seconds"), "|", r[6]) for r in rows]; print(len(rows), "queued or running;", sum(r[2] == "queued" for r in rows), "queued")'
  ```
- **Line (b): Stop, for every reading queued or running,** through the same function the Stop button uses
  (`live.stop`), so it writes what a Stop writes (the job's stop and its events; a Stop writes no audit row). A queued
  reading ends at once ("stopped", nothing spent). A running one is marked "stop asked"; the next merge 2 worker
  ends it once its heartbeat is more than 120 seconds old ("failed: the worker restarted"; its open call at its
  reserved maximum), and merge 1's worker
  ignores it. **It works only while the web service runs merge 2:** the rollback has no `live.stop`. That is why it is
  run at step 3, before the rollback is deployed (owner, 2026-12-03).
  ```
  cd /app && python -c 'import os; from sqlalchemy import text; from hypocurate.db.engine import make_engine; from hypocurate.projects import live; e=make_engine(os.environ["DATABASE_URL"]); jobs=e.connect().execute(text("SELECT id, project_id, status FROM reading_job WHERE status IN (:q, :r) ORDER BY id"), {"q": "queued", "r": "running"}).all(); [print(j, s, "->", live.stop(e, p, j, by="the owner, from the web service shell")) for j, p, s in jobs]; print(len(jobs), "readings: each queued one ended, each running one asked to stop")'
  ```

1. **Close the site.** In Render, open **hypocurate-web**, then **Settings**; scroll to the **Maintenance Mode**
   section; turn the switch on and confirm in the dialog. In a private window, open
   https://hypocurate-web.onrender.com/ : it must show Render's maintenance page (status 503), not the site. Every
   visitor, signed in or not, now gets that page.
2. **Stop the worker.** In Render's list of services, tick **hypocurate-worker** and choose **Suspend** in the action
   menu that appears. While it is suspended no reading is claimed and no request is sent. A reading that was running
   ends when the worker stops ("failed: the worker restarted", its open call counted at its reserved maximum); if the
   worker is killed before it can end the job, the job stays "running" until a merge 2 worker starts and ends it. A
   reading that was queued stays queued until step 3 ends it. Render's documentation does not describe suspending or
   resuming (section 7.3b).
3. **Pause readings, then end every reading from the shell, while the web service still runs merge 2.**
   - Open **hypocurate-web**, then **Environment**; set `HYPOCURATE_READINGS_PAUSED=1` and Save. The web service
     restarts behind maintenance mode; wait for its **Events** page to show the deploy live.
   - Open **hypocurate-web**, then **Shell**. Run line (a): it lists every reading queued or running. Run line (b): it
     stops each one. Run line (a) again: it must end `0 queued`; any reading still listed must say `running, stop
     asked`.
   - From here on nothing can be queued: the site is closed to everyone, and readings are paused.
   - If a line fails, or line (a) still shows a queued reading, keep the worker suspended and tell me.
4. **Tell me** the address and what is showing. We decide together: **(i)** the rollback, or **(ii)** merge 2 stays,
   with a fix deployed the same way, behind maintenance mode.
5. **Deploy, still closed.** For (i), the rollback, as in (b) step 3 below: the rollback commit made again if main has
   moved since L10 was accepted; your go to push; a pull request with its proofs, merged by you when its checks have
   passed; Render deploys it; the pre-deploy finds 0012 and changes nothing. For (ii), the fix's pull request, the
   same way. On **hypocurate-web**'s **Events** page the latest deploy must say it is live and must name that commit.
   Render's documentation says a service in maintenance mode "remains up and running"; a deploy behind maintenance
   mode has not been rehearsed.
6. **The signed-out check, still closed, from the web service's shell.** Open **hypocurate-web**, then **Shell**
   (Render's documentation: a service in maintenance mode "is still reachable over your private network and via
   SSH"). The image has no `curl`, so the check is one line of Python. It asks the running site for one address, with
   no sign-in, as a visitor would, and prints the status, where it redirects, and whether some words appear. Paste
   it, with `/projects/ADDRESS` replaced by the address (the part after `onrender.com`) and `WORDS THAT MUST NOT SHOW`
   replaced by a few words of the private content, both kept in single quotes:
   ```
   python -c 'import http.client as h,os,sys; a,t=sys.argv[1],sys.argv[2]; c=h.HTTPConnection("localhost",int(os.environ.get("PORT") or 8000),timeout=20); c.request("GET",a); r=c.getresponse(); b=r.read().decode("utf-8","replace"); print(r.status, r.getheader("Location") or "-", "TEXT FOUND" if t and t in b else "text not found")' '/projects/ADDRESS' 'WORDS THAT MUST NOT SHOW'
   ```
   - Each result must be the table's, for that address: an upload's address `303 /login text not found`; `/projects`,
     Home, `/health`, `/login`, an example's step page or CSV, and the `?job=` address `200 - text not found`; an
     example's own address `303 /projects/<example>/result text not found`.
   - For `/projects`, run it once more with each example's slug (`grain-size-fcc-run-11`, then
     `spall-strength-30-papers`) as the words: each must print `200 - TEXT FOUND` (both examples listed).
   - Run it for the affected address, for every other address that showed the private content, and always for the
     upload's Reading, Records, Export and CSV addresses, Home and `/projects`.
   - **Anything else, or a check you cannot complete: stay closed** and tell me.
   - The command was tested in the final image `hypocurate:m2-72120d6` against a stand-in server: it printed
     `303 /login text not found` for a redirect and `TEXT FOUND` for a page holding the words. It has not been run
     in Render's shell.
7. **Reopen, and check the same addresses the same way.** **hypocurate-web**, then **Settings**, **Maintenance
   Mode**: turn the switch off and confirm. At once, in a private window (not signed in), open each address from step
   6, with the same expectations: an upload's address must show the sign-in page; `/projects` must list only the two
   examples and no upload; Home and the other public pages must open and must not show the private content. Then, signed in, for the rollback, a known upload's direct address (`/projects/upload-…`) must
   answer "no project"; its absence from the list alone is not enough. **Anything else, or a check you cannot
   complete: close again** (step 1) and tell me.
8. **The worker, after (i), the rollback: resume only when nothing is queued.** The worker is still suspended.
   - Open **hypocurate-web**, then **Shell**, and run line (a). It runs under the rollback's code. It must end
     `0 queued`. A reading listed `running, stop asked` may stay: merge 1's worker ignores it.
   - **Only then** resume: in the services list, tick **hypocurate-worker** and choose **Resume**. Render's
     documentation does not say whether a resumed service runs its last deployed commit or the latest one (section
     7.3b). With nothing queued, either is safe: merge 1's worker never claims a reading job, and a merge 2 worker
     would find nothing to claim and would end any `running, stop asked` job once its heartbeat is more than 120
     seconds old.
   - On the worker's **Events** page the latest deploy must say it is live and name the rollback commit. If it names
     an older commit, open **Manual Deploy** and choose **Deploy latest commit**.
   - **If line (a) fails or shows a queued reading, the worker stays suspended** and you tell me. Line (b) cannot run
     under the rollback's code.
   - Before merge 2 is ever deployed again: suspend the worker first (step 2), keep readings paused, and after that
     deploy follow step 9 before resuming it.
9. **The worker, after (ii), or when merge 2 returns after (i): resume only when the queue is drained.** The worker
   is still suspended, the site is open, and readings are paused. **Drained means: zero queued readings, and every
   reading still listed as running marked "stop asked".**
   - Signed in, open the spall example's Papers screen and stop every reading the caps card lists (a queued one ends
     at once, from the web service, with nothing spent; this needs no worker); or, from **hypocurate-web**'s
     **Shell**, run line (b). Then check that the queue is drained: line (a) ends `0 queued`, and every reading it
     lists says `running, stop asked`.
   - Only when it is drained: resume the worker (services list, tick **hypocurate-worker**, **Resume**). Its Events
     page must name the same commit as the web service's. If line (a) fails or shows a queued reading, the worker
     stays suspended and you tell me.
   - **After the worker has recovered** (its Events page shows it live), reload the caps card until it says "None: no
     reading is queued or running." The worker ends every running job marked "stop asked" once its heartbeat is more than 120 seconds old. **Only then**,
     and only after that deploy's checks (for merge 2, L3 to L5), unpause, as in section 7.3a, step 6. If it does not
     reach "None" within about five minutes, keep readings paused and tell me.

**The two lines, tested** (2026-12-03, before the merge; the record, as printed, in
`~/hc-work/stage-b/step14/drain/test_log.txt`). On a scratch copy of the rollback rehearsal's database (`hc_m2_drain`,
from `hc_m2_rb`) holding a queued re-read (job 6), a queued upload's reading (job 7) and a running re-read (job 8);
each line run with `sh -c` in the image, as pasted in the shell. The rollback image is `rollback-m2-d66bdf2` (the
patched rollback as rehearsed; `d7988c1`'s round 2 changes do not touch these tables or psycopg). `reclaim_stale` is
the merge 2 worker's first call at its start.
```
# drain test, 2026-12-03 07:44 PST; database hc_m2_drain (copy of hc_m2_rb + jobs 6 queued re-read, 7 queued upload reading, 8 running re-read)
## fingerprint before (reading_job md5; reading_event count, md5)
9c7f5c73f9bc3db3cbfc79b15239a473
129|e2d76a054bafb50c129c1e0e5c859b14
## line (a), merge 2 final image hypocurate:m2-72120d6
6 re_read queued | Test visitor A | 2026-12-03T15:44:05+00:00 | spall-strength-30-papers
7 first_read queued | Test visitor B | 2026-12-03T15:44:05+00:00 | upload-1aa12bfe833b
8 re_read running | Test visitor C | 2026-12-03T15:44:05+00:00 | spall-strength-30-papers
3 queued or running; 2 queued
## line (a), rollback image hypocurate:rollback-m2-d66bdf2
6 re_read queued | Test visitor A | 2026-12-03T15:44:05+00:00 | spall-strength-30-papers
7 first_read queued | Test visitor B | 2026-12-03T15:44:05+00:00 | upload-1aa12bfe833b
8 re_read running | Test visitor C | 2026-12-03T15:44:05+00:00 | spall-strength-30-papers
3 queued or running; 2 queued
## fingerprint after both line (a) runs (must equal before)
9c7f5c73f9bc3db3cbfc79b15239a473
129|e2d76a054bafb50c129c1e0e5c859b14
## line (b), merge 2 final image hypocurate:m2-72120d6
6 queued -> ended
7 queued -> ended
8 running -> asked
3 readings: each queued one ended, each running one asked to stop
## line (a) again, merge 2 final image
8 re_read running, stop asked | Test visitor C | 2026-12-03T15:44:05+00:00 | spall-strength-30-papers
1 queued or running; 0 queued
## line (a) again, rollback image
8 re_read running, stop asked | Test visitor C | 2026-12-03T15:44:05+00:00 | spall-strength-30-papers
1 queued or running; 0 queued
## the jobs after line (b) (id, status, stop asked by, end reason)
6|stopped|the owner, from the web service shell|visitor
7|stopped|the owner, from the web service shell|visitor
8|running|the owner, from the web service shell|-
## the events line (b) wrote (job, kind, detail)
6|stop_requested|{}
6|ended|{"reason": "visitor", "status": "stopped"}
7|stop_requested|{}
7|ended|{"reason": "visitor", "status": "stopped"}
8|stop_requested|{}
## audit_log rows written since the copy (a Stop writes none)
ERROR:  column "created_at" does not exist
LINE 1: SELECT count(*) FROM audit_log WHERE created_at > now() - in...
                                             ^
## audit_log rows: hc_m2_drain 969, hc_m2_rb (its source) 969 (a Stop writes no audit row)
## what the next merge 2 worker does first (its start-up call, reading.jobs.reclaim_stale), final image
reclaim_stale ended: [8]
{"reading_ended_stale": 8}
8|failed|worker_restarted|the worker restarted during the reading; it is not resumed
## line (a) after it, final image
0 queued or running; 0 queued
```

**(b) Any other reason to undo merge 2.** The site stays open, and you stay signed in.
1. **Pause readings first,** and wait for the old web instance to be gone (section 7.3a, step 1).
2. **The reading check:** stop every reading listed, and reload until the caps card says "None", then twice more a
   minute apart (section 7.3a, steps 2 and 3).
3. **The rollback:**
   - the rollback commit made again if main has moved since L10 was accepted;
   - your go to push;
   - a pull request with its proofs, merged by you when its checks have passed;
   - Render deploys it, and the pre-deploy finds 0012 and changes nothing.
4. **Before anything else after the revert:**
   - both services' Events pages show a latest deploy that is live and names the accepted rollback commit;
   - signed in, a known upload's direct address (`/projects/upload-…`) answers "no project". Its absence from the
     list alone is not enough.
5. **Then:** signed out, both examples are as before merge 2; signed in, no upload is listed.
6. **If something private is found at any point,** go to case (a), step 1.

**The pause setting under merge 1's code** is ignored: merge 1 does not read it, and cannot queue a reading. It can
stay set. If merge 2 is deployed again, the setting is read again: readings stay paused until you unpause them after
that deploy's checks. Merge 2's rows stay in the database, unused and never deleted.

### 7.3a A reading queued or running when a rollback is deployed

Merge 1's worker does not know reading jobs. It never claims one, ends one or takes one over. What happens to a
reading caught by the rollback:

- **Running, in the usual case: it ends at the deploy.**
  - Render stops merge 2's worker with SIGTERM. The worker's signal handler sets the same stop that the reading's
    watch loop checks every second (`worker.py`, `reading_jobs.work(engine, job, stop=stop)`).
  - The reading's process is killed. The job ends "failed: the worker restarted", and its open call becomes
    "interrupted", counted at its reserved maximum (`reading/jobs.py`, `work` and `end`).
  - Tested in parts: a stop during a reading (`test_reading_jobs.py::test_a_shutdown_stops_the_reading_process_and_the_job_is_not_resumed`),
    and SIGTERM setting the stop (`test_worker.py::test_sigterm_shuts_the_worker_down_releasing_its_claim_and_stopping_its_child`,
    for a run).
  - **Not tested as one piece:** SIGTERM during a reading. The rehearsal's rollback had no reading running.
- **Running, if the worker is killed before it can end the job** (Render's shutdown wait runs out, or the instance
  dies): **it stays "running" for ever under merge 1.** Its open call stays "started", and nothing ends it until merge
  2 is deployed again.
- **Queued: it stays queued for ever under merge 1.** No request is sent.

**What a visitor sees meanwhile: nothing of it.**
- Merge 1 has no reading screens. The Reading screen's status box asks an address merge 1 does not have.
- A re-read's example shows its imported reading only (section 7.3).
- An upload's addresses answer "no project" signed in (404), and send a visitor who is not signed in to the sign-in
  page (303 to `/login`): checked in the rollback image (section 7.3(a), the table).
- The visitor is not told what happened to their reading.

**How its open call counts in the month meanwhile.**
- Merge 1's monthly total counts each call at its cost, or at its reserved maximum when it has none
  (`spend._MONTH_TOTAL`: `coalesce(cost, max_cost)`).
- So a call left "started" or "interrupted" counts at its maximum. That is one request's reservation; the job's
  finished calls count at their cost.
- Merge 1's $50 monthly cap counts it like any call. Meanwhile no reading call is sent: merge 1 never starts one.

**When merge 2 is deployed again.**
- **A job left running:** before claiming anything, the worker ends every running job whose heartbeat is more than 120
  seconds old (`reclaim_stale`). The job becomes "failed: the worker restarted", and its open call "interrupted" at
  its maximum, which it was already counted at. The month's figure does not change.
- **A job left queued is claimed and read.** It may be days after it was asked, with nobody watching. It spends money
  under the caps as they are then: each request is checked against the per-paper limit, the total and the month
  before it is sent.

**The owner's step: the reading check** (owner, 2026-12-03; reordered after the second model's review, paste 1,
point 3c). Before a deploy, a change of settings in Render or a rollback, always in this order:
1. **Pause, then wait until the old web instance is gone** (the wait added after the second model's review of the
   answer paste, 2026-12-03, item 2).
   - On **hypocurate-web**'s **Environment** page, set `HYPOCURATE_READINGS_PAUSED=1` and Save. Render starts a new
     web instance with the setting and then moves all traffic to it.
   - On **hypocurate-web**'s **Events** page, wait for the deploy your save started to say it is live. Note the time.
   - **Then wait 10 minutes** before step 3's final check. Why (Render's words in section 7.3b): the old, unpaused
     instance can still finish a request it took before the switch. Render sends it SIGTERM 60 seconds after the
     switch, and SIGKILL if it has not exited within its shutdown delay: 30 seconds by default, at most 300.
     `render.yaml` sets no shutdown delay, so the default applies unless it was changed through Render's API. The
     documentation does not say whether the Events page's "live" comes at the switch or after the old instance has
     stopped, so the wait is counted from "live" and covers the largest delay Render allows (60 + 300 seconds = 6
     minutes), with room to spare. After SIGKILL, nothing the old instance started can commit.
   - The caps card then says "Readings are paused by the site's owner". Nobody can queue a reading, re-read or upload
     on the new instance. You stay signed in, and the site stays open. Pausing restarts only the web service; a
     reading the worker is running carries on.
   - **At the first launch this cannot matter:** the instance replaced at L2 runs merge 1, which cannot queue a
     reading.
2. **Stop every reading listed.** Signed in, open the spall example's Papers screen. The caps card lists every
   reading queued or running, across projects: who asked, when, its state, and a link to its Reading screen. Stop each
   one from its Reading screen (Stop works while paused):
   - a queued reading ends at once, with nothing spent;
   - a running one sends no further request and ends when its current request returns.
3. **Reload until "None", after the 10-minute wait.** Reload the page until the card says "None: no reading is
   queued or running." Then reload twice more, a minute apart; each must say "None". If a reading appears, stop it and
   start these two reloads again.
4. **Make the change** (the deploy, the setting or the rollback).
5. **Run its checks** (for this merge, L3 to L5; for a rollback, section 7.3).
6. **Unpause.** Set `HYPOCURATE_READINGS_PAUSED=0` (or remove it) and save. The card no longer says paused. After a
   rollback to merge 1 there is nothing to unpause: merge 1 ignores the setting and cannot queue readings.

**What prevents a new submission is the pause switch, not the "None" check.** "None" only shows that the queue is
empty at the moment the page was loaded. A reading could be queued a second later. With readings paused, none can be,
from step 1 until you unpause at step 6, through the change and its checks (the second model's review, pastes 1 and
3).

**If one will not stop.** A running reading still listed several minutes after its stop (it says "running, stop
asked"):
- **Restart the worker in Render** (the worker's page, then Manual Deploy, then "Restart service"). The worker ends the
  reading at its shutdown: "failed: the worker restarted". Its open call is counted at its reserved maximum, at most
  the per-paper limit for the reading as a whole.
- **If the worker cannot end it** (it was already dead): the next worker ends it within about two minutes of starting,
  once its heartbeat is 120 seconds old.
- **If it is still listed after that,** do not deploy, change settings or roll back. Ask me first.

Until Stage B item 31 is built, a reading left queued across a rollback would be read later with nobody watching
(above). What prevents a new one being queued is the pause switch, set first. Stopping every reading listed, and
reloading until the card says "None", then empties the queue.

### 7.3b What Render's documentation says (read 2026-12-03)

Quoted as published; not rehearsed on the live services.

**Maintenance mode**, https://render.com/docs/maintenance-mode:
- "A web service in maintenance mode remains up and running, but it's unreachable from the public internet."
- "A web service in maintenance mode is still reachable over your private network and via SSH."
- "Maintenance mode is available only for paid web services." (hypocurate-web is on the paid instance type
  `0.5c-512mb`.)
- "From your web service's Settings page in the Render Dashboard, scroll down to the Maintenance Mode section:"
- "Toggle the switch and confirm your action in the dialog that appears."
- "Render immediately enables maintenance mode for the service."
- "You can disable it at any time by toggling the switch back."
- "Render responds to every incoming request with a 503 Service Unavailable status code"
- The page names no exception by address, header or path: you cannot sign in while it is on.

**How a deploy replaces an instance**, https://render.com/docs/deploys ("Zero-downtime deploys", "Sequence of
events", "Graceful shutdown"):
- "This zero-downtime deploy sequence applies to web services, private services, background workers, and cron jobs."
- "your original instance continues to receive all incoming traffic while the new instance is spinning up"
- "Render also updates its networking configuration so that your new instance begins receiving all incoming traffic:"
- "After 60 seconds, Render sends a SIGTERM signal to your app's process on the original instance."
- "If your app's process doesn't exit within its specified shutdown delay (default 30 seconds)"
- "Render sends a SIGKILL signal to force the process to terminate."
- "you can specify a longer shutdown delay (up to a maximum of 300 seconds)"
- Restarting: "Like any other deploy, Render creates a completely new instance of your service and swaps over to it
  when it's ready."
- **What it does not say:** which entry on the Events page marks the switch, or whether the old instance has stopped
  when the deploy shows as live. Hence section 7.3a's 10-minute wait, counted from "live".

**Suspending and resuming a service:** none of the pages read describes them: https://render.com/docs/deploys and
https://render.com/docs/background-workers do not mention suspending or resuming, https://render.com/docs/service-actions
does not exist (404), the documentation's index (https://render.com/llms.txt) lists no such page under "Service
actions", and its search for "suspend resume service" returned one unrelated page. So it is not documented there
whether a resumed service runs its last deployed commit or the latest one, whether a push deploys to a suspended
service, or which signal a suspension sends. Hence section 7.3(a), steps 8 and 9: the worker is resumed only when
nothing is queued, so that either commit is safe.

**Restricting a web service by address**, https://render.com/docs/inbound-ip-rules: "Setting IP rules for any
resource besides a managed datastore requires a Scale or Enterprise plan." Not used (owner, 2026-12-03).

### 7.4 CI time

The local whole suite took 48:45 to 58:18 on this branch's commits. The GitHub suite step took 46:13 on `a0344b4`
(with three other runs at once) and 39:22 on `693d77f`; every branch run since passed, `72120d6` included. The job limit is
90 minutes.

## 8. What the second model should review

**Approved (2026-12-03): "The /projects must-fix is resolved. I approve Stage B merge 2."** (section 1). What it was
asked to review, for the record. The two safeguards were approved at round 3 and are not sent again unless something
changed them. For this packet:
1. **The rollback patch** (section 7.3): **approved by the second model at round 2 on `d7988c1`** (2026-12-03), for
   the rehearsed scope, and not sent again. Its round-1 questions were: is the query audit complete; do the four changed signed-in
   assertions and the two helper fixes keep merge 1's tests meaningful; does the rehearsal prove the effect.
2. **Steps 10a, 10, 11 and 12**, never reviewed by the second model: the comparison's pairing rule, the upload and its
   delete (it uses 0012's exception as written), the caps card, the not-ready page. Their reviews are
   `docs/reviews/stage_b_merge2_step10a_pairing.md`, `…_step10_upload.md`, `…_step11_caps.md`, `…_step12.md`.
3. **The CLAUDE.md amendments** (section 3.6): does the wording say what the code does.
4. **The owner's steps** (section 6).

## 9. Decisions taken at stop 7, and open items

**Decided by the owner at stop 7 (2026-12-03), in this merge** (items 1 and 2: commit `693d77f`, from side commit
`5442a96`, tree equal; items 3 to 5: below):
1. **`examples status` and `examples check-files` list the examples only.** Before, they also listed uploads:
   `check-files` showed each upload as having no stored CSV and as not equal, and `status` showed an upload with 0
   readings. Test: `tests/test_uploads.py::test_the_examples_status_and_file_check_list_the_examples_only`.
2. **The delete confirmation counts every record it deletes.** For line 11's upload it now reads "its 14 records (7
   shown, 7 possible duplicates)", where before it said "its 7 records". With no possible duplicates the sentence is
   unchanged; the approved test at `tests/test_uploads.py:297` is untouched. Test:
   `test_the_delete_counts_every_record_it_deletes_possible_duplicates_included` (parametrized).
3. **The readings in progress on the caps card** (owner, 2026-12-03, option a). The card, signed in only, lists every
   reading queued or running across projects: who asked, when, its state, and a link to its Reading screen, where
   Stop works. When there are none it says "None: no reading is queued or running." It is used by the owner's
   reading check (section 7.3a). Commit `3575986`; test
   `tests/test_caps_card.py::test_the_card_lists_every_reading_queued_or_running_and_says_none_when_there_are_none`.
4. **The loader refuses a bundle whose slug holds a project of another kind** (owner, 2026-12-03, option a). The
   second model's item 3 on the rollback patch (round 1) led to it. It found that nothing stopped a bundle from
   naming an upload's slug, and the rollback's mutation check showed that a version-2 bundle naming `upload-…` loaded
   an example version on top of the upload. Merge 2's loader had the same gap. It now refuses such a bundle and
   writes nothing. Test: `tests/test_uploads.py::test_a_bundle_never_loads_onto_an_upload_s_slug` (versions 1
   and 2). Commit `3575986`.
5. **`examples status` and `check-files` hide a slug whole** when any of its versions is of another kind, as the
   website does for a visitor not signed in (the second model's item 8 on the rollback patch, applied to merge 2
   by the owner). Test: the mixed-version case in `tests/test_web_open_pages.py`. Commit `3575986`.

**Decided by the owner after the second model's review of the answer paste (2026-12-03), in `e8c3244`; item 9 in
the final commit:**
6. **The owner's steps:** L1 only looks at the worker's key, and any change to the worker is one save in L2, straight
   after its Runs check (section 6); the reading check waits 10 minutes after the pause's deploy is live before its
   final "None" (section 7.3a); undoing merge 2 has two cases, (a) something private may be showing, with
   maintenance mode, the worker suspended and a signed-out check from the web service's shell before reopening, and
   (b) any other reason (section 7.3). Render's documentation is quoted in section 7.3b. The owner chose maintenance
   mode over a new "site closed" setting (new code, and a new rollback review) and over Render's address rules (a
   Scale plan).
7. **The upload card** says, in the second model's words: "A file can pass the upload checks and still be unreadable.
   If the reader cannot open it or finds no pages, the reading fails before any model request." Test:
   `tests/test_uploads.py::test_the_upload_card_is_on_the_spall_example_s_papers_screen_for_signed_in_visitors_only`
   (failing first).
8. **The pause's audit record:** two instances starting at once could record the same change twice; that affects the
   audit history only, not admission. Said in `caps.record_paused` and the register entry `readings_paused` (with a
   history line); not serialized.

9. **Resuming the worker safely** (the second model's review of `e8c3244`; the owner's choice, 2026-12-03: drain
   before the rollback, no new code). Section 7.3(a): two lines from the web service's shell, line (a) read only and
   working under both codes, line (b) through `live.stop` and run at step 3 while merge 2 still runs; the worker is
   resumed only when line (a) shows nothing queued; the checks before and after reopening are the same, by kind of
   address; the drain condition is stated once. Both lines tested in the final image and the rollback image on a
   scratch database (section 7.3(a)). Rejected: a raw-SQL copy of `live.stop` for the rollback, and a new command in
   merge 2 and the rollback (new code, and a new rollback review).
10. **The checks before and after reopening are the table of what both images return** (the second model's review
   of the drain paste): `/projects` is public (200, only the two examples, no upload); an upload's addresses redirect
   to `/login`; an example's own address redirects to its Result page; the `?job=` address equals the page without
   it. Every address the checklist names was run under both images. The worker ends a running job marked "stop
   asked" once its heartbeat is more than 120 seconds old.

**Known and left as they are:**
- **CI's smoke step** still checks `/queries`; pointing it back at `/` is a workflow change for your review (step 12).
- **The analysis runs' agents** do not fill `error_detail`; that would change their spending code (step 12).
- **Stage B item 31 (owner, 2026-12-03), not this merge:** a reading left queued longer than a set time is ended
  "stopped: expired" instead of being read later with nobody watching. Until then, the pause switch (set first in the
  reading check) is what prevents a new submission; "None" on the caps card only shows the queue is empty at that
  moment (section 7.3a).
- **Stage B item 30:** analysis runs count a refused request at its largest cost, readings at zero; the month counts
  both ways, which only overstates it.
- **Stage B item 29:** the reader fixes (items 16, 21 to 26) after merge 2, as a reader version 3.
- **Item 27,** the pooled connections at the suite's end (deferred).
- **Deferred by the owner, to decide together after merge 2:** caching of open pages, opening the grain-size
  workbook, figure crops for signed-out visitors.
- **Records named by description** (Papers 22 and 29) stay unmatched in the comparison and are listed by name.
- **Not built from the mock-ups:** "Showing 7 of 30. Show all"; "About N minutes left" (the time since start is shown
  instead); drag-and-drop and several files per upload.
- **The README's measured range** ($0.59 to $2.87, 4 to 17 minutes) is from step 9; the rehearsal's line 10 re-read
  cost $0.50 and took 3 min 10 s, below it.
- **The per-visit cap** is a courtesy limit: a new sign-in is a new visit.
