# Stage B estimate: the site redesigned around projects

Version 2026-11-29 v3: the scope and the three changes the owner set on 2026-11-29. (Version 1 was the first
estimate; version 2 recorded only decision 1; this version replaces both.) Branch `stage-b-estimate` from `main`
(`9a27acf`, live). **An estimate only: no code, no live site and no live database were changed.** The five agreed
screens are in `docs/sprint2/mockups/` (Home, Papers, Reading, Records, Result). The numbers in the Papers, Reading and
Records images are placeholders; the numbers in the Result image are run 11's.

## 0. In one paragraph

**The scope is merges 1 and 2:**
- **Merge 1:** both finished examples as eight-step projects that anyone can view without signing in, with "Re-run
  the test".
- **Merge 2:** live re-reads, and a light upload: a signed-in visitor reads one paper of their own, sees its labelled
  records and exports them.

**Merge 3 is not approved:** review buttons, "Test a claim" for a new project, "Build a dataset" as its own way in.
Merges 1 and 2 are designed so that it can be added later, but nothing is built for it.

**With the owner's three changes,** merges 1 and 2 come to **about 180 hours** (range 155 to 215): **about 104 for
merge 1 and 76 for merge 2.** The same work under the first estimate, item by item, was about 194 hours.
- **The changes save about 30 hours:** fewer new screens, the caps as Render settings, a smaller menu.
- **The light upload and the read-only access add about 14:** the upload is new, and the read-only access now has a
  firm design.
- **The first estimate's "about 175 for merges 1 and 2" was a loose split of its own items.** Itemised, the same work
  is 194.

The hours include the full process on every merge: tests written first, mutation checks, register entries, a review
packet, the second-model review, the whole suite before each push (about 47 minutes locally), and a rehearsal on a
scratch database before anything touches the live site. They do not include waiting for decisions.

## 1. Old and new hours, item by item (merges 1 and 2 only)

"Old" is the first estimate's work inside merges 1 and 2. "New" applies the scope and the three changes.

| Item | Old | New | What changed |
|---|---|---|---|
| **a.** Projects, the step bar, the menu | 16 | 14 | Menu is Projects, Assumptions, Help; no Properties or Spending |
| **b.** Home | 6 | 6 | Not helped |
| Step 1 Claim | 5 | 2 | Step bar and headline on today's content, detail folded |
| Step 2 Plan | 8 | 3 | The same |
| Step 3 Papers | 8 | 8 | Not helped: one of the five full screens. Now also holds the upload card |
| Step 4 Reading | 8 | 8 | Not helped |
| Step 5 Records | 10 | 10 | Not helped (read-only in both estimates; the side panel and the figure crop are most of it) |
| Step 6 Dataset | 6 | 2 | Step bar and headline on today's content |
| Step 7 Result | 10 | 10 | Not helped |
| Step 8 Export | 5 | 3 | Today's exports with a headline, plus the upload's CSV |
| Properties page | 3 | 0 | Dropped |
| Spending page | 4 | 0 | Dropped; the caps and what is left show on the Papers screen |
| Help | 3 | 1 | Links only |
| **e.** Reader version 2 in the site (the worker job, model-call records, the per-paper limit, stop, the access roles, storing values for any property) | 32 | 32 | Not helped |
| **Light upload** (new) | — | 10 | Upload one PDF, a small project of its own, records read-only, CSV export, the keeping and clean-up rule |
| **g.** "Re-run the test" | 8 | 8 | Not helped |
| **h.** "Re-read a paper", the comparison, the three caps | 16 | 11 | Caps read from Render settings: no settings table, no settings screen |
| **i.** Pre-loading the two examples | 18 | 18 | Not helped |
| **Read-only access without sign-in** (decision 1) | 2 | 8 | A firm design now: every writing or spending action checked to need sign-in, with tests; a safeguard review |
| **Shared:** updating today's web tests | 8 | 8 | Not helped |
| **Shared:** packets, reviews, rehearsals (two merges) | 12 | 12 | Not helped |
| **Shared:** register entries | 4 | 4 | Not helped |
| **Shared:** the PDF check changes | 2 | 2 | Not helped |
| **Total** | **194** | **180** | |

Out of scope now, with their first-estimate hours: c. "Test a claim" for a new project (20), d. "Build a dataset"
(14), f. review buttons (16), and the full upload of merge 3 (about 10).

**Items the changes did not help:** Home, Papers, Reading, Records and Result (the five full screens), mounting the
reader (e), "Re-run the test" (g), pre-loading the examples (i), and the shared process work. These are most of the
hours. The changes trimmed screens and settings, not the reader or the data behind the screens.

### Each item: what it reuses, the main risk

- **a. Projects, step bar, menu (14 h).**
  - **Reuses:** `base.html`; the existing claim and run records (an example project wraps run 11's claim and run).
  - **Risk:** fitting existing runs into projects without changing any stored record. Old addresses must keep
    answering, because tests and the register name them.
- **Home (6 h).** Two example cards with the step bar, "Re-run" and "Open project", and below them a card for
  uploading a paper (merge 2). The two "Start your own" cards of the image wait for merge 3. Until then one card says
  what a signed-in visitor can do: read a paper of their own.
- **Claim, Plan, Dataset, Export (2, 3, 2, 3 h).**
  - **Reuses:** `query.html`, `review.html`, the run page's plan, dataset and record sections, and `records.csv`.
  - **New:** the step bar, one headline sentence, and long detail folded.
  - **Risk:** low.
- **Papers (8 h).** The table of papers, the re-read card (cost from measured costs and the per-paper limit; re-reads
  left; the total left), and the upload card (merge 2), which names the properties that have a reader profile (today
  spall strength).
- **Reading (8 h).**
  - **Reuses:** the run page's live state panel, polled by HTMX.
  - **Risk:** the five stages must show real progress events from the worker, not timers.
- **Records (10 h).** Read-only. The side panel shows the quote, or the figure crop with the reader's points (made on
  demand from the PDF), the two readings and any assumed constants. No Accept, Correct or Reject buttons. The tags
  follow decision 2 (section 4).
- **Result (10 h).**
  - **Contents:** the verdict card, three numbers, one plot drawn from the run's records, the folded detail and the
    cautions box.
  - **Risk:** the cautions box. Code chooses at most three cautions from the run's flags (rule 1), never a model or a
    hand-written text.
- **e. Reader version 2 in the site (32 h).**
  - **Reuses:** `hypocurate/reader/v2/` as frozen, Stage A's formula pass and figure tool, the `document` table, the
    worker, `model_call`, the site's spending code.
  - **Risk, safeguards:** the access roles `reader` and `figure_reader`, and the spending path, are safeguard changes.
  - **Risk, the runtime image:** pymupdf, Pillow and the Anthropic SDK must enter the site's image. pymupdf is AGPL;
    the public copy publishes the code, which I believe meets it (UNVERIFIED; not legal advice).
  - **Risk, Render:** the worker (2 GB, 1 CPU) has never run the figure tool.
  - **Risk, the version:** which version goes on the site is decision 1 in section 4.
- **Light upload (10 h).**
  - **Reuses:** the reading job of e, the `document` table (already stores PDFs with size, type and hash checks), the
    Records screen, the CSV export.
  - **Risk:** keeping other people's papers. Section 3 proposes how long uploads are kept and who sees them.
- **g. "Re-run the test" (8 h).**
  - **Reuses:** the frozen dataset, the locked plan, the statistics module; run 12's exact reproduction of run 11.
  - **What it does:** no model call; shows "the same numbers as stored" or exactly what differs.
  - **Risk:** the spall example's re-run depends on i.
- **h. Re-read, comparison, caps (11 h).**
  - **New:** a re-read is stored as its own reading and never changes the stored records. The comparison shows how
    many values agree within 2% and how many differ, side by side.
  - **The caps:** read from three Render settings. Spending is counted from `model_call`, so the total survives
    restarts. The buttons turn off with the reason when a cap is reached.
  - **Risk:** see section 7 on the register and `render.yaml`.
- **i. Pre-loading the examples (18 h).**
  - **Run 11:** already live; wrapped as a project, with no record changes.
  - **Spall example:** the 30 PDFs stored with the site (section 5); version 2's records imported as one reading per
    paper, marked as imported, with their offline dates and costs (not as live model calls); plan v2.1 as the locked
    plan; the dataset frozen; the result stored.
  - **Not loaded:** the JHU reference table.
  - **How:** a loader tested on a scratch database first; the live load on approval.
  - **Risk:** keeping an imported reading's date and cost distinct from live ones (as Stage B item 2 for the pilot).
- **Read-only access (8 h).**
  - **What it does:** the two example projects open without signing in. Every action that writes or spends asks for
    sign-in: "Re-run the test", "Re-read a paper", uploads and anything later added.
  - **The tests:** a test lists every route and fails if a writing or spending one answers without sign-in.
  - **Uploads:** never visible without sign-in.
  - **Process:** a safeguard change, with its own approval and second-model review.

## 2. The build order

**Merge 1, about 104 hours: the two finished examples.**
1. On approval: the PDF check changes (section 5) and migration 0011 (section 6).
2. Projects, the menu, the step bar, Home.
3. Pre-loading both examples: a scratch database first, the live load on approval.
4. Result and "Re-run the test"; Records and Papers, read-only.
5. Claim, Plan, Dataset and Export, with the step bar and headlines.
6. Read-only access without sign-in, as its own safeguard review.

**Merge 2, about 76 hours: the agent reading live.**
1. Reader version 2 in the worker: model-call records, the per-paper limit, stop, the access roles. Each is a
   safeguard review.
2. Reading with progress.
3. "Re-read a paper" and the comparison.
4. The caps from Render settings.
5. The light upload, with its keeping rule, and its CSV export.

| Merge | Work | Hours |
|---|---|---|
| 1 | a | 14 |
| | Home, Claim, Plan, Papers (read-only part), Records, Dataset, Result, Export, Help | 6 + 2 + 3 + 5 + 10 + 2 + 10 + 2 + 1 |
| | g, i, read-only access | 8 + 18 + 8 |
| | Shared work | about 15 |
| | **Merge 1 total** | **about 104** |
| 2 | e, light upload, h, Reading | 32 + 10 + 11 + 8 |
| | The rest of Papers and Export | 3 + 1 |
| | Shared work | about 11 |
| | **Merge 2 total** | **about 76** |

Merge 1 alone already makes a good demo: a grader opens either example without signing in and walks the eight steps.
Merge 2 adds the agent visibly at work, and a first use on a paper of the visitor's own.

**Not making merge 3 harder:**
- The project record has a "kind" field that can later take "build a dataset".
- Reader values are stored for any property.
- Readings are their own records.
- A review decision can later be added as its own append-only table without changing any of these.

## 3. The light upload: what it does, and how long uploads are kept

**What a signed-in visitor can do:**
1. Upload one PDF.
2. Choose a property from those with a reader profile. Today that is spall strength only, and the screen says so.
3. Tick the rights checkbox, then watch the Reading screen.
4. See the labelled records on the Records screen (read-only, with sources), and export them as a CSV.

There is no review, claim, plan or test. The upload uses the same reading job as a re-read and counts against the same
three caps.

**It is kept as a small project** ("Paper: <file name>", kind: uploaded paper), so the person can come back to it.

**Proposed keeping rule** (for the owner's decision, section 4):
- **Who sees uploads:** signed-in visitors only, never without sign-in.
  - Because the site has one shared password, every signed-in visitor sees every upload. The screen says so ("Papers
    uploaded here are visible to everyone with the site's password").
  - A per-person view would need personal accounts; that is not in scope.
- **How long:** 30 days.
  - After that a clean-up job deletes the PDF and its records. The project stays as a stub saying it was removed, and
    when.
  - The model calls stay in `model_call` (spending records are never deleted).
- **Limits:** a 20 MB size limit per file (the `document` table allows 50 MB; the live database has 1 GB of disk).
- **Never copied out:** uploads are never put in the repository or the public copy.

## 4. The decisions still owed, in the order they will be asked

Dropped since version 1:

| | Why it was dropped |
|---|---|
| Who may change the caps | Change 2: they are Render settings |
| Whether unreviewed values may enter a dataset | No review and no new datasets in merges 1 and 2 |
| Migration 0012 (review decisions and a settings table) | Not needed |

Still owed:

1. **Which reader goes on the site. Decided (owner, 2026-11-29): version 2 as frozen; no version 3 now.** Two
   conditions:
   - **Each known weakness (Stage B items 21 to 26) is named in plain words on the screen where it shows, chosen by
     code from the value's stored labels and fields, not written by hand.** What the stored values allow:

     | Item | Weakness | Can code choose it from the stored value? |
     |---|---|---|
     | 22 | The "steepest" slope is a middle-60% fit | **Yes**, from the stored location text "pixel measurement, steepest" |
     | 23 | A bulk speed printed in km/s left unconverted | **Yes**, from the labels "unit unverified" and "outside plausible range" |
     | 24 | A strain rate derived from a trace is an estimate | **Yes**, from the stored formula `strain_rate_from_unloading` (all 143 such values) |
     | 25 | Figure points not matched to their shots | **Partly.** An unmatched point carries "possible duplicate". A point matched to the wrong panel or inset (Paper 3 Fig. 6, Paper 18 Fig. 4c, Paper 8's inset) carries nothing that marks it |
     | 21 | A compressive or model strain rate taken as the strain rate | **No.** Version 2 stores no label for the kind of rate; the classification exists only in the post-hoc analysis |
     | 26 | The profile loader's two loose checks | **Not shown on any screen:** no value carries it |

     How to show items 21 and 25 is a decision still owed (decision 2b).
   - **A strain rate derived from a velocity trace is shown as an estimate wherever it appears:** Records, the side
     panel, the re-read comparison and the CSV export. This is display wording only, chosen from the stored formula.
     No stored value and no frozen code changes.
2. **The tags on the Records screen. Decided (owner, 2026-11-29): four tags.**
   - **C:** calculated or derived by code.
   - **F:** read from a figure, including by eye.
   - **A:** assumed or looked up (assumed room temperature, reference value).
   - **!:** needs a person's look: unverified, unit unverified, unit reinterpreted, readings disagree, cross-check
     disagrees, conflict, not strictly the field, outside plausible range, possible duplicate, range midpoint.
   - **No tag:** a printed value.
   - A value can carry two tags. Series value, alternate, the method labels and average slope show in the side panel
     only.

   Conditions:
   - **Possible duplicates are hidden from the table by default,** with a line saying how many are hidden and a
     control to show them. When shown, they carry "!". This is not yet on the Stage B list and is added to this
     plan.
   - **Series values are not rows in the main table.** A row is one shot or sample. A value the paper states once
     for a series is shown once, in a line above that paper's table ("Stated once for these shots: …"), and in the
     side panel of each shot that uses it. Its cell shows the value without a tag, so each row stays complete.
   - **Counts for the spall example, before the screen is built:**
     - 435 records shown; 406 possible-duplicate records hidden.
     - **All fields:** 2,743 values in rows (5,789 series values moved to the line above). No tag 1,852, C 467, A 182,
       F 89, **! 194 (7%)**.
     - **The mock-up's columns** (shot, material, spall strength, strain rate, temperature): 842 values in rows (615
       series values moved to the line above). No tag 631, A 120, F 44, C 14, **! 62 (7%)**.
     - The "!" share is well under one in five, so the tag marks exceptions. The labels behind "!" are mostly "unit
       unverified" (71) and "readings disagree" (70).
     - A value can carry two tags, so the tags add up to more than the values.
2b. **Showing weaknesses 21 and 25. Decided (owner, 2026-11-29): option A.**
   - **What it is:** a short, reviewed list of known affected values, kept as data. Each entry gives the paper, record,
     field, source, plain-words note and quote.
   - **How it shows:** code matches entries to stored values and shows the note on Records and in the side panel,
     marked "found after the read, in a later analysis". About 3–4 hours, in merge 1.
   - **Conditions:**
     - The owner sees the list (each entry's paper, record, field, note and quote) and approves the wording before it
       is merged.
     - The list covers only the 30 example papers.
     - An uploaded paper's Records screen shows one fixed line, chosen by code because the project is an upload: this
       reader does not check whether a strain rate is tensile, compressive or a model rate, and does not check that a
       figure point belongs to the right panel or inset.
3. **Keeping uploads. Decided (owner, 2026-11-29): option C, kept until deleted.**
   - **No clean-up:** no automatic deletion and no clean-up job.
   - **Who sees them:** anyone signed in sees every uploaded paper and its records.
   - **Deleting:** a signed-in visitor can delete an uploaded paper from its project page. It asks once for
     confirmation, removes the PDF and its records, and leaves a stub saying when it was removed. The model calls
     stay in the spending records.
   - **Limits:** the file size limit is the `document` table's existing 50 MB. There is no rights checkbox.
   - **Disk:** the Papers screen shows how much space uploads use against the live database's 1 GB disk, as
     information only.
   - This replaces section 3's proposal. It saves the clean-up job (about 2 hours) and adds the delete action and
     the space line (about 2 hours).
4. **The per-paper limit. Decided (owner, 2026-11-29): option A.**
   - **Start:** $3.
   - **Measure:** the first merge-2 rehearsal reads several papers fresh on a scratch database, including a
     figure-heavy one such as Paper 29, and reports the highest and the typical cost, and how many re-reads the $15
     total would then cover.
   - **Set:** the owner sets the live value in Render before anything goes live, and decides whether to raise the
     total.
5. **The caps and the register. Decided (owner, 2026-11-29): option B.**
   - **The register:** one entry holds the three starting values ($3 per paper, 3 per visit, $15 total) and says the
     live values are set in the Render dashboard.
   - **The site's own history:** at each start-up the site compares the three live values with the last ones it
     recorded and stores any change with its date. The table for this is added to migration 0011, and the /assumptions
     entry shows that history. About 3 hours, in merge 2.
   - **`render.yaml`:** the three settings stay out of it. The code uses its defaults until the owner sets them in the
     dashboard.
6. **The PDF check changes. Decided (owner, 2026-11-29): option B, by folder.**
   - **The rule:** any PDF under `data/papers/spall/` is allowed in both `tests/test_no_private_material.py` and
     `scripts/publish/scan.py`. The owner decides which papers go there; no listing or review per paper.
   - **The pattern:** `PaperN.pdf` comes out of the test's pattern and rule. The reference-table names stay in both;
     that rule is unchanged.
   - **The manifest:** every PDF in the folder gets its SHA-256 in `data/manifest.json`, and one command adds the
     hashes for any new PDFs placed there.
   - **The docstring:** the reader's docstring is reworded.
   - **Before anything is committed:** the public-copy scan runs on a throwaway local build that includes the 30
     PDFs, and any words it finds go to the owner, who decides each.
   - **Approval:** the exact diff of the two checks is shown to the owner before it is committed. They are safeguard
     changes.
7. **Migrations. Decided (owner, 2026-11-29): two.** 0011 in merge 1 with only what merge 1 uses; 0012 in merge 2,
   designed after the rehearsal. Each comes to the owner for approval when its merge starts. Migration 0011's text
   is in `stage_b_merge1_plan.md`, appendix A.

## 5. The 30 spall PDFs: storage, and what blocks them today

**Simplest storage:** the 30 PDFs under `data/papers/spall/`, with their SHA-256 in `data/manifest.json`.
- **How they reach the site:** the deployed image already carries `data/` (the MPEA and Texas A&M files, checked by
  hash), so the site can re-read a paper from its own image. Nothing goes into the 1 GB database.
- **Size:** 97 MB in all, the largest 11 MB, under GitHub's 100 MB limit per file.

**What blocks them today** (each change on the owner's approval):

| File | What blocks the PDFs | The change |
|---|---|---|
| `tests/test_no_private_material.py` | Its rule "No paper of the kind the final phase reads (PaperN.pdf) … anywhere in the folder", the pattern `PRIVATE_NAMES` (which refuses any `PaperN.pdf`), and its reviewed-documents list | Take `PaperN.pdf` out of the pattern and the wording, keeping the reference-table names; list the 30 paths |
| `scripts/publish/scan.py` | `KNOWN_DOCUMENTS` reports any unlisted document; the scan also checks each PDF's text against the outside forbidden list | Add the 30 paths. A forbidden literal in a paper's text, if any, would need the owner's decision |
| `scripts/check_runtime_image.py` | Not a block | The 30 files added to the manifest |
| `CLAUDE.md` | Nothing blocks the PDFs | — |
| `hypocurate/reader/__init__.py` | Its docstring says papers live outside the repository (text, not a check) | Reworded |

The JHU reference table stays out.

## 6. The database: one migration (on the owner's approval before it is written)

**Migration 0011, projects and readings:**
- **New tables:**
  - **project:** kind (example, uploaded paper; later others), property, title, the current step, links to its claim
    and runs, whether it is an example, and the date an upload's papers were removed.
  - **project_paper:** which documents belong to a project.
  - **reading:** one per reading of one paper (first read, re-read or imported), with the five stages and their
    status, spending and its limit, and who stopped it and why.
  - **reader_record** and **reader_value:** values for any property, with field, text, value, unit, source tag,
    labels, quote, page, figure, measurement, and which one is used.
- **Changed tables:**
  - `document`: new allowed values for an uploaded paper and an example paper.
  - `model_call`: a link to its reading, so each request's cost counts against its paper.
- **cap_value_seen** (decision 5): each live cap value with the date the site first saw it.

**No migration 0012:**
- The caps are Render settings, so there is no settings table.
- There is no review in scope, so there is no review-decision table.

## 7. Points on the three changes

1. **The light upload:** no objection. The keeping rule is proposed in section 3. With one shared password, uploads
   cannot be private to the person who made them.
2. **The caps as Render settings:** no objection. Three things go with it:
   - **The register (rule 11):** a value changed in Render's dashboard does not pass through the register and its
     history. Proposal: the register records the three starting values and says the live values are set in Render
     and shown on the site. A change in Render is then not a "changed default" in the register's sense. This needs
     the owner's agreement (decision 5).
   - **`render.yaml` (rule 10):** if the three settings are declared in `render.yaml`, that change needs the owner's
     review, and they must be declared without values, so that Render's Blueprint sync never overwrites what the owner
     set in the dashboard. Leaving them out of `render.yaml` altogether also works; the code then uses its defaults
     until they are set.
   - **Restarts:** changing a setting in Render restarts the services.
   - **$2 per paper is probably too low.** Version 2's own calls cost $0.36 to $1.60 per paper on the held-out read,
     with velocity traces reused from Stage A; a fresh re-read reads the traces again. My estimate is $1 to $2.50, and
     up to about $3 for figure-heavy papers such as Paper 29 (UNVERIFIED: never measured end to end).
     **Recommendation: $3 until the first rehearsal reads give the real figure,** then set it from the measurement.
     A reading that hits the limit stops with the stages it finished.
3. **Fewer screens:** no objection. With the Spending page gone, the caps and what is left show on the Papers screen.
   The upload card says which properties have a reader profile.

## 8. The Stage B list (`docs/sprint2/post_pilot_list.md`): what merges 1 and 2 cover

**Covered:**

| Item | How |
|---|---|
| 7: cost per paper across readings | The per-paper limit and the total |
| 8: the pipeline view | The Reading screen |
| 14: plausible ranges | Already in profile v2.1; carried by version 2 |
| 15: a hard stop at the approved amount | The per-paper limit |
| 19: read twice, cost shown | Reading stages 1 and 2 |
| 20: the number parser | Version 2's corrected parser |
| 27: pooled connections at the suite's shutdown | Worth fixing in merge 1 |

**Partly covered:**

| Item | What is and is not covered |
|---|---|
| 4: error reasons on failed calls | Natural when the reader writes `model_call` rows; not in the hours |
| 21 to 26: the reader's known weaknesses | Only if a version 3 is chosen (decision 1) |

**Left:**

| Item | Why |
|---|---|
| 12 and 13 (grain-size names in storage and the access layer) | Needed only for "Test a claim" on a new project (merge 3) |
| 1, 2, 3 | The pilot's lineage, import time and re-report tests |
| 5 | The survivor default |
| 6 | A full second-model review of a branch |
| 9 | The H2 bundle |
| 16 | The figure tool, version 2 |
| 17, 18 | Images and digests: a practice |

## 9. Where the images and the written description disagree (owner, 2026-11-29: all corrections accepted)

1. **Result's cautions** are chosen by code from the run's flags; the image's third caution, which was wrong for run
   11 (the extracted papers added one record: 77 against 76), is dropped.
2. **The Result plot** is drawn from run 11's 77 records.
3. **The re-read cost text** comes from measured costs and the per-paper limit.
4. **The Records tags** for assumed and reference values: decision 2.
5. **Home** shows the two "Start your own" cards in the image; in this scope, only uploading a paper is offered until
   merge 3 is decided.

## 10. Model spending for testing merges 1 and 2

- **Most tests use the local stub** and cost nothing. Merge 1 makes no model call.
- **Real calls for merge 2:**

  | | Estimate |
  |---|---|
  | About 8 full reads on scratch databases (the five stages, stop, the limit, the comparison, the first fresh-read measurement) | about $12–16 |
  | Two uploads of new papers | about $4 |
  | Two re-reads on the live site after the deploy, on approval | about $4 |
  | **Total** | **about $20–24** |

  A hard stop of $25 is proposed.
- **Where it is counted:** these calls are counted in the site's `model_call` records and its $50 monthly cap. About
  $36 is left on the Stage A ledger, if the owner prefers to count development calls there.
- **Visitors' re-reads and uploads** (the $15 total) also count against the $50 monthly cap.
