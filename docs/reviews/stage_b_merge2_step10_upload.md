# Stage B merge 2, step 10: the light upload

Version 2026-12-02 v1. Branch `stage-b-merge2`. For the owner, and for the second model's review with the merge's
packet. No model was called; nothing was spent. The practice run below used the practice client (no key in its
environment).

## 1. What a signed-in visitor can do now

1. **Upload.** On the spall example's Papers screen, a card "Add your own paper": choose one PDF, then "Read this
   paper". The card names the property (spall strength, the only property with a reader profile today), the limit
   (PDF only, up to 50 MB), that the reading counts against the same caps as a re-read, and that an uploaded paper is
   visible to everyone who signs in with the site's password until someone deletes it. Nothing to tick.
   **Corrected 2026-12-03** (the second model's review of the merge 2 packet, paste 2): Before creating any database rows, the site requires a nonempty .pdf file within the size limit whose bytes start with %PDF-. An accepted file can still be unreadable. If it cannot
   be opened, or has no pages, its reading fails before any request is sent (commit after the pause switch).
2. **Watch it read.** The upload becomes a project of its own, "Paper: <file name>", with four steps: Papers,
   Reading, Records, Export. It opens on its Reading screen, the same live screen as a re-read, saying "Reading
   <file>" and "The paper is read once, by reader version 2 as frozen", with no comparison (there is nothing stored to
   compare with).
3. **See its records,** read-only with their sources and tags, the side panel and the figure crop as for a re-read,
   and the fixed line: "This reader does not check whether a strain rate is tensile, compressive or a model rate, and
   does not check that a figure point belongs to the right panel or inset."
4. **Export a CSV,** the same columns as the example's records CSV, built from the upload's own reading.
5. **Delete it.** "Delete this upload" on its Papers screen asks once ("Delete <file>? This deletes the PDF and its N
   records for everyone …"). The delete writes the removal row and deletes the PDF, paper, reading, records and values
   in one transaction; the project row stays as the stub ("<title> was deleted on <date> at <time> UTC by <name>. Its
   PDF and its records are gone; the cost of its reading stays in the spending records."). The reading job, its events
   and its model calls stay. While the upload is being read, the delete is refused (the page says so; the database
   refuses it too).
6. **The disk line** on the card: "N uploaded papers take X of the database's 1 GB disk (information only)." The card
   lists the uploads (file, size, who, when, reading state).

Signed out, none of this shows: the card is absent, uploads are not listed anywhere, and every upload address sends
the visitor to sign in (the open rule's kinds and published slugs, unchanged). The upload and delete addresses are
not open addresses and need the form's token.

## 2. Where it differs from the plan or the mock-ups

| What | Plan or mock-up | Built | Why |
|---|---|---|---|
| Files per upload | Mock-up: "Drop PDF files here", "Choose files", "Read these papers" | One PDF, a plain file chooser, "Read this paper" | The plan and decision 3: "uploads one PDF". No drag-and-drop area |
| Rights checkbox | Mock-up shows one | None | Owner's decision of 2026-11-29: nothing to tick |
| Home's card for uploading | The estimate (Home): below the two examples, one card saying what a signed-in visitor can do, read a paper of their own; the two "Start your own" cards of mock-up 1 wait for merge 3 | Not built in step 10 | Missed here; added at the start of step 11 |
| Where uploads are listed | Not specified | On the card (Papers screen) and under "Uploaded papers" on the projects list, deleted ones marked; not on Home | Home keeps its two example cards |
| The CSV | The examples' CSV is stored at load and never rebuilt on a request (merge 1, review finding 5, for open pages) | An upload's CSV is built from its reading when asked for | Uploads are never open; there is no load step to store it at |
| Pages | The Papers table has a Pages column | "—" for an upload | The web service checks only size, first bytes and name; it loads no PDF library (the web-isolation test) |
| The visit's cap | "Counts against the same three caps" | Re-reads and uploads count together under one per-visit cap; an upload refused by it says so in its own words | The cap counts reading jobs per sign-in, whatever their kind |
| File name | — | Folders removed, whitespace runs made one space, cut to the database's 200 characters keeping ".pdf"; must end in .pdf | The database's file-name rule |
| Size words | — | Binary units (50 MB = 50 × 1024 × 1024 bytes, the limit as set; 1 GB = 1024³) | So the limit reads "50 MB", not "52.4 MB" |
| The disk line | "How much disk uploads use" | The uploads' PDFs only, not their records' rows | The PDFs are nearly all of it; the line is information only |
| Known-issues notes | The examples' reviewed notes | Never on an upload (its label is a file name); the fixed line instead | Decision 2b |

## 3. The practice run, end to end (scratch database `hc_m2_preview`)

Script `~/hc-work/stage-b/step10_practice.sh`; each page's text saved in `~/hc-work/stage-b/step10_practice/`.
A local web service from this branch, signed in with a throwaway password made in the script (never shown or
written); paper 28's PDF (3.3 MB) uploaded through the card; the worker run once with the practice client.

| Step | What it showed |
|---|---|
| Upload | 303 to the new project's Reading screen (`upload-d71c49cbfb9d`, job 6) |
| Reading, queued | "Reading Paper28.pdf: waiting to start", the five stages waiting, $0.00 of a $3.00 limit, Stop this reading |
| Reading, finished (52 s) | "Practice reading: no model was called"; stages 1 and 2: 4 values; 2 figures found, none read (practice answers); 2 records; "See its records" |
| Papers | Paper28.pdf, 3.3 MB, uploaded by step10-practice, Read; links to the reading and records; Delete this upload |
| Records | The fixed line; 2 practice shots with their values and tags |
| CSV | `hypocurate-upload-d71c49cbfb9d-records.csv`, a header and 2 rows |
| Card after | Lists Paper28.pdf; "1 uploaded paper takes 3.3 MB of the database's 1 GB disk (information only)." |
| Delete | The confirmation, then 303 to the stub |
| Stub | "This uploaded paper was deleted." and the sentence with the date, time and name |
| Signed out | The upload's records: 303 to /login |
| Database after | No PDF, no paper; the removal row by step10-practice; 16 events kept; 0 model calls (practice) |

The practice values store the text "None" as a unit, which the screens and CSV show. Only the practice readings
have it (checked: none of the step 9 readings or the stored ones); the practice client is outside this step.

## 4. Tests

New, `tests/test_uploads.py` (23 cases), written before the code (the file failed at collection: no upload module):
the card signed in and not signed out; the project, PDF, paper and queued first reading; four refusals with their
words and nothing stored; the size limit before anything is stored; the file-name rule; the visit's cap counting
uploads; sign-in and the form token; only the spall example takes an upload; four steps and opening on the reading;
the Reading screen's words and no comparison; the records with the fixed line (and not on the example) and the side
panel; records before the reading finished; the CSV from its own reading; signed out, closed and never listed;
listed signed in, not among Home's examples; the delete with its confirmation, stub, kept events and calls, and
marked on the projects list; refused while being read; only an upload can be deleted, with the form token; the disk
line and the size words.

**Changed existing tests:**
- `tests/test_assumptions.py`: `upload_keeping_and_removal` taken off the pinned set of partly applied entries; step 10
  applies it fully (its pending part was "the upload page and the delete action (merge 2, step 10)").

**Mutation checks** (each reverted): no cap check on an upload (1 fails); no fixed line (1); no being-read guard in
code, leaving only the database's (1); records not deleted (1); no removal row (2); the card shown signed out (2).

**Kept as they were:** the merge 1 open-page tests first failed because I had dropped non-example projects from the
signed-in projects list; the list is back to every project (examples as cards, others under "Uploaded papers"), and
only Home filters to examples.

## 5. What it touches

- New: `hypocurate/projects/uploads.py`, `hypocurate/web/templates/upload_remove.html`, `tests/test_uploads.py`.
- Changed: `live.py` (the cap check and the job insert shared by re-reads and uploads, unchanged in behaviour; the
  Reading screen says "Reading" for an upload), `view.py` (an upload's steps, facts and headlines), `records.py` and
  `steps.py` (counts and CSV for one reading), `app.py` (the routes), `project_step.html`, `_reading_state.html`,
  `projects.html`, the register entry `upload_keeping_and_removal` (now applied: the disk figure, the fixed line and
  the file-name limit as settings; its earlier wording in its history).
- Not touched: migration 0012 and every database rule, the access layer and the reading process (already reading an
  upload's stored bytes since step 7), the reader, the caps' values. Merge 1's screens for the examples are unchanged
  except Home, which now shows examples only.
- Safeguards: none changed. The open rule's kinds and published slugs are unchanged; the delete uses migration 0012's
  approved exception as written.

## 6. Open

- Home's card for uploading: step 11.
- Line 9 (the paid upload of paper 28) waits for your go.
- Whole suite: 3646 passed in 53:09.
