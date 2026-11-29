# Stage B, merge 1, step 9: reading the examples without signing in (stop 3)

Version 5, 2026-11-29. Branch `stage-b-estimate`, not pushed. Version 1 was commit aa580a9, version 3 commit
6e61fb3, version 4 commit 006b52e; version 4 added section 9 (the changes after the second-model review of version 3)
and corrected sections 2, 3, 5 and 8. Version 5 corrects the record after the review of the merge 1 packet (owner,
2026-11-29): finding 3 approved, finding 10 added, finding 1's claim narrowed, finding 2's consequence stated, the
observed answers to HEAD, section 8's timing marked historical, and the test counts reconciled (section 9). The commit this version describes, and the whole suite's result on it,
are in the merge packet (stop 5), where this note is reviewed again with the rest of merge 1. A change to a safeguard
(who can reach which page).

## 1. What the owner decided

Decision 1, option A (2026-11-29): the example projects can be read without signing in. Anything that writes or
spends still needs the password.

## 2. What changed

**One rule, in one place** (`hypocurate/web/app.py`, the `require_login` middleware). Before, only `/login`,
`/health` and files under `/static/` were open, and they still are (each was open before this step and is unchanged by
it; section 9 checks that none carries private content). Now these are also open, for GET. HEAD is let through to these
exact addresses too (`OPEN_READ_METHODS`), and the routes, which declare GET only, answer it with 405 and an empty
body; section 9 gives the observed answers:

| Address | What it shows |
|---|---|
| `/` | Home: the two examples with their result |
| `/projects` | The list of projects |
| `/help` | The explanations from the glossary |
| `/assumptions` | The assumptions register (already in the public copy of the repository) |
| `/projects/<slug>` and `/projects/<slug>/<step>`, for the eight steps | One published example, step by step (section 9) |
| `/projects/<slug>/export/records.csv` | The example's records as a CSV, stored at load (section 9) |

The settings are `OPEN_READ_METHODS`, `OPEN_READ_PATHS` and `OPEN_PROJECT_PATH`, which is an exact pattern. Every
other address needs sign-in as before, and so does every method other than GET and HEAD on the open addresses (HEAD
reaches the route there and is refused with 405; section 9). That includes:
- the re-run (`POST /projects/<slug>/rerun`);
- the run, query, review, sources and agents pages;
- the grain-size run's own addresses, its workbook included (its CSV is served at the project's address from version 3).

**What a visitor who has not signed in sees:**
- "Reading without signing in" and a sign-in link, where the signed-in name would be;
- no spending line;
- instead of the re-run button, "Sign in to re-run the test";
- the run and query numbers on the grain-size example as plain text, with "sign in to open", not as links.

**What the open routes do:** each one only reads the database. None writes, calls a model, or starts work.

## 3. Tests (27)

`tests/test_web_open_pages.py`:
- **Every route is walked.** What it enumerates: every route in the built app's route table (`app.routes`), with each
  method that route declares, HEAD aside; the `/static` mount is skipped, and the framework's own documentation routes
  are switched off in the app (`docs_url`, `redoc_url` and `openapi_url` are None), so there are none to walk. Each is
  requested once with sample parameters, and the set of route-and-method pairs that answer without sign-in must equal
  a fixed list written in the test itself, not read from the production rule. Methods a route does not declare are
  covered by a separate test (section 9). The claim is that, at the commit named in the merge packet, the walked
  inventory matched that list; a later handler at an already-open address is not caught by this test.
- **Nothing is written.** Each open page is read without signing in, and the row count of every table in the
  database is the same before and after.
- **Writes still need sign-in.** POST, PUT and DELETE on project addresses, the re-run, the run and query pages, and
  an export that is not on the list all send the visitor to sign in, and no result row is written.
- **No action is offered.** Read without signing in, the Result page has no re-run form and no spending line. Signed
  in, it has both.
- **The address pattern is exact.** It matches only the eight steps and the CSV. Tested against near misses:
  `/rerun`, `/export/workbook`, a trailing slash, an extra part, capital letters, `..`, and an encoded slash.

`tests/test_login.py` gains 11 lookalikes of the open pages, such as `/projectsx`, `/projects/`, `/helpx` and
`/assumptions/x`. Each must send the visitor to sign in.

**Mutation checks:**
- Adding `/runs` to the open list fails the route walk.
- Widening the CSV pattern to any `/export/<name>` fails the pattern test and the writes test.

## 4. Existing tests changed because the decision changes them (for the owner to confirm)

- **`tests/test_help.py::test_the_help_page_needs_the_login`** is now `test_the_help_page_is_open_without_signing_in`.
  Help was sign-in only; under the decision it is open.
- **`tests/test_login.py::test_pages_redirect_to_login_when_signed_out`** listed `/`, which is now open. It lists
  `/queries` instead, beside `/anything` and `/runs/1`.
- **`tests/test_login.py`'s sign-in page.** The session tests need a page that requires sign-in and reads no
  database. That was `/assumptions`, which is now open. It is now `/agents`, which needs sign-in and reads nothing:
  - signed in, it sends the visitor on to `/agents/planner`;
  - not signed in, it sends them to sign in.

  The tests check where it sends the visitor, which is stricter than checking the status code alone. The check that
  no page shows the password still reads `/assumptions`, with the signed-in menu.

- **`tests/test_assumptions.py::test_the_page_needs_the_login`** is now
  `test_the_page_is_open_to_reading_and_its_lookalikes_need_the_login`. The register is open to reading, and
  `/assumptions/`, `/assumptions/x` and a POST still send the visitor to sign in. (Found by the whole suite after the
  first version of this note.)

No test was skipped or deleted, and no tolerance was widened.

## 5. What this does not claim

- **Reading is not rate-limited.** An open page reads the database each time it is asked for. The Records page runs
  a handful of queries over at most 841 records.
- **The Codespace preview is not public.** Its forwarded port asks for the owner's GitHub sign-in, so the open pages
  can be seen there only by the owner. On the live site they will be open to anyone.
- **The threat model for agents is unchanged.** The access layer guards agents' data, and this change does not touch
  it. It does add an anonymous exposure for people: anyone can read the two published examples, load the database
  with page reads (no write, no model call), and download each stored CSV (the grain-size one is 2.3 MB per download);
  and a project published by mistake would be readable. The published list (section 9) limits the last to the two
  slugs named in code.

## 6. Open question for the owner (answered; see section 8)

In version 1 the grain-size example's CSV and workbook came only from its run's pages, which need sign-in. The owner
decided (2026-11-29): open the CSV at the project's own address, under the same kind rule; open no run address; keep
the workbook sign-in only for now, and decide on it with caching after this review.

## 7. Still to do in merge 1

Done: the register entries `open_pages_without_sign_in`, `open_pages_run_and_query_numbers` and `open_records_csv_stored` are
in `hypocurate/assumptions.json` (rule 11).

## 8. Change required with the owner's approval (version 2)

The owner approved step 9 (option A), including the four changed tests in section 4, with one change before the merge.
In version 1 the open rule matched the address pattern for any slug. In merge 2 an uploaded paper becomes a project, and
uploads are for signed-in visitors only, so the rule now depends on the project, not only on the address.

- **The rule.** Without sign-in, a project's pages and CSV open only when every version of its slug is of a kind in
  `OPEN_PROJECT_KINDS` (`hypocurate/web/app.py`), which holds only `example`. The middleware asks the database
  (`hypocurate.projects.view.open_to_all`) only for a visitor not signed in, and only for an address that matches the
  pattern. One version of another kind closes the whole slug, earlier versions included.
- **Same answer for missing and closed.** A slug that does not exist and a slug that needs sign-in both send the
  visitor to sign in. The test compares the status, the location, the body and the set of header names (the date
  aside) at the project, a step and the CSV; it does not compare timing, and this note makes no claim about timing.
  From version 4 an unlisted slug is refused before any database lookup (section 9). Signed in, a missing slug still
  answers "not found", as before.
- **The lists.** Without sign-in, Home and the projects list show only projects whose every version is an example.
  Signed in, they show every project.

**Tests (16 more, in `tests/test_web_open_pages.py`).** Each test's own database does what merge 2 will: the kind
rule is removed and one loaded project is changed to the kind `uploaded`.
- Every one of that project's ten addresses (the project, its eight steps and its CSV) sends a visitor who has not
  signed in to sign in, with GET and with HEAD. Signed in, each one reads as before, so the kind alone turns the
  visitor away.
- An example beside it stays open at all ten addresses.
- A missing slug and the uploaded project answer identically, at the project, a step and the CSV.
- Neither Home nor the projects list shows the uploaded project without sign-in. Signed in, the projects list does.
- A slug whose first version is uploaded and whose second is an example is closed at every address, including
  `?version=2`, and absent from both lists.

**Mutation checks:**
- If every kind opens, 14 tests fail.
- If a missing slug opens, 3 tests fail (it answers "not found", not sign-in).
- If the lists are not filtered, 3 tests fail.

The register entry for the open pages names `OPEN_PROJECT_KINDS` too (step 10, same merge).

### The grain-size example's records CSV (owner, 2026-11-29; version 3)

- **What opens.** `/projects/<slug>/export/records.csv`, already on the open list, now also answers for an example
  tested by a site run (the grain-size example). It serves that run's records CSV, the same bytes as
  `/runs/<id>/records.csv`, built by the same function (`workbook.records_csv`). Before, that address answered "not
  found" for such a project. No run address is opened: `/runs/<id>`, `/runs/<id>/records.csv` and
  `/runs/<id>/workbook` still need sign-in. The kind rule applies unchanged.
- **The Export step.** The CSV is linked for every visitor, at the project's address. The workbook is linked only
  signed in; a visitor who has not signed in reads "Sign in to download the workbook."
- **Size and time** (historical: version 3 built the CSV on each request; since section 9's finding 5 the address
  serves the bytes stored at load and builds nothing). On the preview the grain-size CSV is 2.3 MB (every record the run kept, from both sources) and
  takes about 0.6 s per fetch, against 0.4 s for the spall CSV. It is not cached (section 5: reading is not
  rate-limited).
- **The workbook, for the owner's later decision.** Built on the preview from the same run, it takes 10.4 to 12.7 s
  per build (four builds; 390 KB). It is built afresh on every request. That is why it stays closed until the decision
  on caching.

**Tests (4 more).** These use a completed site run and an example project tested by it:
- the CSV opens without sign-in, its bytes equal the run's CSV read signed in, and its file name is the project's;
- the run's page, CSV and workbook, and `/projects/<slug>/export/workbook`, still send the visitor to sign in;
- the Export step links the CSV for everyone and the workbook only when signed in, with the sign-in sentence otherwise;
- the CSV closes when the project's kind is not `example`.

**Mutation check:** if the address does not serve the run's CSV, the first test fails.

## 9. After the second-model review of version 3 (owner's decisions, 2026-11-29)

The review's verdict was "do not approve": it found no demonstrated hole and asked for stronger guarantees. The owner
decided each finding; all of it is done in merge 1. Version 5 corrects this section's record after the review of the
merge 1 packet (marked "version 5" below).

**Findings 2 and 6: a published list, checked first; failing closed.**
- `OPEN_PROJECT_SLUGS` (`hypocurate/web/app.py`) holds the two examples, `grain-size-fcc-run-11` and
  `spall-strength-30-papers`. Without sign-in a project opens only if its slug is on that list AND every version is of
  the kind `example`. The list is checked before any database connection, so an unlisted slug costs no lookup. Home,
  the projects list and both CSVs follow the same rule.
- The database check (`view.open_to_all`) runs with a statement time limit (`OPEN_CHECK_TIMEOUT_MS`, 2 s) inside an
  overall limit (`OPEN_CHECK_SECONDS`, 3 s). If it fails or is slow, the answer is 503 with one fixed sentence
  (`OPEN_CHECK_FAILED`): no project content, and no handler runs. The slug lookup uses the unique index on (slug,
  version). The pool's own wait for a free connection is not shortened; the overall limit bounds what the visitor sees.
- An unknown or missing kind is closed.
- *Version 5, the consequence stated:* a new version under either published slug, if every version of that slug is an
  example, is public as soon as its load commits. The live-load steps say so, and the load's confirmation prints
  "public at once when loaded: yes" for each published slug before the owner types yes.

**Finding 1, the light version.** Each open handler and both lists fetch a project's versions in one query and check
the kind of every version they fetch, the one about to be shown included, and answer as closed if any is not an
example. A private version committed between the middleware's check and the handler is therefore seen by the
handler's own query. Everything else a page reads is keyed by that version's own id, and the project tables are
append-only, so a row a page reads cannot be updated or deleted under it.
*Version 5, the claim narrowed:* the database does not stop a new row being inserted later under an already loaded
version (a new reader record under an existing reading, say). What prevents it is that only the loader writes papers,
readings, records, values, the stored result and the stored file, and it writes them only for the versions it creates,
inside the load's single transaction. A re-run is the one row added to an existing version afterwards, by design
(`project_result` of kind `re_run`, beside the stored result, never replacing it).

**Finding 5: the CSVs are built once, at load.** Each example version's records CSV is built when the version is
loaded and stored in a new append-only table, `project_file` (migration 0011; the database checks the name, the size
and that the SHA-256 is of the bytes). The open address serves those bytes after the access check, never from
`/static/`, and never rebuilds; a missing file answers as closed. `hypocurate examples check-files` compares every
stored file with a fresh build, for the rehearsal; the grain-size file's first line names the code version that built
it, so a build by a later commit differs on that line only. The workbook is not stored and stays sign-in only.

**Finding 4: open pages change nothing.** Every open address is read without sign-in with the database refusing writes
(every transaction read-only) and with the model, dispatch, orchestrator, re-run and spending clients replaced by ones
that fail the test if called. The query parameters the open handlers read are, by inspection of `hypocurate/web/app.py`:
the register's `review`, Help's `q`, and a step's `version`, `paper`, `value` and `duplicates`. Each is exercised with
a good and a bad value, and a test fails if an open handler takes a parameter not on that list. OPTIONS, PATCH, POST,
PUT, DELETE and TRACE on every open address of an open example, and GET and HEAD on every trailing-slash address,
send the visitor to sign in, redirects not followed. This found one bug, fixed: `?paper=` naming a paper the project
does not have crashed the Records step (500); it is now 404.

**Finding 8: no private value reaches an open page.** The test data hold distinctive private values: a sign-in name
(stored with a re-run), a spending total, a reviewer's name and note on another query, and an uploaded project's title,
shot label, value, quote and material. None appears in the body or headers of any open page or export, Home's
summaries and the signed-out menu included, nor in the answers to an invalid version, a parameter naming another
project's value, `/login`, `/health`, `/static/style.css` or a closed address. The test first checks that each value is
visible signed in, so its absence is not an accident of the data. This found one leak, fixed: the Result step listed
each re-run with the name of the person who ran it, also to visitors not signed in; the name is now shown signed in
only. The owner decided that the run and query numbers stay as plain text (register `open_pages_run_and_query_numbers`).

**Finding 3: what each CSV publishes** (approved by the owner on 2026-11-29: both CSVs' contents as listed here,
including the five rows below that say "accepted by K. El-Awady (AI-assisted review: ChatGPT; adjudication:
Claude)"; register `open_records_csv_contents`). Both are scoped to their own example: the spall CSV to the
version's own readings (841 rows, all of that version's records), the grain-size CSV to the run's own records (1,550
rows, every one with `extraction_run_id` = the example's run).
- *Spall* (29 columns): `paper`, `doi`, `shot`, `possible duplicate`, then for each of `spall_strength`, `strain_rate`,
  `initial_temperature`, `material` and `experiment_type`: the value, its unit, tags, labels and source. No person's
  name.
- *Grain size* (the run's records CSV, 86 columns): `record`, `source`, `item`, `alloy`, `kind of data`,
  `paper reference`, `paper DOI`, `source document`, `value provenance`, `link provenance`, `extraction method`,
  `compilation match`, then each harmonised field with its unit, status and citation, `values as reported`, `used in
  the test`, `eligible`, `rule`, `flags`, `sensitivity sets`. **It holds a person's name:** in 5 of its 1,550 rows (the
  pilot's extracted records), `link provenance` and `values as reported` say "accepted by K. El-Awady (AI-assisted
  review: ChatGPT; adjudication: Claude)". No sign-in name, and nothing from outside its own run.

**Finding 10: the existing tests changed** (version 5; it was left out of version 4). The review found the four
existing test changes of section 4 justified and asked for nothing. Nothing was changed for it.

**Findings 7, 9 and 11: wording.** Sections 2, 3, 5 and 8 are corrected: what the route walk enumerates and that its
claim holds for the reviewed commit; no claim about timing, and which response fields are compared; the anonymous
exposure stated; the reviewed commit and its suite result recorded in the merge packet.

**Your view on finding 1** (the owner asked): no real gap remains for the open pages. The check that decides what is
shown and the fetch of what is shown are one query, and what a page reads after it hangs off that version's id in
append-only tables. One narrow case remains: the Home and projects list cards are built project by project, so a list
read while a new version of one example is being loaded can show one card from before the load and another from
after. Both are public examples either way.

**HEAD, observed** (version 5; the preview at this version, without signing in):

| Request | Answer |
|---|---|
| HEAD on a published example's address or step (`/projects/spall-strength-30-papers`, `…/result`), and on `/` and `/help` | 405, empty body |
| HEAD on a slug that does not exist or is not published (`/projects/no-such-project-x`) | 303 to `/login`, empty body |
| HEAD on a trailing-slash address (`/projects/spall-strength-30-papers/`) | 303 to `/login`, empty body |

Neither answer carries content. They are two different answers: an open address lets HEAD reach its route, which
refuses it; any other address sends the visitor to sign in. Version 4's sentence that every method other than GET
needs sign-in on the open addresses was wrong for HEAD; section 2 is corrected.

**Tests.** `tests/test_web_open_pages.py` grows from 47 to 78 collected tests (14 to 33 test functions) at version 4
(commit 006b52e); stop 4 added one (the grain-size re-run box: 79 at b09c2d4, the number in packet version 1); the
review of the packet added one (the comparison's wording: 80 at this version);
`tests/test_migrations_step0011.py` and `tests/test_example_bundle.py` gain one each. Mutation checks: no list check (1
test fails), no handler check (5), a failed check not caught (4), a route that rebuilds the CSV (3), an open page that
writes (2), the re-run's name shown to everyone (1).
