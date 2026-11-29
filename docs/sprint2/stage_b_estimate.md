# Stage B estimate: the site redesigned around projects

Version 2026-11-29 v2 (the owner's answers of 2026-11-29 recorded in sections 7 and 8). Branch `stage-b-estimate` from `main` (`9a27acf`, live). **An estimate only: no code, no live
site and no live database were changed.** The five agreed screens are saved beside this file in
`docs/sprint2/mockups/` (Home, Papers, Reading, Records, Result). The numbers in the Papers, Reading and Records images
are placeholders; the numbers in the Result image are run 11's.

## 0. In one paragraph

Turning the site into eight-step projects, mounting reader version 2 behind it, and adding re-reads, review and the
two ways in is about **270 hours** (range 230 to 320). Most of that is not drawing screens: it is putting the reader
on the live site safely (spending caps, model-call records, the access layer, a worker that can run it), storing
reader values for a second property, and the review and test machinery behind the screens. **A good demo can be had
for about 110 hours**: both examples as finished projects, all eight screens for them, "Re-run the test", and the
records with their sources, but no live re-reads, no uploads and no review buttons. **Adding live re-reads** (the agent
visibly at work, with the three caps) is about **65 hours more**. **Letting visitors start their own projects**
(upload, review, test a claim) is about **95 hours more**, of which "Build a dataset" on its own is **about 14 hours**.

The hours include what every merge here carries: tests written first, mutation checks, register entries, a review
packet, the second-model review, the whole suite before each push (about 47 minutes locally) and a rehearsal on a
scratch database before anything touches the live site. They do not include waiting for decisions.

## 1. Estimates by item

Each line: hours, what it reuses, the main risk.

### a. Projects as the unit, the step bar and the new menu: **16 h**

- **Reuses:** `base.html` (the layout and menu), the existing query and run records (a "Test a claim" project wraps one
  claim and its runs), the session and sign-in code.
- **New:** a project record (kind, title, property, which step it is on, whether it is an example), a step-bar
  component on every project page, the reduced menu, redirects from the old addresses so existing links keep working.
- **Risk:** fitting the 15 existing development runs and the live runs into projects without changing any stored
  record. Old addresses must keep answering (tests and the register refer to them).

### b. The eight step screens

| Step | Hours | Reuses | Main risk |
|---|---|---|---|
| 1 Claim | 5 | `query_form.html`, `query.html` (the claim, its domain confirmation, the property) | Low: mostly re-layout |
| 2 Plan | 8 | `review.html` and its dispatch, the rules-lock confirmation, the run page's plan panel | Two plan formats (the grain-size Planner's plans and the locked spall plans) must read the same way on one screen |
| 3 Papers | 8 | The `document` table and its parse status (Sprint 2 pilot) | Paper names, material and page counts are not all stored today; the upload logic itself is in item e |
| 4 Reading | 8 | The run page's live state panel (`_state.html`, polled by HTMX) | Showing progress honestly: the five stages must come from real events, not timers |
| 5 Records | 14 | None directly; the record table pattern of `run.html` | The side panel needs a figure crop with the reader's points drawn on it, made on demand from the PDF |
| 6 Dataset | 6 | The run's analysis set, records used and left out with reasons, the freeze fingerprint | Low |
| 7 Result | 10 | The run page's decision, statistics and wording; `dial.py` | The cautions box: at most three cautions, chosen by code from the run's flags, never written by a model (rule 1). See section 7: the mock-up's third caution is wrong |
| 8 Export | 5 | `/runs/{id}/records.csv`, the workbook export | What "report" means (an HTML page to save, or a PDF) is to be decided; HTML is assumed |

Also needed, outside the step bar: **Home** 6 h (both examples, two start cards), **Properties** 3 h (the two
profiles in plain words), **Spending** 4 h (model spending by month and by project, the caps), **Help** 3 h (rewritten
for the new path). Screens subtotal: **80 h**.

### c. The "Test a claim" way in: **20 h**

- **Reuses:** the query, Planner, rules lock, dataset freeze, statistics and verdict code; the profile-driven
  statistics and eligibility built in Stage A (A1); the offline spall plan runner (`offline/run_v2.py`).
- **New:** the eight steps wired end to end for both properties, with the plan locked before any paper is read.
- **Risk:** the site's test path is still wired to grain size in several places: the stored grain-size names and the
  access layer's grain-size vocabularies (Stage B items 12 and 13). Both are safeguard changes.

### d. The "Build a dataset" way in, on its own: **14 h**

- **Reuses:** items a, e and f (papers, reading, records, export) without the claim and plan steps.
- **New:** the four-step project; "Test a claim on this dataset" later, which writes a plan after the data were seen;
  the Result screen and the export saying so plainly ("the plan was written after the data were seen"), carried as a
  stored flag, never as free text.
- **Risk:** the same records in two projects. A dataset's records must stay unchanged when a claim is later tested on
  them (a new dataset freeze, never a change to the stored records).
- **If only one way in is built,** building "Test a claim" alone saves these 14 hours.

### e. Mounting reader version 2 in the site (upload, reading with progress, records): **42 h**

- **Reuses:** `hypocurate/reader/v2/` as frozen, Stage A's formula pass and figure tool, the `document` and
  `document_parse` tables, the worker, `model_call`, the spending caps code.
- **New:**
  - the upload (PDF only, a size limit, the rights checkbox, stored in `document`);
  - a worker job that runs the five stages in order and records progress;
  - every model request written as a `model_call` row with its cost (rule 12; until now the reader wrote to its own
    offline ledger);
  - the per-paper limit reserved before each request, as the offline ledger does;
  - "Stop this reading" checked between requests;
  - the access roles `reader` and `figure_reader` (the reader is told no claim, plan or other paper's values; rule 2);
  - reader values stored for any property (today's value table accepts grain-size fields only).
- **Risks:**
  - **Safeguards:** the access roles and the spending path are safeguard changes, each needing approval and a
    second-model review.
  - **The runtime image:** the reader needs pymupdf, Pillow and the Anthropic SDK in the site's image. Today they are
    only in development tools. pymupdf's licence is AGPL; the code is public through the public copy, which I believe
    meets it (UNVERIFIED; not legal advice).
  - **Render:** the worker has 2 GB of memory and 1 CPU; figure reading is image work and has never been timed there.
    The live database has 1 GB of disk.
  - **Version:** mounting version 2 as frozen keeps the known weaknesses (Stage B items 21 to 26). Fixing them first
    means a version 3 with its own freeze (section 8, decision 2).

### f. Review of labelled values (accept, correct, reject): **16 h**

- **Reuses:** the pilot's `value_correction`, `curator_decision` and `evidence_state_event` patterns (append-only
  decisions with who and when).
- **New:** one decision per value, append-only; "Correct" keeps the reader's value and stores the person's beside it;
  "Accept all printed values" per paper; the dataset freeze takes the reviewed state.
- **Risk:** how a person's decision enters the test without breaking "code decides" (rule 1) and the checkpoints
  (rule 3). A review decision is made by a named person before the dataset freeze, and code applies it; it must never
  change the stored reader value. Whether unreviewed values may enter a dataset is a decision (section 8, decision 4).

### g. "Re-run the test": **8 h**

- **Reuses:** the frozen dataset, the locked plan, the statistics module; the run 12 reproduction of run 11
  (Sprint 2), which showed the numbers can be reproduced exactly.
- **New:** a button that recomputes the statistics from the stored dataset and plan, with no model call, and shows
  "the same numbers as stored" or exactly what differs. Nothing is written except the re-run's own record.
- **Risk:** low for run 11. For the spall example it depends on item i: its dataset must first be loaded on the site.

### h. "Re-read a paper", the comparison, and the three caps as settings: **16 h**

- **Reuses:** item e's reading job; the combine step's 2% agreement test.
- **New:**
  - a re-read stored as its own reading, never changing the stored records;
  - the comparison (agree within 2%, differ, side by side);
  - the three caps (per visit, total, per paper) as settings the owner changes on the site, each change kept with
    who and when;
  - the button turned off, with the reason, when a cap is reached.
- **Risks:**
  - **Who may change the caps:** the site has one shared password, so anyone signed in could change them today. Only
    the owner should (section 8, decision 3).
  - **What "a visit" is:** one sign-in session is assumed.

### i. Pre-loading the two examples: **18 h**

- **MPEA example (run 11):** already in the live database. Wrap it as a finished project; no record changes.
- **Spall example:**
  - the 30 PDFs stored with the site;
  - version 2's records loaded as one reading per paper, with their stored provenance (offline, 2026-11-28; costs from
    the ledger, marked as imported, not as live model calls);
  - plan v2.1 as the locked plan, the dataset frozen, the result stored.
- **Not loaded:** the JHU reference table (its rule is unchanged).
- **How:** a loader script, tested on a scratch database first; the live load needs approval.
- **Risk:** importing offline readings without blurring when they were made: the same problem as Stage B item 2 for the
  pilot bundle. Their spending was recorded in the Stage A ledger, not in `model_call`.

### Shared work: **37 h**

| | Hours |
|---|---|
| Updating the existing web tests for the new menu and addresses (nine test files test the pages today) | 10 |
| Review packets, second-model reviews and rehearsals for about three merges | 18 |
| Register entries (caps, the project kinds, the cautions rule, the storage of the PDFs, the tags) | 5 |
| The PDF rule changes in the repository's checks (section 6) | 2 |
| The grader's access to the site (section 8, decision 1) | 2 |

### Total

| | Hours |
|---|---|
| a. Projects, step bar, menu | 16 |
| b. Eight screens plus Home, Properties, Spending, Help | 80 |
| c. Test a claim | 20 |
| d. Build a dataset | 14 |
| e. Reader version 2 in the site | 42 |
| f. Review | 16 |
| g. Re-run the test | 8 |
| h. Re-read and caps | 16 |
| i. Pre-loading the examples | 18 |
| Shared | 37 |
| **Total** | **267** (range 230 to 320) |

The range is wide because the safeguard reviews can each add a round, and the reader has never run on Render's
worker.

## 2. Map from today's pages to the new steps

| Today | Becomes | |
|---|---|---|
| Home `/` | Home | Rewritten: examples, then the two start cards |
| Queries `/queries` | Projects list | Absorbed |
| New query `/queries/new`, edit | Step 1 Claim | Moved |
| A query `/queries/{n}` | Steps 1 and 2 | Split: the claim, then its plan |
| Review and dispatch `/review`, `/review/{n}` | Step 2 Plan (lock the plan) | Moved |
| Run confirmation `/runs/{id}/confirm` | Step 2 Plan (the rules lock) | Moved |
| Runs `/runs` | Projects list | Absorbed |
| A run `/runs/{id}` (long page) | Steps 6 Dataset and 7 Result | Split; detail folded |
| `/runs/{id}/records.csv`, `/workbook` | Step 8 Export | Moved |
| Agents `/agents`, `/agents/{role}` | Step 4 Reading (what the agent is doing) and Help (what each agent may see) | Absorbed |
| Data sources `/sources` | Step 3 Papers (a source is listed beside the papers) and Properties | Absorbed |
| `/pilot/h2` and its workbook | Kept at its address, off the menu | Not linked from the new path |
| Assumptions, Help, Login, Health | Unchanged in place (Help rewritten) | |
| **New** | Properties, Spending, Papers with upload, Reading, Records with review, the re-read comparison, the caps settings | |

**Dropped:** nothing is deleted. Old addresses redirect to the matching step, so the register's and the tests'
references keep working.

## 3. What the database needs (each migration needs the owner's approval before it is written)

Two migrations are proposed, 0011 and 0012. None is written.

| | Migration 0011: projects and readings | Migration 0012: review and settings |
|---|---|---|
| New tables | **project** (kind: test a claim or build a dataset; property; title; current step; example or not; link to its claim and runs; "plan written after the data were seen") | **review_decision** (append-only: the value, accept, correct or reject, the corrected value, who, when) |
| | **project_paper** (which documents belong to a project) | **site_setting** (the three caps and any later setting; every change kept with who and when, as the register keeps history) |
| | **reading** (one per reading of one paper: first read, re-read or imported; the five stages and their status; spending and limit; who stopped it and why) | |
| | **reader_record** and **reader_value** (values for any property: field, text, value, unit, source tag, labels, quote, page, figure, measurement, which one is used) | |
| Changed tables | `document`: new allowed values for an uploaded paper and an example paper | — |
| | `model_call`: a link to the reading, so each request's cost is counted against its paper | — |

Today's `candidate_value` table accepts grain-size fields only (its field check). The new value table is keyed by the
property's profile instead, as planned in the Stage A outline (task B1).

The 30 example PDFs need no table if they are stored with the site (section 6). Uploaded papers go into `document`,
which already stores a PDF with a size, type and hash check (limit 50 MB).

## 4. Build order, and the smallest set that makes a good demo

**Order** (three merges, each with its own packet and review):

1. **Merge 1: a demo of the two finished examples (about 110 h).**
   - The PDF rule changes (section 6) and migration 0011, each on approval.
   - Projects, the menu, the step bar and Home.
   - Pre-loading both examples: on a scratch database first, then live on approval.
   - Result, Dataset and "Re-run the test".
   - Claim, Plan and Export for the examples.
   - Papers and Records with their sources, read-only: the side panel shows the quote, the figure crop and the two
     readings, without the decision buttons.
2. **Merge 2: live re-reads (about 65 h more).**
   - Reader version 2 in the worker: model-call records, the per-paper limit, stop, the access roles.
   - Reading with progress, "Re-read a paper", the comparison, and the three caps as settings.
3. **Merge 3: visitors' own projects (about 95 h more).**
   - Upload, migration 0012, review with accept, correct and reject.
   - "Test a claim" for a new project.
   - "Build a dataset" (14 h of this; it can be left out).

**If time runs short, merge 1 alone is the smallest set that demos well.** A grader can open either example, walk the
eight steps, see every value's source, and re-run the test in seconds at no cost. What it cannot show is the agent
reading live. Merge 2 adds that, and is the next most valuable.

## 5. The Stage B list (`docs/sprint2/post_pilot_list.md`): what this work covers

**Covered:**

| Item | How |
|---|---|
| 7: cost per paper across all its readings | The per-paper limit and the total |
| 8: the pipeline view | The Reading screen |
| 12 and 13: grain-size names stored and in the access layer | Needed for "Test a claim" on spall (c) |
| 14: plausible ranges | Already in profile v2.1; carried by mounting version 2 |
| 15: a hard stop at the approved amount | The per-paper limit |
| 19: read each paper twice, cost shown | Reading stages 1 and 2 |
| 20: the shared number parser | Version 2's corrected parser is what the site would run |
| 27: pooled connections at the suite's shutdown | On branch `stage-b-notes`; a small fix worth doing in merge 1, because every merge runs the suite |

**Partly covered:**

| Item | What is covered, and what is not |
|---|---|
| 4: the error reason on failed provider calls | Natural to add when the reader writes `model_call` rows; not in the hours |
| 21 to 26: the reader's known weaknesses | Covered only if a version 3 is built (decision 2). Item 22, renaming the "steepest" label, is the cheapest and could ride with mounting, but it changes frozen code |

**Left:**

| Item | What |
|---|---|
| 1, 2, 3 | The pilot's lineage, import time and re-report tests |
| 5 | The survivor default |
| 6 | A full second-model review of a whole branch: a process item |
| 9 | The H2 bundle |
| 16 | The figure tool, version 2 |
| 17, 18 | The lost image; recording image digests: a practice, applied as we go |

Items 10 and 11 are done.

## 6. The 30 spall PDFs: storage, and what blocks them today

**Simplest storage:** commit the 30 PDFs under `data/papers/spall/` with their SHA-256 in `data/manifest.json`.
- **How they reach the site:** the deployed image already carries `data/` (the MPEA and Texas A&M files are there and
  checked by hash), so the site can re-read a paper from its own image. Nothing goes into the 1 GB database.
- **Size:** 97 MB in all, the largest 11 MB. That is under GitHub's 100 MB limit per file; the repository and the
  public copy grow by about 97 MB.
- **Uploaded papers** go into the database, as the pilot's did.

**What blocks them today** (each change waits for the owner's approval):

| File | What blocks the PDFs | The change |
|---|---|---|
| `tests/test_no_private_material.py` | Its rule "No paper of the kind the final phase reads (PaperN.pdf) … anywhere in the folder"; the pattern `PRIVATE_NAMES`, which refuses any `PaperN.pdf`; and its list of reviewed documents, which refuses any other PDF | Remove `PaperN.pdf` from `PRIVATE_NAMES` and the rule's wording, keeping the reference-table names in it; list the 30 paths as reviewed documents |
| `scripts/publish/scan.py` | `KNOWN_DOCUMENTS` reports a HIT for any document not on it. It also reads each PDF's text against the outside forbidden list (`~/hc-work/spall/private/forbidden.txt`) | Add the 30 paths. If a paper's text contains a literal on the forbidden list, that literal would need the owner's decision; whether any does is unknown until the scan runs |
| `scripts/check_runtime_image.py` | Not a block: it allows `data/` | Add the 30 files to the manifest so the image check covers them |
| `CLAUDE.md` | No wording blocks the PDFs | — |
| `hypocurate/reader/__init__.py` | A docstring says papers live outside the repository: text, not a check | Update the wording |

The JHU reference table stays out: the reference-table names stay in `PRIVATE_NAMES` and on the forbidden list.

## 7. Where the images and the written description disagree

The written description wins in each case. **Owner, 2026-11-29: all accepted.** Cautions are chosen by code from
the run's flags (the image's third caution is dropped); the Result plot is drawn from run 11's 77 records; the
re-read cost text comes from measured costs and the per-paper limit; the tag mapping is decision 5.

1. **Result, the third caution** ("The papers read by the agent added no usable records; the result rests on the MPEA
   dataset") is **wrong for run 11**. The extracted papers added one record: 77 against 76. The Analyst made exactly
   this misreading on run 11, and the Sprint 2 final report records it. Cautions must be chosen by code from the
   run's flags, not written by hand or by a model.
2. **Records:** the temperature 295 K carries the tag **C (calculated)**, but in version 2 an unstated room
   temperature is an *assumed* value ("assumed room temperature"), not a calculation. The written description has
   three tags (C, F, !); version 2 has 18 labels. A mapping is needed, for example assumed and reference values →
   "A, assumed" or → "!" (section 8, decision 5).
3. **Result plot:** marked "example points, for layout only". The description says the Result numbers are run 11's.
   The plot will be drawn from run 11's 77 records.
4. **Papers:** "About $1.50 and a few minutes per paper". Measured (section 9): $0.36 to $1.60 per paper for version
   2's own calls, with figures more when traces are read fresh, and about 4 to 8 minutes of model time. The wording
   should come from the per-paper limit and measured times, as a setting, not fixed text.
5. **Home and Papers** show the step bar fully lit on finished projects and the papers' materials as placeholders
   (Paper 12 is vanadium, not copper). These are layout only; no conflict.

## 8. Decisions needed before or during the work (to be asked one at a time)

1. **A grader opening the site cold. Decided (owner, 2026-11-29): option A.** Anyone may view the two example
   projects read-only without signing in. Everything that writes or spends still needs the password: "Re-run the
   test", "Re-read a paper", uploads, review decisions and all settings (graders are given the password for those).
   A safeguard change, with its own approval and second-model review when it is reached. Belongs to merge 1.
2. **Which reader goes on the site** (the owner is deciding the scope first; not asked yet). Version 2 as frozen, with its known weaknesses (items 21 to 26), or a version 3
   that fixes some of them first, with its own freeze and held-out check.
3. **Who may change the caps.** Today anyone signed in acts under one shared password. Options: only a named owner's
   session, or a separate owner password.
4. **Unreviewed values.** May a value nobody has reviewed enter a dataset (as now, under the plan's label rules), or
   only accepted ones?
5. **The tags on the Records screen.** How version 2's 18 labels map onto C, F and !, including assumed and reference
   values.
6. **The two migrations** (section 3), when they are written.
7. **The PDF check changes** (section 6).

## 9. Model spending for Stage B testing

- **Measured cost of version 2 reading** (the held-out read, 2026-11-28; the ledger):
  - $0.36 to $1.60 per paper, median about $0.75, for the text readings, the formula pass and the figures not already
    read;
  - the velocity traces were reused from Stage A's saved readings. A fresh re-read reads them again, so about **$1 to
    $2.50 per paper** is expected (UNVERIFIED: no paper has been read fresh end to end in one run).
- **Most tests use the local stub** and cost nothing.
- **Real calls in development and rehearsal:**

  | | Estimate |
  |---|---|
  | About 8 full reads on scratch databases (the five stages, stop, the limit, the comparison) | about $12 |
  | Two or three uploads of new papers | about $4 |
  | Two re-reads on the live site after the deploy, on approval | about $3 |
  | **Total** | **about $20** (range $15 to $25) |

  A hard stop of $25 for Stage B testing is proposed.
- **Where it is counted:** Stage B's calls go through the site's `model_call` records and its $50 monthly cap, not the
  Stage A ledger (rule 12). About $36 is left on the Stage A ledger; it would cover the estimate if the owner prefers
  to count development calls there.
- **Visitors' re-reads** (the $15 total) are separate and also count against the site's $50 monthly cap.
