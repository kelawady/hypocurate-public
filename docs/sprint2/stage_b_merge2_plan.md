# Stage B, merge 2: the plan (for the owner's approval)

Version 2026-11-30 v1.1: approved by the owner (2026-11-30), with live step L7 reworded (no wording about rights anywhere
in this merge) and Paper 13's stored cost sourced. Branch `stage-b-merge2-plan`, from main `2ada0e7`. **A plan only: no code, no migration
written, no model call, nothing pushed. No build work starts until the owner approves this plan.**

**What merge 2 delivers.** These were decided earlier (`stage_b_estimate.md`, section 4, and the owner's message of
2026-11-30); nothing here adds to them.
1. **The live reader:** reader version 2 runs on the live site, exactly as frozen.
2. **"Re-read a paper" on the spall example:**
   - a signed-in visitor picks one of the 30 papers;
   - they watch the five stages on the Reading screen;
   - they see the new values beside the stored ones, with how many agree.
   - A re-read never changes the stored records.
3. **The light upload:**
   - **What a visitor does:** a signed-in visitor uploads one PDF, watches it read, sees its labelled records
     read-only with their sources, and exports a CSV.
   - **Keeping:** an upload is kept until someone deletes it. Any signed-in visitor can see it and delete it, with one
     confirmation; a stub is left in its place.
   - **Limits:** the existing 50 MB size limit; nothing to tick before uploading.
   - **Disk:** the Papers screen shows how much disk uploads use, as information only.
   - **The Records screen:** an upload's Records screen carries a fixed line about what the reader does not check.
4. **Three caps:**
   - **The caps:** per paper (starting at $3), per visit (3 readings) and in total ($15). They are set in Render, and
     the site records each change.
   - **When a cap is reached:** the button turns off and says why.
   - **Stopping:** a reading stops by itself at the per-paper limit, and a "Stop this reading" button stops it by hand.
5. **The cost of a live reading:** it comes from its `model_call` rows and is never stored a second time.
6. **The figure crop:** shown in the Records side panel.
7. **Migration 0012** (appendix A).

**The owner's three decisions of 2026-11-30, built in:**
- **A. The re-read first, then the upload, on the same reading job.** The re-read is the test bench for the live
  reader, because the stored values give a known answer.
- **B. No reader changes in merge 2.** Version 2 runs as frozen. Item 23 (the km/s conversion) and the other reader
  items are not fixed now. The new item for the Stage B list is added on this branch (section 9).
- **C. The testing budget is proposed line by line** (section 7), for approval with this plan.

## 0. What the code holds today, and what it means for merge 2

What I found while planning, and what each finding changes. File references are to main `2ada0e7`.

1. **The end-to-end reading is not in the repository.**
   - **What the repository has:** only the building blocks: `hypocurate/reader/v2/read.py` (one text reading, the
     combining of two readings), Stage A's formula pass (`reader/agent.py`), the figure pass
     (`reader/v2/figure_pass.py`) and assembly (`reader/v2/records.py`).
   - **What runs them in order:** a script outside the repository, `~/hc-work/spall/scripts/v2_round.py`. Its SHA-256
     is recorded in `docs/reviews/v2_freeze_report.md`. The order is: two text readings, combined; the formula pass;
     the figure pass; assembly.
   - **What merge 2 does:** it brings that order into the repository as the site's reading runner, calling the frozen
     functions unchanged and in the same order.
   - **The proof that nothing about the reader changed:**
     1. The worker refuses to start a reading unless the version 2 fingerprint computed from the deployed files equals
        the frozen `d0bbac372ec5…`.
     2. A test runs the site's runner and the outside script on the same recorded model answers, and their records
        must be identical (step 2).
2. **A fresh read does two things the stored reads never did.**
   - **The stored rounds:** they reused saved figure locations and Stage A's saved velocity-trace readings.
   - **A re-read on the site:** it locates the figures (one Figure Reader request per captioned page) and reads every
     trace again (three requests per trace figure).
   - **So the stored costs understate a fresh read** for papers with many traces. Paper 13 has 14 trace figures.
     From the ledger I estimate about $2.7 to $3.0 for a fresh read of it, about 14 to 15 minutes of model time.
     Paper 29, with 22 plots and 2 traces, cost $1.73 on the held-out read and would cost about $2.0 to $2.3 fresh
     (UNVERIFIED; the rehearsal in section 7 measures both).
   - **Paper 13's stored cost, $3.01,** is the cost shown on the spall example's Reading screen (owner, 2026-11-30).
     My estimate for a fresh read agrees roughly with it.
3. **The reader records its calls in its own ledger, not in `model_call`.**
   - **How it works today:** `reader/client.py` uses the `anthropic` SDK and the Stage A ledger
     (`~/hc-work/spall/ledger.jsonl`). The ledger reserves each request's largest possible cost first, against
     $150 for all of Stage A.
   - **On the site:** the frozen functions take the client as an argument, so the site gives them its own client. It
     sends exactly the same requests, and records each one in `model_call` before it is sent (section 5.2). The
     frozen `client.py` is not changed or used on the site.
   - **Rule 12** says Stage B joins the two records; this is that join, for the site.
4. **The image does not yet hold what the reader needs.**
   - **pymupdf and Pillow** run today in a separate Python at `/tmp/hc-parse/venv/bin/python`.
   - **That path is fixed in the frozen file `reader/figures/plots.py`,** which ignores the setting
     `HYPOCURATE_PARSE_PYTHON` that `reader/read.py` honours.
   - **The `anthropic` SDK** is a development dependency only.
   - **`tests/test_skeleton.py` fails** if pymupdf is in the runtime lock (`PARSE_PACKAGES`). Section 6 says how this
     is handled without changing a frozen file.
5. **The worker has no job table.**
   - **How it works today:** the unit of work is a `run`, claimed through `run_claim` with a heartbeat every 15
     seconds, taken over after 120 seconds of silence, and recovered at most 3 times.
   - **What merge 2 adds:** a reading becomes a second kind of work for the same worker, with its own table
     (`reading_job`) and the same claim-and-heartbeat pattern.
6. **The merge-1 tables are append-only, with no way to delete.**
   - Deleting an upload needs a narrow exception, written into the database. It is described in section 5.3 and
     appendix A, and it is part of the migration's approval.
7. **Two roles, and one place the frozen code differs from CLAUDE.md:**
   - **The roles:** no `reader` or `figure_reader` role exists yet in `hypocurate/access/`.
   - **The difference:** CLAUDE.md rule 2 says the Figure Reader sees a figure crop "with its caption". The frozen
     version 2 figure pass sends the crop and the first 500 characters of page 1, and no caption
     (`reader/v2/figure_pass.py`).
   - **What merge 2 does:** under decision B it runs as frozen. The access role is written for what the frozen code
     sends, and this difference is put to the owner (stop 2).
8. **A conflict with CLAUDE.md rule 11.**
   - **What was decided:** decision 5 of 2026-11-29 put the caps' history on the /assumptions entry.
   - **What rule 11 says:** /assumptions "is generated from that file only".
   - **Proposal:** show the history on the Papers screen's caps card instead, and keep /assumptions from the register
     only. The register entry says where the history is shown. The owner decides with the plan.

## 1. Build steps, in order

Hours are working hours. The waiting is counted separately in the next table.

| # | Step | Hours | What the owner can see when it is done |
|---|---|---|---|
| 0 | Housekeeping: free disk checked, packet section 15 (`4ba8bd6`) brought onto the build branch, the new Stage B list item (section 9) | 1 | The branch, with section 15 and the list item |
| 1 | Migration 0012 as approved (appendix A), its tests, and the models and register entries for its constants | 9 | Nothing on screen; the tests, including each refusal in appendix A, section A.4 |
| 2 | The site's reading runner: the frozen functions in the frozen order; the fingerprint check at start; the replay proof against `v2_round.py` | 8 | A report: the same records from both on the same recorded answers, and the start refused on a wrong fingerprint |
| 3 | The reading job in the worker: claim, heartbeat, the events (section 4), stop, the restart rule, the time limit | 8 | A practice reading's events in the database, from a local stand-in for the model provider |
| 4 | The Reading screen from the events; the Re-read button on Papers; the Stop button | 8 | **Preview 1** (section 3): a practice re-read the owner watches, stage by stage |
| 5 | The comparison (new values beside the stored ones; how many agree within 2%); a re-read's Records; the figure crop in the side panel | 8 | The comparison and the crop, on the practice reading |
| 6 | **Safeguard 1, the spending path** (section 5.2): the site's client recording `model_call`; the per-paper limit reserved before each request; the total and per-visit caps; the caps' record | 8 | **Stop 3**: the change described, its tests, and the code as text for the second model |
| 7 | **Safeguard 2, the access roles** (section 5.1): `reader` and `figure_reader`, bound by the dispatcher to a reading job; the complete-input and planted-value tests on the outbound requests | 7 | **Stop 4**: the same |
| 8 | The image (section 6): pymupdf, Pillow and the `anthropic` SDK; the helper interpreter; the change to `test_skeleton.py`; a practice reading inside the image limited to 2 GB and 1 CPU | 5 | **Stop 5**: the test change, the image's digest, and its memory and time |
| 9 | **The cost-measuring rehearsal** (section 7): paid fresh reads on a scratch database, inside the image limited as on Render | 5 | **Stop 6** and **Preview 2**: a real re-read to watch; the report of highest and typical costs and what $15 covers |
| 10 | The light upload: the upload card, the upload project, its Reading and Records, the fixed line, the CSV, delete with its stub, the disk line | 12 | The upload, end to end, in the preview |
| 11 | The caps on screen: the buttons turned off with the reason, what is left, the caps' history | 4 | The Papers screen as in the image, with no checkbox on the upload card |
| 12 | Stage B items 4 and 28 (section 8); README and Help wording; today's web tests updated; the register entries | 8 | The suite green |
| 13 | The rehearsal: a scratch database built like the live one, the merge's upgrade, every screen and the caps checked; one paid re-read and one paid upload in it | 6 | **Stop 7**: the rehearsal record |
| 14 | The whole suite, the review packet, the second-model review of the whole merge | 8 | **Stop 8**: the packet |
| | **Total** | **105** | |

**Why 105 hours and not the estimate's 76:**
- **+8:** bringing the outside runner into the repository, with its proof (finding 1).
- **+5:** the image's helper interpreter, the change to `test_skeleton.py`, and a trial under Render's limits.
- **+3:** the delete exception in the database.
- **+5:** the cost rehearsal as its own step.
- **+3:** Stage B items 4 and 28.
- **+5:** the access tests on outbound requests, which are larger than for earlier roles because the frozen code
  builds its own requests.

**The waiting, counted.**
- **The whole suite locally:** about 50 minutes, run before each push.
- **GitHub's checks:** two runs per push, of 35 to 46 minutes each, running at the same time.
- **The disk:** no image is built while the suite runs; image builds happen before or after the suite.

| What | How many | Waiting |
|---|---|---|
| Whole suite before each push (pull request, then up to two fix rounds) | 3 | about 2.5 hours |
| GitHub's checks after each push | 3 | about 2.5 hours |
| The suite after the rehearsal fix-ups, before the packet | 1 | about 1 hour |
| Image builds (steps 8, 9, 13, 14), never during a suite | 4 | about 1 hour |
| Paid reads in the rehearsal (each about 10 to 20 minutes, one after another) | about 9 | about 2.5 hours |
| Second-model reviews: the two safeguards and the packet (the owner pastes, the reply comes back, I answer) | 3 rounds at least | the owner's time; usually a day each |
| **Machine waiting, total** | | **about 9.5 hours**, plus the review rounds |

## 2. Where I stop for the owner's approval, in order

1. **Now:** this plan, with:
   - migration 0012 (appendix A);
   - the testing budget (section 7);
   - the caps' history shown on the Papers screen, not on /assumptions (finding 8);
   - the helper interpreter as a link in the image (section 6);
   - **who sees what:** re-reads, their comparisons and uploads are seen by signed-in visitors only. Signed-out
     visitors see the two examples exactly as loaded;
   - **what the total cap counts:** every live reading's model calls, ever, at cost (or at their largest possible cost
     while unfinished). Raising the setting makes more available; nothing resets it.
2. **Stop 2 (step 2):** the replay report. I also ask one question: the Figure Reader's input as the frozen code sends
   it (the crop and the first 500 characters of page 1, no caption) against CLAUDE.md rule 2's "with its caption".
   - **Option a:** keep it as frozen and reword rule 2 to match.
   - **Option b:** leave it for a reader version 3.
   - Either way, the role is written for what the frozen code sends.
3. **Stop 3 (step 6):** safeguard 1, the spending path. The description, the tests, and the code as text to paste to
   the second model. Its review comes back before step 9 spends anything. With it, a draft amendment to CLAUDE.md rule
   12 for your approval: the site's readings are recorded in `model_call` under the per-paper limit, the per-visit
   cap and the total, besides the $50 a month.
4. **Stop 4 (step 7):** safeguard 2, the access roles. The same, before step 9.
5. **Stop 5 (step 8):** the change to `tests/test_skeleton.py` (pymupdf allowed in the runtime lock; Docling and torch
   still refused). The exact diff is shown before it is committed.
6. **Stop 6 (step 9):** the owner's go before the first paid read, then the cost report. The owner then chooses the
   live values for the three caps (section 10, step L2).
7. **Stop 7 (step 13):** the rehearsal record.
8. **Stop 8 (step 14):** the packet and the second model's review, then the go for the push and the pull request.
9. **After the pull request's checks are green:** the owner merges with "Create a merge commit".
10. **After the deploy:** the owner's live steps (section 10).
11. **The public copy:** prepared after the live steps; the push is the owner's.

## 3. The first preview: the owner watches a re-read run

**Preview 1 comes after step 4, about 34 hours in,** and no paid call is needed for it.
- **How it runs:**
  - the site runs in the Codespace, on a scratch database holding both examples, at the Codespace's forwarded address
    (only the owner's GitHub sign-in opens it);
  - the worker runs beside it;
  - the model provider is the local stand-in the tests already use (`tests/stub_provider.py`), extended to answer
    each kind of request with fixed practice answers.
- **What the owner sees:** the owner presses "Re-read" on a paper and watches the Reading screen move through the five
  stages. Each step is driven by the worker's real events, figure by figure.
- **What is real:** the stages, the events, the records pipeline, the Stop button and the screen.
- **What is not:** the values, which are practice values. The screen says so in a line chosen by code because the
  provider is the stand-in, so it can never appear on the live site.

**Preview 2, after the safeguards are approved:** the first real re-read, paid for from the testing
budget, at the same address, about 62 hours in. The owner can watch it live.

**The same address is kept up to date** after steps 5, 10 and 11.

## 4. The Reading screen: progress from real events

**The five stages, in the frozen runner's order:**
1. First reading of text and tables.
2. Second, independent reading, and the combining of the two.
3. Formulas and assumed constants: Stage A's formula pass.
4. Reading the figures: locating them, then each figure.
5. Combining the readings and labelling every value.

The mock-up puts figures third and formulas fourth. The frozen order is formulas, then figures. The screen follows the
frozen order, because decision B keeps the reader exactly as it is.

**Where progress comes from:**
- **The events:** the worker writes an event (the `reading_event` table, appendix A) at each real step:
  - a stage starts or ends;
  - each model request is reserved, sent and finished, with its role and its cost;
  - the figures are located (how many);
  - each figure is finished.
- **The site's own code writes them, never the frozen code.**
  - Stage events are written by the runner between the frozen calls.
  - Request events are written by the site's client around each request.
  - Figure events come from the frozen figure pass's own per-figure saves, which it already writes one figure at a
    time.
- **Each event holds only counts, stage numbers, figure identifiers and amounts.** It never holds a value, a quote or
  any text from the paper.

**How the screen gets them:**
- **Polling:** the screen asks for new events every 5 seconds, through the site's existing small polling script
  (`web/static/poll.js`, the run page's live state panel), and shows them as they arrive.
- **"Spending on this paper":** read from the `model_call` rows each time, never kept as a running number.

**No timers:**
- **Nothing moves on the screen** unless an event or a model call row has changed.
- **"About N minutes left":** the mock-up shows it, but it would be a guess. Merge 2 shows the time since the reading
  started and the current stage instead. After the live steps, an estimate could be made from measured times on
  Render, if the owner wants it.

## 5. The two safeguard changes

Each goes to the second model on its own, with the relevant code pasted as text in the message (not as attached files,
which the reviewer never received in merge 1). Each review comes back before any paid call in step 9.

### 5.1 Safeguard 2: what the reader and the figure reader may see (the access roles)

**What changes:**
- **Two new roles in `hypocurate/access/allowlist.py`:** `reader` and `figure_reader`, each at a new stage, `reading`,
  and each with its allowed fields.
  - **`reader`:** the paper's PDF; the profile's field definitions and reading instructions
    (`spall_strength_v2.reading.md`); the formula library's names. Nothing else.
  - **`figure_reader`:** one figure crop that the site's code cut from that paper, and the text the frozen code sends
    beside it (the first 500 characters of page 1; see stop 2).
- **Neither role is ever given:**
  - the claim or its direction;
  - the plan;
  - the stored records or any other paper's values;
  - the re-read's comparison;
  - who asked for the reading.
- **The binding:** the trusted dispatcher gets a new function, `bind_reading(engine, reading_job_id, role)`. It checks
  the job is running and the role is one of the two, writes the audit row, and returns the access object.
- **What the client sends with:** the site's client sends only through that access object. A request with no binding,
  or for another job, raises `AccessDenied` and is written to the audit log.
- **Rule 14 holds:**
  - the model gets the PDF bytes and images, never a path;
  - the formula tool takes names and numbers;
  - the figure tool takes figure identifiers.

**How it is tested** (tests first; mutation checks on each):
- **The complete input:** a stand-in provider records every request a practice reading sends. The test checks that
  the union of all of them is exactly the allowed fields. It takes the text blocks, the PDF block, the image blocks,
  the tool definitions and the system prompt, and accounts for each.
- **Planted values:** the test places marker strings in places the reader must never see:
  - the spall project's claim;
  - its plan;
  - another paper's stored values;
  - a stored value of the paper being re-read;
  - the visitor's name.

  It then checks that no marker appears in any outbound request, for a re-read and for an upload.
- **Refusals:**
  - an unbound request;
  - a request after the job ended;
  - a request for another job;
  - a role other than the two.

  Each is refused, with an audit row.
- **The roles are named once:** the existing test of the owner's role table
  (`tests/test_access_layer.py::test_the_allow_list_matches_the_owners_table`) gains the two roles. This is a change
  to a safeguard test, shown in the stop.

**When it goes for review:** at stop 4, after step 7.

### 5.2 Safeguard 1: the spending path

**What changes:**
- **Every model request of a live reading is one `model_call` row,** written before the request and finished exactly
  once (the existing rule).
  - The row carries the new column `reading_job_id` and the role `reader` or `figure_reader`.
  - Migration 0012 lets a reading's call exist without a run or an agent invocation, but only while its job is
    running and no stop has been asked for (appendix A).
- **Before each request, in one transaction, under the month lock the site already uses, code reserves the request's
  largest possible cost** (`prices.max_cost`: the counted input plus the request's `max_tokens`). It refuses the
  request if any of these would be passed:
  - **the per-paper limit:** the job's calls so far (each at its cost, or its largest possible cost while unfinished)
    plus this request, against the limit stored on the job when it was queued (`reading_job.per_paper_limit_usd`);
  - **the total:** every live reading's calls, ever, plus this request, against the total cap;
  - **the month:** the site's existing $50 a month, which now counts readings too.
- **A refusal:**
  - writes an audit row;
  - ends the reading as "stopped" with the cap's name;
  - keeps every finished stage's events, and the calls already made.

  "Stops by itself" therefore means: the next request that would pass the limit is never sent.
- **The caps' values:**
  - **Where they are read:** three settings, `HYPOCURATE_CAP_PER_PAPER_USD`, `HYPOCURATE_CAP_PER_VISIT` and
    `HYPOCURATE_CAP_TOTAL_USD`, read at start-up by both services. Their defaults ($3, 3, $15) are module constants
    entered in the register.
  - **How changes are recorded:** at start-up each service compares the values with the last ones it recorded, and
    stores any change with its date (`cap_value_seen`, appendix A).
  - **Who enforces what:** the worker enforces the per-paper limit and the total. The web service enforces the
    per-visit cap and turns the buttons off.
- **Per visit:** a visit is one sign-in. A random visit identifier is kept in the signed session cookie, and only its
  hash is stored on the job. Starting a new visit is as easy as signing in again, so the per-visit cap is a courtesy
  limit; the total is the real bound.
- **Stop:**
  - **The button:** "Stop this reading" records the request on the job (`stop_requested_at`).
  - **In the database:** from then on, the insert trigger refuses any new call for that job.
  - **In the worker:** it checks before each request and ends the reading as "stopped by a visitor".
  - **A request already sent:** it finishes, and is counted.
- **A reading's cost** is the sum over its `model_call` rows, computed each time it is shown. Nothing stores it a
  second time (the `reading` table's check from 0011 already refuses a cost on a live reading).
- **The Stage A ledger and its $150** are untouched. Site readings never write to it.

**One consequence to know before setting the per-paper limit:**
- **The size of a reservation:** each text reading reserves its largest possible cost: 128,000 output tokens at the
  Sonnet price, about $1.39 per request. The actual cost is usually $0.25 to $0.75.
- **What that means:** a limit only a little above a paper's real cost can stop a reading because of a reservation,
  before the money is spent.
- **Where it is measured:** the rehearsal reports, for each paper, the highest total that was reserved at any moment
  as well as the real cost, so the limit can be set from both.

**How it is tested** (tests first; mutation checks on each):
- **The per-paper limit:** the request that would pass it is never sent. The stand-in provider records no request
  after the refusal, and the reading ends "stopped: per-paper limit". This is checked at an exact boundary: a request
  that fits exactly is sent, and one cent more is refused.
- **The total and the month:** each refuses in the same way, counting unfinished calls at their largest possible
  cost.
- **Stop:** after a stop request, no new call is inserted. The database refuses it even if the worker tried, which a
  test does directly.
- **A worker killed mid-request:** the open call becomes "interrupted" and counts at its largest possible cost. The
  reading ends "failed: the worker restarted", and its cost still counts toward the total.
- **Changed caps:** each change is recorded once, by each service. A setting that is not a number, or not above
  zero, stops the service at start-up with a clear message, rather than running uncapped.
- **The same requests:** the request bodies the site's client sends equal those the frozen `client.py` would send for
  the same reading (compared on the stand-in), apart from the provider's address.
- **The proof of the effect, not the setting:** in step 9, one paid reading is run with a per-paper limit of $0.80. It
  must stop at the request that would pass $0.80, and its recorded cost must stay below $0.80.

**When it goes for review:** at stop 3, after step 6.

### 5.3 The exception for deleting an upload (part of the migration, shown here because it touches append-only rows)

**What it allows:** the database allows a delete of rows in `project_paper`, `reading`, `reader_record`,
`reader_value` and `uploaded_pdf` only when their project:
- is an uploaded paper; and
- has a removal row in `upload_removal`.

**What it never allows:**
- an update;
- a truncate;
- deleting an example's rows;
- deleting the project row (the stub);
- deleting spending records or events.

**When a removal is refused:** while the upload is being read.

**What the delete action does,** in one transaction:
1. it writes the removal row (when, and by whom);
2. it deletes the PDF and the records;
3. it leaves the project row as the stub ("removed on … by …");
4. it keeps the model calls and the reading's events.

**How it is tested:**
- a delete of each table's rows without a removal row is refused;
- an example's rows stay refused even with a removal row (the removal row itself is refused for an example);
- an update stays refused;
- after a removal, the stub and the spending remain.

## 6. How the reader runs on Render

**What goes into the image:**
- **`pymupdf` and `Pillow`:** in the runtime lock, pinned with hashes like every other package.
- **The `anthropic` SDK:** moved from the development lock to the runtime lock. The worker uses it; the web service
  never imports it, and the existing web isolation test gains it.
- **Not added:** Docling, torch and torchvision stay out, and `tests/test_skeleton.py` keeps refusing them. Only
  pymupdf leaves its `PARSE_PACKAGES` list. That is the test change for stop 5.
- **pymupdf's licence:** AGPL. The public copy publishes the code, which I believe meets it (UNVERIFIED; not legal
  advice). The packet says so.

**The helper interpreter (finding 4).**
- **The problem:** the frozen figure code starts a helper Python at `/tmp/hc-parse/venv/bin/python`, and that path is
  fixed in a frozen file.
- **Proposal:** the image makes that path a link to the image's own Python, which has pymupdf and Pillow. No frozen
  file changes, and the frozen code runs exactly as it does in the Codespace.
- **The alternative:** setting the module's path from the site's runner at run time. It is less visible, and it
  changes what a frozen module holds while it runs.
- **Recommendation:** the link, created in the Dockerfile, with a test that the image's helper path exists and can
  import pymupdf.

**The provider key:**
- **What the worker needs:** `ANTHROPIC_API_KEY`.
- **What is likely:** the worker probably already has one in the Render dashboard, since it made the live model calls
  of October through litellm. It is not in `render.yaml`, and `tests/test_skeleton.py` checks that `render.yaml`
  gives the worker only `HYPOCURATE_ENV` and `DATABASE_URL`.
- **What the owner does:** confirms the key's name is there (live step L1), never showing its value. `render.yaml` is
  not changed.

**Is the worker's 2 GB and 1 CPU enough?**
- **Unknown until tried.** The heaviest parts are the 300 dpi crops held as arrays of decimal numbers (about 200 MB
  for one large crop), pixel work with scipy, and one helper process per crop.
- **Where it is tried:** step 8 runs a practice reading inside the built image, with Docker limiting it to 2 GB and 1
  CPU, and records the peak memory. Step 9's paid reads run the same way.
- **What would change the plan:** if the peak comes near 2 GB, I stop and bring the numbers to the owner. Render's next
  plan up costs more, and that is the owner's decision.

**How long a read takes there:**
- **The estimate:** model time is about 5 to 15 minutes per paper; Paper 13 is the longest at about 15 minutes. The
  pixel work on one CPU adds to that.
- **Where it is measured:** step 9, under the same limits, gives the first real times. Render's own time is known only
  at the first live re-read (live step L6).
- **The time limit:** a reading is stopped as "failed: took too long" after 45 minutes. This value is a module
  constant entered in the register, and step 9 checks it against the measured times.

**One reading at a time:**
- **How the worker shares its time:** it takes the oldest waiting item, a run or a reading, one at a time.
- **What the visitor sees:** a reading that waits shows its place in the queue.
- **The consequence:** a query run waits behind a reading of up to 15 minutes. The Help page says so.

**If the worker restarts mid-read** (a deploy, a crash, or a change of settings in Render, which restarts the
services):
- **No resume:** a reading is not resumed.
- **Taking over:** after 120 seconds without a heartbeat, the next worker takes over the job and ends it as "failed:
  the worker restarted".
- **The money:**
  - the open call becomes "interrupted", counted at its largest possible cost;
  - the finished calls keep their cost;
  - all of it counts toward the total.
- **The visit:** the reading does not count against the visitor's three, and the visitor can start again.
- **Why no resume:** resuming would mean saving the frozen code's half-finished state, which the frozen functions keep
  in memory only.
- **The live steps:** they include "check that no reading is running" before any deploy or change of settings.

**What is unknown until tried, and where each is tried:**

| Unknown | Where it is tried |
|---|---|
| Peak memory, and time on 1 CPU | Step 8 (practice reading, limited container); step 9 (paid reads, same limits) |
| The helper interpreter inside the image | Step 8 |
| Fonts and rendering of the 30 PDFs inside the slim image | Step 8 (all 30 rendered to page images, no model call) |
| Time on Render's own machine | Live step L6, the first live re-read |
| Whether Render keeps dashboard-only settings through a Blueprint sync | Read in Render's documentation before step 11; proven at live step L4 by the site's own record of the caps after the deploy |

## 7. The testing budget, line by line (for approval with the plan)

Every paid read runs through the site's own path: the site's client, `model_call` rows and the caps. A reading of one
of the 30 papers is always a re-read on the spall example; a paper is uploaded only in the lines marked "upload".

| # | What | Paper | Database | Purpose | Estimate |
|---|---|---|---|---|---|
| 1 | Fresh re-read | Paper 8 | scratch `hc_m2_rehearsal` | The first paid read: the cheapest paper (held-out $0.44 with traces reused); proves the path end to end; Preview 2 | $0.70 |
| 2 | Fresh re-read | Paper 13 | same | The highest cost expected (14 trace figures; stored cost $3.01, as the spall example's Reading screen shows it); the per-paper limit raised to $6 for this line only, so its full cost is measured | $3.00 |
| 3 | Fresh re-read | Paper 29 | same | The most figures (22 plots, 2 traces) | $2.30 |
| 4 | Fresh re-read | Paper 24 | same | A long text reading (228 seconds), and the unconverted km/s value (item 23) shown as stored | $1.60 |
| 5 | Fresh re-read | Paper 1 | same | A typical paper | $1.60 |
| 6 | Fresh re-read | Paper 22 | same | A typical paper, and a second reading of the mock-up's example | $1.60 |
| 7 | Re-read stopped by the per-paper limit | Paper 15 | same | The limit set to $0.80; it must stop at the request that would pass it (proof of the effect, section 5.2) | $0.80 |
| 8 | Re-read stopped by hand | Paper 12 | same | "Stop this reading" pressed during stage 2; no request after it | $0.60 |
| 9 | Upload | Paper 28's PDF, uploaded as a new file | same | The upload path end to end, with a known answer (its stored reading) | $1.50 |
| 10 | Re-read, rehearsal | Paper 8 | scratch built like the live one (step 13) | The merge as deployed, on a database built like the live one | $0.70 |
| 11 | Upload, rehearsal | Paper 28's PDF | same | The same, for the upload, then deleted | $1.50 |
| 12 | Live re-read (owner, live step L6) | Paper 8 | live | The first live reading, on Render's own machine | $0.70 |
| 13 | Live upload (owner, live step L7) | the owner's choice | live | The upload on the live site, then deleted | $1.50 |
| | **Planned** | | | | **about $18.10** |
| | **Margin** (a repeated read if a line fails for a reason other than the code under test) | | | | **$4.90** |
| | **Proposed hard stop** | | | | **$23** |

**How it is kept to:**
- **Lines 1 to 11:** they run against scratch databases, so the site's caps there count only those calls.
- **The tally:** I keep a running tally in `~/hc-work/stage-b/m2_budget.jsonl`, one line per paid reading, with its
  `model_call` total. Before each line I check that the tally plus that line's estimate stays within $23.
- **Lines 12 and 13** count on the live site's own caps and its $50 month. They are the owner's.
- **Each paid line is run only after the owner's go at stop 6;** lines 10 to 13 come after the later stops.
- **If a line costs more than 1.5 times its estimate,** I stop and report before the next.
- **The Stage A ledger is not used.** About $36 is left on it, unspent.

**What the rehearsal reports** (lines 1 to 6):
- for each paper:
  - the real cost;
  - the highest amount reserved at any moment;
  - the time;
  - the peak memory;
  - the number of requests by role;
- the highest and the typical cost;
- how many re-reads $15 covers at the typical cost and at the highest;
- a recommended per-paper limit, which must cover the highest amount reserved, not just the real cost.

## 8. The Stage B list: what merge 2 carries

| Item | Carried? | Why |
|---|---|---|
| 4: the error reason on a failed provider call | **Yes** (about 3 hours, in step 12) | Merge 2 is the first time the site calls the provider for visitors, so a reading that fails must say why. Migration 0012 adds the column to `model_call` (appendix A); it holds the HTTP status, the provider's error type and at most 200 characters of its message, with the planted-value test the owner set in October. |
| 7: cost per paper across all its readings | **No**, by design | The decided per-paper limit is per reading. Repeated re-reads of one paper are bounded by the per-visit cap and the total. |
| 15: a hard stop at the approved amount | **Yes** | The per-paper limit, reserved before each request (section 5.2), is exactly this, for the site's readings. |
| 28: Home answers 500 on a database never migrated | **Yes** (about 1 hour, in step 12) | Small. Home shows "the database is not ready" with status 503, tested on a database below 0011. It cannot happen on Render, but it makes CI's smoke step and local starts honest. |
| 16, 21 to 26: reader fixes | **No** | Decision B. The new item (section 9) collects them for a later reader version. |
| 27: pooled connections at the suite's end | **No** | Deferred by the owner (section 11). |
| 1, 2, 3, 5, 6, 8, 9, 12, 13, 17, 18 | **No** | 8 (the pipeline view) is met by the Reading screen and needs nothing more. The others belong to the pilot, to merge 3, or are practices already followed. |

## 9. The new Stage B list item (added on this branch)

Added to `docs/sprint2/post_pilot_list.md` as item 29:
> **Revisit the reader fixes after merge 2 (items 16, 21, 22, 23, 24, 25, 26),** as the next merge or a reader version
> 3 with its own freeze and held-out check (owner, 2026-11-30). Items 19 and 20 are already inside version 2: two
> readings combined (19), and version 2's own number parser (20).

## 10. The owner's live steps at the end (written the way merge 1's section 6 was)

Each step names what to look at, and what to do if it is not so. Nothing here is done by me on the live site.

- **L1 (before the merge): the provider key on the worker.**
  1. In Render, open the worker service, then Environment.
  2. Check that a variable named `ANTHROPIC_API_KEY` exists. Do not reveal its value.
  - **If it is missing:** add it with your own key, on the worker only.
  - **If you are not sure the key still works:** that is found at step L6, at a cost of nothing if it fails (a failed
    request is recorded with its reason, item 4).
- **L2 (before the merge): the three caps.**
  1. In Render, open the web service, then Environment, and add `HYPOCURATE_CAP_PER_PAPER_USD`,
     `HYPOCURATE_CAP_PER_VISIT` and `HYPOCURATE_CAP_TOTAL_USD` at the values you chose.
  2. Do the same on the worker service.
  - Corrected 2026-12-03 (owner): the caps are variables set directly on each service, not an environment group
    `hypocurate-caps` as first written here. Render's documentation says a Blueprint sync keeps variables set on a
    service, and does not say whether it keeps a group linked. The values are in the merge 2 packet, L2.
  - Do this before the merge: today's code does not read these settings, so the restart they cause changes nothing.
    It also means no reading is running when they are set.
- **L3: the merge.**
  1. Merge the pull request with "Create a merge commit".
  2. Wait for both GitHub checks and for both services to deploy.
  3. Check that `/health` shows the merge commit's version and schema `0012`, at head.
- **L4: the caps as the site recorded them.**
  1. Sign in, then open the spall example's Papers screen.
  2. Check that the caps card shows your three values, and that its history shows one first-seen line for each, from
     the web service and from the worker.
  - **If a value shows the default** ($3, 3 or $15) where you set another: the setting did not reach that service.
    Stop here; nothing has been spent.
- **L5: the reader on the site is the frozen one.**
  - Check that the Reading screen's footer shows "reader version 2, `d0bbac372ec5…`".
  - The worker refuses to read if it differs, so a mismatch shows as a reading that will not start, with that reason.
- **L6: one live re-read (budget line 12).**
  1. Re-read Paper 8.
  2. Watch the five stages.
  3. At the end, check:
     - the comparison (values in the new reading and the stored one; how many agree within 2%; those that differ,
       side by side);
     - the cost from its model calls, under the per-paper limit;
     - the total spent, which now shows this reading.
  - Note the time it took: Render's own time.
  - **If the reading fails:** its reason is on the Reading screen (item 4). Nothing else is changed.
- **L7: one live upload (budget line 13).**
  1. Upload a PDF of your choice.
  2. Watch it read, open its Records and export the CSV.
  3. Delete it with its one confirmation.
  4. Check that the stub remains and that the spending still shows the calls.
- **L8: signed out.**
  1. Sign out.
  2. Check that both examples still open, and that neither the re-read nor the upload is visible.
  3. Check that `/projects` lists only the two examples.
- **L9: what is left.** Note the total left after L6 and L7, shown on the caps card.

## 11. Deferred, and staying deferred unless they block

- **Caching of open pages.**
- **Opening the grain-size workbook.**
- **Item 27** (pooled connections at the suite's end).
- **Show figure crops to signed-out visitors** (needs a size limit and a cache). Added by the owner on 2026-12-01; the
  owner decides on this, caching of open pages and the grain-size workbook together after merge 2.

If any of these blocks a step, I stop and say so before doing anything about it.

## 12. Housekeeping

- **Packet section 15** (local commit `4ba8bd6` on `stage-b-after-load`) is brought onto the build branch at step 0 and
  goes to main with this merge.
- **Disk:** before every image build, free disk is checked (at least 4 GB, or the build waits). No image is built
  while a suite runs (owner, 2026-11-30). Superseded images and scratch databases are cleared as soon as their proof is
  recorded in the packet, so the merge never runs low.
- **The rollback after this merge:** it is made again on the new main, with the same proofs as before (the trees, the
  whole suite, the image, the loaded-database check).
- **What a rollback of merge 2 looks like on top of merge 1:**
  - **Corrected 2026-12-03** (step 13 rehearsal): this paragraph first said merge 1's screens read only imported
    readings and example projects. The rehearsal showed they did not, so the rollback is patched (below). The
    second model approved the patch at round 2 on `d7988c1`, for the rehearsed scope.
  - **The code:** a commit that reverts merge 2's code and keeps migration 0012, its models and their tests, the way
    merge 1's rollback keeps 0011. It also carries these changes, which merge 1 needs on a database at 0012:
    - **The kind filters:** two named settings in `hypocurate/projects/view.py`, `SHOWN_PROJECT_KINDS = ("example",)`
      and `SHOWN_READING_KINDS = ("imported",)`, applied to every query of merge 1's that merge 2's rows could reach:
      of its 18 application reads of the project tables, 13 were changed and five were retained (step 13 review,
      section 3, round 2). The command-line `status` and `check-files` hide a slug whole, as the website
      does (`HIDDEN_SLUGS`), and the loader refuses a bundle whose slug holds a project of another kind. Merge 1
      itself did not filter by kind; the step 13 rehearsal showed its pages counting a re-read into the spall example and listing an upload.
    - **Two test helpers** that build on a database at 0012: merge 2's version of `tests/test_web_projects.py`, and
      the constraint lines of `make_kind` in `tests/test_web_open_pages.py`.
    - **Four signed-in test lines** in `tests/test_web_open_pages.py`, changed by the owner's decision of 2026-12-02:
      after a rollback, a signed-in visitor sees nothing of a project of another kind.
    - **The new test** `tests/test_rollback_m2_kinds.py`.

    The deployed code is then merge 1's, with these filters, on a database at 0012.
  - **What stays in place, unused:** re-reads, uploads (kept and deleted), events, spending rows and cap records.
    Nothing in them is shown:
    - **Signed out:** every page is byte for byte merge 1's on the same data without merge 2's rows.
    - **Signed in:** the same, except the month's spending line, which still counts the readings' calls, as the
      monthly cap does. An upload is not listed, and its addresses answer "no project".
    - **Re-runs and exports:** both examples' re-runs, and their CSVs, use the imported readings only.
  - **The checks** (step 13, stage `rollback2`, 17 of 17 passed). On a copy of the rehearsal database after its paid
    re-read and upload, plus a stopped re-read, the deleted upload and a kept upload:
    - **The reference:** merge 1's own image on a copy with merge 2's rows taken out.
    - **Signed-out and signed-in pages:** compared byte for byte with the reference.
    - **Uploads:** every address checked.
    - **Rows:** every table hashed before and after reading every page.
    - **Re-runs and files:** both examples' re-runs, and `check-files`.
    - **Scope:** the rehearsal ran on the image of `d66bdf2`. Round 2's changes (the command-line tools and the
      loader's refusal) are covered by the whole suite. The rollback is made again on the real main after the merge,
      with every check repeated on its own image, before it is called ready (merge 2 packet, owner's step L10).
  - **Not a downgrade:** 0012's downgrade refuses once a live reading, an upload or a cap record exists.
- **Every value that names live data is read from the live system before it is used,** never carried from a
  rehearsal. Examples:
  - the spall project and its 30 papers are found by slug and label, never by row number;
  - the caps come from the running services;
  - the frozen fingerprint is computed from the deployed files.
- **A proof is of the effect, not of a health check.** Examples:
  - the limit proven by a reading that stops at it;
  - the caps proven by the site's own record of them;
  - the upload's delete proven by the rows being gone and the stub present;
  - the reader proven by its fingerprint and by a real reading.

## Appendix A. Migration 0012, full text (for approval)

### A.1 What it does, in plain words

- **New tables:**
  - **`reading_job`:** one row per live reading, updated as it moves, never deleted.
  - **`reading_event`:** its progress events, append-only.
  - **`uploaded_pdf`:** an upload's PDF, at most 50 MB.
  - **`upload_removal`:** the stub's record of a delete.
  - **`cap_value_seen`:** each cap value the services saw, with the date.
- **Changed tables:**
  - **`project`:** a new kind, `uploaded_paper`, with no bundle, claim, run or plan.
  - **`project_paper`:** a third source for a paper, `uploaded_pdf_id`.
  - **`reading`:** two new kinds, `re_read` and `first_read`, each tied to its job.
  - **`model_call`:**
    - the column `reading_job_id`;
    - the roles `reader` and `figure_reader`;
    - the column `error_detail` (item 4);
    - a call belongs to an agent invocation or to a reading job, exactly one of the two.
- **Replaced function:** `hc_model_call_insert`. It gains one branch for a reading's call; the other branches are
  0010's text unchanged. The downgrade restores 0010's text, copied in full, and a test checks the copy.
- **The delete exception:** described in section 5.3.
- **Works with merge 1's code:**
  - merge 1 never reads or writes the new tables or columns;
  - its screens read only imported readings of example projects;
  - the Sprint 1 reference dumps read `record` and `run`, which are untouched.
- **The downgrade:**
  1. it locks every table it changes;
  2. it refuses while anything 0012 added holds data;
  3. it then restores 0011's schema exactly.

### A.2 The text

```python
"""Stage B merge 2: live readings, uploads, the caps' record, and model_call's link to a reading (owner, 2026-11-30).

Merge 2 only. A live reading is a reading_job (updated as it moves, never deleted) with its events (append-only); a
finished live reading is a `reading` row of kind re_read or first_read tied to its job. An upload is a project of kind
uploaded_paper holding one uploaded_pdf. A reading's model calls carry reading_job_id and need no run or invocation,
only a running job with no stop asked. Deleting an upload is the one exception to append-only, allowed only for the
rows of an uploaded paper with an upload_removal row; the project row stays as the stub. Item 4: model_call gains
error_detail.

Works with merge 1's code: it never reads or writes what this migration adds. Replaces hc_model_call_insert (0010's
text kept below for the downgrade; a test checks the copy). The downgrade refuses while anything 0012 added holds data.

Revision ID: 0012
Revises: 0011
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0012'
down_revision = '0011'
branch_labels = None
depends_on = None

# Copied here so the migration does not change when the code does (tests check they equal the code's lists).
ROLES_0010 = ("planner", "curator", "critic", "analyst", "commentator", "extractor", "reconciler")
READER_ROLES = ("reader", "figure_reader")
ROLES = ROLES_0010 + READER_ROLES
PROJECT_KINDS_0011 = ("example",)
PROJECT_KINDS = ("example", "uploaded_paper")
READING_KINDS_0011 = ("imported",)
LIVE_READING_KINDS = ("re_read", "first_read")
READING_KINDS = READING_KINDS_0011 + LIVE_READING_KINDS
JOB_STATUSES = ("queued", "running", "finished", "stopped", "failed")
END_REASONS = {"finished": ("finished",),
               "stopped": ("visitor", "per_paper_limit", "total_cap", "month_cap"),
               "failed": ("worker_restarted", "timeout", "error", "fingerprint_mismatch")}
EVENT_KINDS = ("queued", "claimed", "stage_started", "stage_finished", "request_reserved", "request_finished",
               "request_refused", "figures_located", "figure_finished", "stop_requested", "ended")
CAP_NAMES = ("per_paper_usd", "per_visit", "total_usd")
SERVICES = ("web", "worker")
DOCUMENT_MAX_BYTES = 50 * 1024 * 1024        # the document table's limit (0010), kept for uploads
NAME_MAX = 200
TEXT_MAX = 2000
ERROR_DETAIL_MAX = 200                       # item 4: at most 200 characters of the provider's message
SHA256 = "~ '^[0-9a-f]{64}$'"
NAME_RX = "~ '^[a-z][a-z0-9_]{1,62}$'"
NEW_TABLES = ["reading_job", "reading_event", "uploaded_pdf", "upload_removal", "cap_value_seen"]
NEW_APPEND_ONLY = ["reading_event", "upload_removal", "cap_value_seen"]
UPLOAD_ROW_TABLES = ["project_paper", "reading", "reader_record", "reader_value", "uploaded_pdf"]
UPLOAD_ROW_TABLES_0011 = ["project_paper", "reading", "reader_record", "reader_value"]


def ck(name: str) -> str:
    return op.f(name)


def _in(column: str, values) -> str:
    return f"{column} IN (" + ", ".join(f"'{v}'" for v in values) + ")"


def _named(column: str, nullable: bool = False, most: int = NAME_MAX) -> str:
    rule = f"({column} = btrim({column}) AND length({column}) BETWEEN 1 AND {most})"
    return f"{column} IS NULL OR {rule}" if nullable else rule


# --- hc_model_call_insert: 0010's text (restored by the downgrade), and 0012's -------------------------------------

MODEL_CALL_INSERT_0010 = """
    CREATE OR REPLACE FUNCTION hc_model_call_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE s text := coalesce(hc_lock_run(NEW.run_id), '');
            inv agent_invocation;
    BEGIN
        IF NEW.invocation_id IS NOT NULL THEN
            SELECT * INTO inv FROM agent_invocation WHERE id = NEW.invocation_id;
        END IF;
        IF inv.scope = 'registration' OR inv.scope = 'document' THEN
            -- 0010: a document invocation's call, like a registration invocation's, belongs to no run.
            IF NEW.run_id IS NOT NULL OR NEW.stage_result_id IS NOT NULL OR NEW.role IS DISTINCT FROM inv.role THEN
                PERFORM hc_reject('a call of a registration invocation belongs to no run and has the invocation''s role');
            END IF;
        ELSE
            IF NOT (s = 'running' OR s = 'completed' AND NEW.role = 'commentator'
                    AND (SELECT stage FROM stage_result WHERE id = NEW.stage_result_id) = 'commentator') THEN
                PERFORM hc_reject('a model call is made while the run is running; after completion only the commentator''s');
            END IF;
            IF inv.id IS NOT NULL AND (NEW.run_id IS DISTINCT FROM inv.run_id
                    OR NEW.stage_result_id IS DISTINCT FROM inv.stage_result_id OR NEW.role IS DISTINCT FROM inv.role) THEN
                PERFORM hc_reject('a model call has its invocation''s run, stage and role');
            END IF;
        END IF;
        IF NEW.status <> 'started' THEN
            PERFORM hc_reject('a model call is recorded before the request, as started');
        END IF;
        IF NEW.started_at IS DISTINCT FROM now() THEN
            PERFORM hc_reject('started_at is set by the database');
        END IF;
        RETURN NEW;
    END $$
    """

MODEL_CALL_INSERT_0012 = """
    CREATE OR REPLACE FUNCTION hc_model_call_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE s text := coalesce(hc_lock_run(NEW.run_id), '');
            inv agent_invocation;
            job reading_job;
    BEGIN
        IF NEW.reading_job_id IS NOT NULL THEN
            -- 0012: a live reading's call belongs to no run and no invocation; its job is running, with no stop asked.
            -- The row lock orders this call after any stop request or end of the same job.
            SELECT * INTO job FROM reading_job WHERE id = NEW.reading_job_id FOR UPDATE;
            IF NEW.run_id IS NOT NULL OR NEW.stage_result_id IS NOT NULL OR NEW.invocation_id IS NOT NULL
                    OR NEW.role NOT IN ('reader', 'figure_reader') THEN
                PERFORM hc_reject('a reading''s call belongs to no run or invocation and has a reader role');
            END IF;
            IF job.status IS DISTINCT FROM 'running' OR job.stop_requested_at IS NOT NULL THEN
                PERFORM hc_reject('a reading''s call is made only while its job is running and no stop was asked');
            END IF;
        ELSE
            IF NEW.invocation_id IS NOT NULL THEN
                SELECT * INTO inv FROM agent_invocation WHERE id = NEW.invocation_id;
            END IF;
            IF inv.scope = 'registration' OR inv.scope = 'document' THEN
                -- 0010: a document invocation's call, like a registration invocation's, belongs to no run.
                IF NEW.run_id IS NOT NULL OR NEW.stage_result_id IS NOT NULL OR NEW.role IS DISTINCT FROM inv.role THEN
                    PERFORM hc_reject('a call of a registration invocation belongs to no run and has the invocation''s role');
                END IF;
            ELSE
                IF NOT (s = 'running' OR s = 'completed' AND NEW.role = 'commentator'
                        AND (SELECT stage FROM stage_result WHERE id = NEW.stage_result_id) = 'commentator') THEN
                    PERFORM hc_reject('a model call is made while the run is running; after completion only the commentator''s');
                END IF;
                IF inv.id IS NOT NULL AND (NEW.run_id IS DISTINCT FROM inv.run_id
                        OR NEW.stage_result_id IS DISTINCT FROM inv.stage_result_id OR NEW.role IS DISTINCT FROM inv.role) THEN
                    PERFORM hc_reject('a model call has its invocation''s run, stage and role');
                END IF;
            END IF;
        END IF;
        IF NEW.status <> 'started' THEN
            PERFORM hc_reject('a model call is recorded before the request, as started');
        END IF;
        IF NEW.started_at IS DISTINCT FROM now() THEN
            PERFORM hc_reject('started_at is set by the database');
        END IF;
        RETURN NEW;
    END $$
    """

# --- 0012's own functions -----------------------------------------------------------------------------------------

FUNCTIONS = [
    # A job's fixed facts never change; its status moves only forward; an ended job never changes again.
    """
    CREATE FUNCTION hc_reading_job_update() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF (NEW.id, NEW.project_id, NEW.paper_position, NEW.pdf_sha256, NEW.kind, NEW.profile,
            NEW.reader_fingerprint, NEW.per_paper_limit_usd, NEW.visit_sha256, NEW.requested_by, NEW.requested_at)
           IS DISTINCT FROM
           (OLD.id, OLD.project_id, OLD.paper_position, OLD.pdf_sha256, OLD.kind, OLD.profile,
            OLD.reader_fingerprint, OLD.per_paper_limit_usd, OLD.visit_sha256, OLD.requested_by, OLD.requested_at) THEN
            PERFORM hc_reject('a reading job''s request is fixed when it is queued');
        END IF;
        IF OLD.status IN ('finished', 'stopped', 'failed') THEN
            PERFORM hc_reject('an ended reading job never changes');
        END IF;
        IF NOT ((OLD.status = NEW.status)
                OR (OLD.status = 'queued' AND NEW.status IN ('running', 'stopped'))
                OR (OLD.status = 'running' AND NEW.status IN ('finished', 'stopped', 'failed'))) THEN
            PERFORM hc_reject('a reading job moves queued, running, then ended');
        END IF;
        IF OLD.claimed_at IS NOT NULL AND (NEW.claimed_at, NEW.worker) IS DISTINCT FROM (OLD.claimed_at, OLD.worker) THEN
            PERFORM hc_reject('a reading job is claimed once');
        END IF;
        IF OLD.stop_requested_at IS NOT NULL AND (NEW.stop_requested_at, NEW.stop_requested_by)
                IS DISTINCT FROM (OLD.stop_requested_at, OLD.stop_requested_by) THEN
            PERFORM hc_reject('a stop is asked once');
        END IF;
        IF OLD.stop_requested_at IS NULL AND NEW.stop_requested_at IS NOT NULL THEN
            NEW.stop_requested_at := now();
        END IF;
        IF OLD.status = 'queued' AND NEW.status = 'running' THEN
            NEW.claimed_at := now();
            NEW.heartbeat_at := now();
        END IF;
        IF NEW.status IN ('finished', 'stopped', 'failed') THEN
            NEW.ended_at := now();
        END IF;
        IF NEW.status = 'finished' AND NOT EXISTS (SELECT 1 FROM reading WHERE job_id = NEW.id) THEN
            PERFORM hc_reject('a reading job finishes with its reading stored');
        END IF;
        RETURN NEW;
    END $$
    """,
    # A queued job names a paper of its project; its time is the database's.
    """
    CREATE FUNCTION hc_reading_job_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM project_paper WHERE project_id = NEW.project_id AND position = NEW.paper_position
                       AND pdf_sha256 = NEW.pdf_sha256) THEN
            PERFORM hc_reject('a reading job names a paper of its project, with its PDF hash');
        END IF;
        IF NEW.status <> 'queued' THEN
            PERFORM hc_reject('a reading job is queued first');
        END IF;
        IF EXISTS (SELECT 1 FROM upload_removal WHERE project_id = NEW.project_id) THEN
            PERFORM hc_reject('a removed upload is not read');
        END IF;
        NEW.requested_at := now();
        RETURN NEW;
    END $$
    """,
    # A live reading is stored by its own running job, for the job's paper and kind.
    """
    CREATE FUNCTION hc_reading_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE job reading_job;
    BEGIN
        IF NEW.kind = 'imported' THEN
            RETURN NEW;
        END IF;
        SELECT * INTO job FROM reading_job WHERE id = NEW.job_id;
        IF job.status IS DISTINCT FROM 'running' OR job.kind IS DISTINCT FROM NEW.kind
           OR NOT EXISTS (SELECT 1 FROM project_paper WHERE id = NEW.project_paper_id
                          AND project_id = job.project_id AND position = job.paper_position) THEN
            PERFORM hc_reject('a live reading is stored by its running job, for the job''s paper and kind');
        END IF;
        RETURN NEW;
    END $$
    """,
    # Events: the database's time, and only for a job that exists.
    """
    CREATE FUNCTION hc_reading_event_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        NEW.at := now();
        RETURN NEW;
    END $$
    """,
    # An upload's PDF belongs to an uploaded paper.
    """
    CREATE FUNCTION hc_uploaded_pdf_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM project WHERE id = NEW.project_id AND kind = 'uploaded_paper') THEN
            PERFORM hc_reject('an uploaded PDF belongs to an uploaded paper');
        END IF;
        NEW.uploaded_at := now();
        RETURN NEW;
    END $$
    """,
    # Only an uploaded paper is removed, and not while it is being read.
    """
    CREATE FUNCTION hc_upload_removal_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM project WHERE id = NEW.project_id AND kind = 'uploaded_paper') THEN
            PERFORM hc_reject('only an uploaded paper is removed');
        END IF;
        IF EXISTS (SELECT 1 FROM reading_job WHERE project_id = NEW.project_id AND status IN ('queued', 'running')) THEN
            PERFORM hc_reject('an upload is not removed while it is being read');
        END IF;
        NEW.removed_at := now();
        RETURN NEW;
    END $$
    """,
    # The one exception to append-only: the rows of a removed upload may be deleted (never updated).
    """
    CREATE FUNCTION hc_upload_delete_guard() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE p bigint;
    BEGIN
        IF TG_TABLE_NAME = 'project_paper' OR TG_TABLE_NAME = 'uploaded_pdf' THEN
            p := OLD.project_id;
        ELSIF TG_TABLE_NAME = 'reading' THEN
            SELECT project_id INTO p FROM project_paper WHERE id = OLD.project_paper_id;
        ELSIF TG_TABLE_NAME = 'reader_record' THEN
            SELECT pp.project_id INTO p FROM reading r JOIN project_paper pp ON pp.id = r.project_paper_id
             WHERE r.id = OLD.reading_id;
        ELSIF TG_TABLE_NAME = 'reader_value' THEN
            SELECT pp.project_id INTO p FROM reader_record rr JOIN reading r ON r.id = rr.reading_id
              JOIN project_paper pp ON pp.id = r.project_paper_id WHERE rr.id = OLD.record_id;
        END IF;
        IF p IS NULL OR NOT EXISTS (SELECT 1 FROM upload_removal WHERE project_id = p) THEN
            PERFORM hc_reject(TG_TABLE_NAME || ' is append-only: delete is allowed only for a removed upload');
        END IF;
        RETURN OLD;
    END $$
    """,
    # Each cap value as a service saw it: the database's time.
    """
    CREATE FUNCTION hc_cap_value_seen_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        NEW.seen_at := now();
        RETURN NEW;
    END $$
    """,
]
FUNCTION_NAMES = ["hc_reading_job_update", "hc_reading_job_insert", "hc_reading_insert", "hc_reading_event_insert",
                  "hc_uploaded_pdf_insert", "hc_upload_removal_insert", "hc_upload_delete_guard",
                  "hc_cap_value_seen_insert"]


def _end_rule() -> str:
    parts = [f"(status = '{s}' AND end_reason IN (" + ", ".join(f"'{r}'" for r in rs) + "))"
             for s, rs in END_REASONS.items()]
    return ("(status IN ('queued', 'running') AND end_reason IS NULL AND ended_at IS NULL) OR ("
            "ended_at IS NOT NULL AND (" + " OR ".join(parts) + "))")


def upgrade() -> None:
    # --- project: the uploaded paper --------------------------------------------------------------------------
    op.drop_constraint(ck('ck_project_kind'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_kind'), 'project', _in('kind', PROJECT_KINDS))
    op.alter_column('project', 'bundle_sha256', nullable=True)
    op.alter_column('project', 'claim', nullable=True)
    op.drop_constraint(ck('ck_project_bundle_sha256'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_bundle_sha256'), 'project',
                               f"bundle_sha256 IS NULL OR bundle_sha256 {SHA256}")
    op.drop_constraint(ck('ck_project_claim'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_claim'), 'project', _named('claim', nullable=True, most=500))
    op.drop_constraint(ck('ck_project_one_test_source'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_one_test_source'), 'project',
        "(kind = 'example' AND (run_id IS NULL) <> (plan_key IS NULL)) "
        "OR (kind = 'uploaded_paper' AND run_id IS NULL AND plan_key IS NULL)")
    op.create_check_constraint(ck('ck_project_example_shape'), 'project',
        "kind <> 'example' OR (bundle_sha256 IS NOT NULL AND claim IS NOT NULL)")
    op.create_check_constraint(ck('ck_project_upload_shape'), 'project',
        "kind <> 'uploaded_paper' OR (bundle_sha256 IS NULL AND claim IS NULL AND version = 1 "
        "AND plan_after_data = false)")

    # --- uploaded_pdf -------------------------------------------------------------------------------------------
    op.create_table('uploaded_pdf',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('project_id', sa.BigInteger(), nullable=False),
        sa.Column('file_name', sa.Text(), nullable=False),
        sa.Column('pdf', sa.LargeBinary(), nullable=False),
        sa.Column('pdf_sha256', sa.Text(), nullable=False),
        sa.Column('pages', sa.Integer(), nullable=True),
        sa.Column('uploaded_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('uploaded_by', sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['project.id'], name=ck('fk_uploaded_pdf_project_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_uploaded_pdf')),
        sa.UniqueConstraint('project_id', name=ck('uq_uploaded_pdf_project_id')),
        sa.UniqueConstraint('id', 'project_id', name=ck('uq_uploaded_pdf_id_project_id')),
        sa.CheckConstraint("file_name = btrim(file_name) AND length(file_name) BETWEEN 1 AND 200 "
                           "AND file_name !~ '[/\\\\]' AND lower(file_name) LIKE '%.pdf'",
                           name=ck('ck_uploaded_pdf_file_name')),
        sa.CheckConstraint(f"octet_length(pdf) BETWEEN 5 AND {DOCUMENT_MAX_BYTES}", name=ck('ck_uploaded_pdf_max_size')),
        sa.CheckConstraint("substring(pdf from 1 for 5) = '\\x255044462d'::bytea", name=ck('ck_uploaded_pdf_is_pdf')),
        sa.CheckConstraint("pdf_sha256 = encode(sha256(pdf), 'hex')", name=ck('ck_uploaded_pdf_sha256')),
        sa.CheckConstraint("pages IS NULL OR pages >= 1", name=ck('ck_uploaded_pdf_pages')),
        sa.CheckConstraint(_named('uploaded_by'), name=ck('ck_uploaded_pdf_uploaded_by')),
    )

    # --- project_paper: a third source ----------------------------------------------------------------------------
    op.add_column('project_paper', sa.Column('uploaded_pdf_id', sa.BigInteger(), nullable=True))
    op.create_foreign_key(ck('fk_project_paper_uploaded_pdf'), 'project_paper', 'uploaded_pdf',
                          ['uploaded_pdf_id', 'project_id'], ['id', 'project_id'])
    op.drop_constraint(ck('ck_project_paper_one_source'), 'project_paper', type_='check')
    op.create_check_constraint(ck('ck_project_paper_one_source'), 'project_paper',
        "num_nonnulls(data_file, document_id, uploaded_pdf_id) = 1")

    # --- reading_job ----------------------------------------------------------------------------------------------
    op.create_table('reading_job',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('project_id', sa.BigInteger(), nullable=False),
        sa.Column('paper_position', sa.Integer(), nullable=False),
        sa.Column('pdf_sha256', sa.Text(), nullable=False),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('profile', sa.Text(), nullable=False),
        sa.Column('reader_fingerprint', sa.Text(), nullable=False),
        sa.Column('per_paper_limit_usd', sa.Numeric(), nullable=False),
        sa.Column('visit_sha256', sa.Text(), nullable=False),
        sa.Column('requested_by', sa.Text(), nullable=False),
        sa.Column('requested_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('status', sa.Text(), server_default=sa.text("'queued'"), nullable=False),
        sa.Column('worker', sa.Text(), nullable=True),
        sa.Column('claimed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('heartbeat_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('stop_requested_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('stop_requested_by', sa.Text(), nullable=True),
        sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('end_reason', sa.Text(), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['project_id'], ['project.id'], name=ck('fk_reading_job_project_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_reading_job')),
        sa.CheckConstraint("paper_position >= 1", name=ck('ck_reading_job_paper_position')),
        sa.CheckConstraint(f"pdf_sha256 {SHA256}", name=ck('ck_reading_job_pdf_sha256')),
        sa.CheckConstraint(_in('kind', LIVE_READING_KINDS), name=ck('ck_reading_job_kind')),
        sa.CheckConstraint(f"profile {NAME_RX}", name=ck('ck_reading_job_profile')),
        sa.CheckConstraint(f"reader_fingerprint {SHA256}", name=ck('ck_reading_job_reader_fingerprint')),
        sa.CheckConstraint("per_paper_limit_usd > 0 AND per_paper_limit_usd < 'Infinity'",
                           name=ck('ck_reading_job_limit')),
        sa.CheckConstraint(f"visit_sha256 {SHA256}", name=ck('ck_reading_job_visit')),
        sa.CheckConstraint(_named('requested_by'), name=ck('ck_reading_job_requested_by')),
        sa.CheckConstraint(_in('status', JOB_STATUSES), name=ck('ck_reading_job_status')),
        # queued: not claimed; running, finished, failed: claimed; stopped: either (stopped before or after a claim)
        sa.CheckConstraint("(status = 'queued' AND claimed_at IS NULL AND worker IS NULL AND heartbeat_at IS NULL) "
                           "OR (status IN ('running', 'finished', 'failed') AND claimed_at IS NOT NULL "
                           "AND worker IS NOT NULL) "
                           "OR (status = 'stopped' AND (claimed_at IS NULL) = (worker IS NULL))",
                           name=ck('ck_reading_job_claim')),
        sa.CheckConstraint(_named('worker', nullable=True), name=ck('ck_reading_job_worker')),
        sa.CheckConstraint("(stop_requested_at IS NULL) = (stop_requested_by IS NULL)", name=ck('ck_reading_job_stop')),
        sa.CheckConstraint(_named('stop_requested_by', nullable=True), name=ck('ck_reading_job_stop_by')),
        sa.CheckConstraint(_end_rule(), name=ck('ck_reading_job_end')),
        sa.CheckConstraint(f"error IS NULL OR (status = 'failed' AND length(error) <= {TEXT_MAX})",
                           name=ck('ck_reading_job_error')),
    )
    op.create_index('ix_reading_job_project_id', 'reading_job', ['project_id'])
    op.create_index('ix_reading_job_open', 'reading_job', ['status'],
                    postgresql_where=sa.text("status IN ('queued', 'running')"))

    # --- reading: live kinds, tied to their job -------------------------------------------------------------------
    op.drop_constraint(ck('ck_reading_kind'), 'reading', type_='check')
    op.create_check_constraint(ck('ck_reading_kind'), 'reading', _in('kind', READING_KINDS))
    op.add_column('reading', sa.Column('job_id', sa.BigInteger(), nullable=True))
    op.create_foreign_key(ck('fk_reading_job_id'), 'reading', 'reading_job', ['job_id'], ['id'])
    op.create_unique_constraint(ck('uq_reading_job_id'), 'reading', ['job_id'])
    op.create_check_constraint(ck('ck_reading_job_tie'), 'reading', "(kind = 'imported') = (job_id IS NULL)")

    # --- reading_event --------------------------------------------------------------------------------------------
    op.create_table('reading_event',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('job_id', sa.BigInteger(), nullable=False),
        sa.Column('at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('stage', sa.Integer(), nullable=True),
        sa.Column('detail', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'"), nullable=False),
        sa.ForeignKeyConstraint(['job_id'], ['reading_job.id'], name=ck('fk_reading_event_job_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_reading_event')),
        sa.CheckConstraint(_in('kind', EVENT_KINDS), name=ck('ck_reading_event_kind')),
        sa.CheckConstraint("stage IS NULL OR stage BETWEEN 1 AND 5", name=ck('ck_reading_event_stage')),
        # counts, stage numbers, figure identifiers and amounts only (the code's test checks the keys)
        sa.CheckConstraint("jsonb_typeof(detail) = 'object' AND length(detail::text) <= 2000",
                           name=ck('ck_reading_event_detail')),
    )
    op.create_index('ix_reading_event_job_id', 'reading_event', ['job_id', 'id'])

    # --- upload_removal -------------------------------------------------------------------------------------------
    op.create_table('upload_removal',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('project_id', sa.BigInteger(), nullable=False),
        sa.Column('removed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('removed_by', sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['project.id'], name=ck('fk_upload_removal_project_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_upload_removal')),
        sa.UniqueConstraint('project_id', name=ck('uq_upload_removal_project_id')),
        sa.CheckConstraint(_named('removed_by'), name=ck('ck_upload_removal_removed_by')),
    )

    # --- cap_value_seen -------------------------------------------------------------------------------------------
    op.create_table('cap_value_seen',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('value', sa.Numeric(), nullable=False),
        sa.Column('service', sa.Text(), nullable=False),
        sa.Column('from_default', sa.Boolean(), nullable=False),
        sa.Column('seen_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name=ck('pk_cap_value_seen')),
        sa.CheckConstraint(_in('name', CAP_NAMES), name=ck('ck_cap_value_seen_name')),
        sa.CheckConstraint(_in('service', SERVICES), name=ck('ck_cap_value_seen_service')),
        sa.CheckConstraint("value > 0 AND value < 'Infinity'", name=ck('ck_cap_value_seen_value')),
        sa.CheckConstraint("name <> 'per_visit' OR value = trunc(value)", name=ck('ck_cap_value_seen_whole')),
    )
    op.create_index('ix_cap_value_seen_name', 'cap_value_seen', ['name', 'service', 'id'])

    # --- model_call: the link to a reading, the reader roles, item 4 ----------------------------------------------
    op.add_column('model_call', sa.Column('reading_job_id', sa.BigInteger(), nullable=True))
    op.add_column('model_call', sa.Column('error_detail', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.create_foreign_key(ck('fk_model_call_reading_job_id'), 'model_call', 'reading_job',
                          ['reading_job_id'], ['id'])
    op.create_index('ix_model_call_reading_job_id', 'model_call', ['reading_job_id'])
    op.drop_constraint(ck('ck_model_call_role'), 'model_call', type_='check')
    op.create_check_constraint(ck('ck_model_call_role'), 'model_call', _in('role', ROLES))
    op.drop_constraint(ck('ck_model_call_with_invocation'), 'model_call', type_='check')
    op.create_check_constraint(ck('ck_model_call_with_invocation'), 'model_call',
                               "(invocation_id IS NOT NULL) <> (reading_job_id IS NOT NULL)")
    op.create_check_constraint(ck('ck_model_call_reader_roles'), 'model_call',
                               "(reading_job_id IS NOT NULL) = (role IN ('reader', 'figure_reader'))")
    # item 4: the HTTP status, the provider's error type, at most 200 characters of its message; only on a failure
    op.create_check_constraint(ck('ck_model_call_error_detail'), 'model_call',
        "error_detail IS NULL OR (status = 'failed' AND jsonb_typeof(error_detail) = 'object' "
        "AND error_detail ?& array['http_status', 'error_type', 'message'] "
        f"AND length(error_detail->>'message') <= {ERROR_DETAIL_MAX} "
        "AND error_detail - 'http_status' - 'error_type' - 'message' = '{}'::jsonb)")
    op.execute(MODEL_CALL_INSERT_0012)

    # --- functions and triggers -----------------------------------------------------------------------------------
    for f in FUNCTIONS:
        op.execute(f)
    op.execute("CREATE TRIGGER hc_reading_job_insert BEFORE INSERT ON reading_job "
               "FOR EACH ROW EXECUTE FUNCTION hc_reading_job_insert()")
    op.execute("CREATE TRIGGER hc_reading_job_update BEFORE UPDATE ON reading_job "
               "FOR EACH ROW EXECUTE FUNCTION hc_reading_job_update()")
    op.execute("CREATE TRIGGER hc_reading_job_no_delete BEFORE DELETE ON reading_job "
               "FOR EACH ROW EXECUTE FUNCTION hc_no_delete()")
    op.execute("CREATE TRIGGER hc_reading_job_no_truncate BEFORE TRUNCATE ON reading_job "
               "FOR EACH STATEMENT EXECUTE FUNCTION hc_no_delete()")
    op.execute("CREATE TRIGGER hc_reading_insert BEFORE INSERT ON reading "
               "FOR EACH ROW EXECUTE FUNCTION hc_reading_insert()")
    op.execute("CREATE TRIGGER hc_reading_event_insert BEFORE INSERT ON reading_event "
               "FOR EACH ROW EXECUTE FUNCTION hc_reading_event_insert()")
    op.execute("CREATE TRIGGER hc_uploaded_pdf_insert BEFORE INSERT ON uploaded_pdf "
               "FOR EACH ROW EXECUTE FUNCTION hc_uploaded_pdf_insert()")
    op.execute("CREATE TRIGGER hc_upload_removal_insert BEFORE INSERT ON upload_removal "
               "FOR EACH ROW EXECUTE FUNCTION hc_upload_removal_insert()")
    op.execute("CREATE TRIGGER hc_cap_value_seen_insert BEFORE INSERT ON cap_value_seen "
               "FOR EACH ROW EXECUTE FUNCTION hc_cap_value_seen_insert()")
    for t in NEW_APPEND_ONLY:
        op.execute(f"CREATE TRIGGER hc_{t}_append_only BEFORE UPDATE OR DELETE ON {t} "
                   f"FOR EACH ROW EXECUTE FUNCTION hc_append_only()")
        op.execute(f"CREATE TRIGGER hc_{t}_no_truncate BEFORE TRUNCATE ON {t} "
                   f"FOR EACH STATEMENT EXECUTE FUNCTION hc_append_only()")
    # The upload rows: updates and truncates refused as before; a delete only for a removed upload.
    for t in UPLOAD_ROW_TABLES_0011:
        op.execute(f"DROP TRIGGER hc_{t}_append_only ON {t}")
    for t in UPLOAD_ROW_TABLES:
        op.execute(f"CREATE TRIGGER hc_{t}_no_update BEFORE UPDATE ON {t} "
                   f"FOR EACH ROW EXECUTE FUNCTION hc_append_only()")
        op.execute(f"CREATE TRIGGER hc_{t}_delete_guard BEFORE DELETE ON {t} "
                   f"FOR EACH ROW EXECUTE FUNCTION hc_upload_delete_guard()")
    op.execute("CREATE TRIGGER hc_uploaded_pdf_no_truncate BEFORE TRUNCATE ON uploaded_pdf "
               "FOR EACH STATEMENT EXECUTE FUNCTION hc_append_only()")


def downgrade() -> None:
    changed = ["project", "project_paper", "reading", "reader_record", "reader_value", "model_call"] + NEW_TABLES
    op.execute("LOCK TABLE " + ", ".join(changed) + " IN ACCESS EXCLUSIVE MODE")
    checks = [f"EXISTS (SELECT 1 FROM {t})" for t in NEW_TABLES] + [
        "EXISTS (SELECT 1 FROM project WHERE kind <> 'example')",
        "EXISTS (SELECT 1 FROM project_paper WHERE uploaded_pdf_id IS NOT NULL)",
        "EXISTS (SELECT 1 FROM reading WHERE kind <> 'imported' OR job_id IS NOT NULL)",
        "EXISTS (SELECT 1 FROM model_call WHERE reading_job_id IS NOT NULL OR error_detail IS NOT NULL "
        "OR role IN ('reader', 'figure_reader'))"]
    op.execute("DO $$\nBEGIN\n    IF " + "\n       OR ".join(checks)
               + "\n    THEN\n        RAISE EXCEPTION 'migration 0012 holds data: downgrade refused';"
               + "\n    END IF;\nEND\n$$;")
    # triggers on the upload rows back to 0011's
    op.execute("DROP TRIGGER hc_uploaded_pdf_no_truncate ON uploaded_pdf")
    for t in UPLOAD_ROW_TABLES:
        op.execute(f"DROP TRIGGER hc_{t}_delete_guard ON {t}")
        op.execute(f"DROP TRIGGER hc_{t}_no_update ON {t}")
    for t in UPLOAD_ROW_TABLES_0011:
        op.execute(f"CREATE TRIGGER hc_{t}_append_only BEFORE UPDATE OR DELETE ON {t} "
                   f"FOR EACH ROW EXECUTE FUNCTION hc_append_only()")
    op.execute("DROP TRIGGER hc_reading_insert ON reading")
    # model_call back to 0011's (0010's text for the function)
    op.execute(MODEL_CALL_INSERT_0010)
    op.drop_constraint(ck('ck_model_call_error_detail'), 'model_call', type_='check')
    op.drop_constraint(ck('ck_model_call_reader_roles'), 'model_call', type_='check')
    op.drop_constraint(ck('ck_model_call_with_invocation'), 'model_call', type_='check')
    op.create_check_constraint(ck('ck_model_call_with_invocation'), 'model_call', "invocation_id IS NOT NULL")
    op.drop_constraint(ck('ck_model_call_role'), 'model_call', type_='check')
    op.create_check_constraint(ck('ck_model_call_role'), 'model_call', _in('role', ROLES_0010))
    op.drop_index('ix_model_call_reading_job_id', table_name='model_call')
    op.drop_constraint(ck('fk_model_call_reading_job_id'), 'model_call', type_='foreignkey')
    op.drop_column('model_call', 'error_detail')
    op.drop_column('model_call', 'reading_job_id')
    # reading back to 0011's
    op.drop_constraint(ck('ck_reading_job_tie'), 'reading', type_='check')
    op.drop_constraint(ck('uq_reading_job_id'), 'reading', type_='unique')
    op.drop_constraint(ck('fk_reading_job_id'), 'reading', type_='foreignkey')
    op.drop_column('reading', 'job_id')
    op.drop_constraint(ck('ck_reading_kind'), 'reading', type_='check')
    op.create_check_constraint(ck('ck_reading_kind'), 'reading', _in('kind', READING_KINDS_0011))
    # project_paper back to 0011's
    op.drop_constraint(ck('ck_project_paper_one_source'), 'project_paper', type_='check')
    op.create_check_constraint(ck('ck_project_paper_one_source'), 'project_paper',
                               "(data_file IS NULL) <> (document_id IS NULL)")
    op.drop_constraint(ck('fk_project_paper_uploaded_pdf'), 'project_paper', type_='foreignkey')
    op.drop_column('project_paper', 'uploaded_pdf_id')
    # the new tables, then the new functions
    for t in reversed(NEW_TABLES):
        op.drop_table(t)
    for name in FUNCTION_NAMES:
        op.execute(f"DROP FUNCTION {name}()")
    # project back to 0011's
    op.drop_constraint(ck('ck_project_upload_shape'), 'project', type_='check')
    op.drop_constraint(ck('ck_project_example_shape'), 'project', type_='check')
    op.drop_constraint(ck('ck_project_one_test_source'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_one_test_source'), 'project', "(run_id IS NULL) <> (plan_key IS NULL)")
    op.drop_constraint(ck('ck_project_claim'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_claim'), 'project', _named('claim', most=500))
    op.drop_constraint(ck('ck_project_bundle_sha256'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_bundle_sha256'), 'project', f"bundle_sha256 {SHA256}")
    op.alter_column('project', 'claim', nullable=False)
    op.alter_column('project', 'bundle_sha256', nullable=False)
    op.drop_constraint(ck('ck_project_kind'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_kind'), 'project', _in('kind', PROJECT_KINDS_0011))
```

### A.3 Points to check when it is written (step 1), not yet checked

- **The constraint names:** `op.f()` keeps names as given, as 0011 does. Step 1's first test compares the upgraded
  schema's constraint names with this list.
- **`ck_model_call_error_detail`:** "exactly these three keys" is written as "the detail minus the three keys is
  empty", because PostgreSQL allows no subquery in a check. The test of a fourth key covers it.
- **`ck_reading_job_claim`:** tested for each of the five statuses, including a job stopped before it was claimed
  (no claim) and one stopped while running (claimed).
- **A live reading's `imported_at` and `imported_by`:** these are 0011's column names. For a live reading they hold
  the time it was stored and the worker's name. Renaming them would change merge 1's table for no gain, so the screens
  label them "stored at" and "stored by".
- **The order of the downgrade:** the `reading_event` and `model_call` links must go before `reading_job`. The text
  above drops `model_call`'s link first and the new tables in reverse order; step 1 checks it by downgrading a
  database that went up and back (the old-version downgrade test from 0011).
- **`hc_lock_run(NULL)`:** it returns NULL today, so the `coalesce` keeps 0010's behaviour for calls with no run. A
  test covers a reading's call.

### A.4 The tests that show each refusal (written first, in step 1)

| Refusal | Test |
|---|---|
| A reading call with a run, an invocation or another role | Inserted directly; refused with the trigger's message |
| A reading call when the job is queued, ended, or has a stop asked | Each refused |
| A job's request changed after it was queued; a status moving backwards; an ended job changed | Each refused |
| A job finishing without its reading stored | Refused |
| A live reading stored by another job, for another paper or of another kind | Each refused |
| An uploaded PDF for an example project; a file name with a slash; a file that is not a PDF; a hash that does not match; 50 MB plus one byte | Each refused |
| A project paper with two sources, or an upload belonging to another project | Refused |
| A removal for an example project, or while the upload is being read | Refused |
| A delete of each upload-row table without a removal; any update; a truncate | Each refused |
| A delete of an example's rows, even with a removal row for another project | Refused |
| A cap value of zero, a negative value, a per-visit value that is not whole | Each refused |
| An error detail on a call that did not fail; a fourth key; a message over 200 characters | Each refused |
| The downgrade with any 0012 data present | Refused; with none, back to 0011 exactly (schema compared) |
| 0010's function text, as copied for the downgrade | Equal to 0010's own copy |
