# Stage B, merge 1, step 9: reading the examples without signing in (stop 3)

Version 3, 2026-11-29 (version 1 was commit aa580a9; section 8 is new in version 2, its last part in version 3). Branch `stage-b-estimate`, not pushed. For the owner's approval and a
second-model review: this is a change to a safeguard (who can reach which page).

## 1. What the owner decided

Decision 1, option A (2026-11-29): the example projects can be read without signing in. Anything that writes or
spends still needs the password.

## 2. What changed

**One rule, in one place** (`hypocurate/web/app.py`, the `require_login` middleware). Before, only `/login`,
`/health` and files under `/static/` were open. Now these are also open, **for GET only**:

| Address | What it shows |
|---|---|
| `/` | Home: the two examples with their result |
| `/projects` | The list of projects |
| `/help` | The explanations from the glossary |
| `/assumptions` | The assumptions register (already in the public copy of the repository) |
| `/projects/<slug>` and `/projects/<slug>/<step>`, for the eight steps | One example project, step by step |
| `/projects/<slug>/export/records.csv` | The example's records as a CSV (the grain-size example's from version 3, section 8) |

The settings are `OPEN_READ_METHODS`, `OPEN_READ_PATHS` and `OPEN_PROJECT_PATH`, which is an exact pattern. Every
other address needs sign-in as before, and so does every method other than GET on the open addresses. That includes:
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
- **Every route is walked.** The test goes through every route the app has, with every method, and checks that
  exactly the listed addresses answer without sign-in. A route added later is closed unless it is put on the list on
  purpose.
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
- **The threat model is unchanged.** The access layer guards agents' data; this change is about people reading pages.

## 6. Open question for the owner (answered; see section 8)

In version 1 the grain-size example's CSV and workbook came only from its run's pages, which need sign-in. The owner
decided (2026-11-29): open the CSV at the project's own address, under the same kind rule; open no run address; keep
the workbook sign-in only for now, and decide on it with caching after this review.

## 7. Still to do in merge 1

The register entry for the open pages goes in with step 10's register entries, in the same merge (rule 11).

## 8. Change required with the owner's approval (version 2)

The owner approved step 9 (option A), including the four changed tests in section 4, with one change before the merge.
In version 1 the open rule matched the address pattern for any slug. In merge 2 an uploaded paper becomes a project, and
uploads are for signed-in visitors only, so the rule now depends on the project, not only on the address.

- **The rule.** Without sign-in, a project's pages and CSV open only when every version of its slug is of a kind in
  `OPEN_PROJECT_KINDS` (`hypocurate/web/app.py`), which holds only `example`. The middleware asks the database
  (`hypocurate.projects.view.open_to_all`) only for a visitor not signed in, and only for an address that matches the
  pattern. One version of another kind closes the whole slug, earlier versions included.
- **Same answer for missing and closed.** A slug that does not exist and a slug that needs sign-in both send the
  visitor to sign in, with the same status, location, headers and body, so the answer does not show which projects
  exist. Signed in, a missing slug still answers "not found", as before.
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
- **Size and time.** On the preview the grain-size CSV is 2.3 MB (every record the run kept, from both sources) and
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
