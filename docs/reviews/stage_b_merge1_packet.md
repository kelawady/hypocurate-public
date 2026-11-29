# Review packet: Stage B, merge 1 (the example projects) to main

Version 1, 2026-11-29. Branch `stage-b-estimate`, final code commit `b09c2d4` (not pushed; the commit that adds this packet changes documents only). For the owner's go (stop 5)
and the second-model review. Plan: `docs/sprint2/stage_b_merge1_plan.md` (12 steps, approved 2026-11-29).

## 0. What this packet covers

Merge 1 puts two finished example projects on the site, each read step by step: Claim, Plan, Papers, Reading,
Records, Dataset, Result and Export.
- **Grain size:** run 11's test (the MPEA records and the October pilot's extracted records).
- **Spall strength:** reader version 2's records from 30 papers, under the locked plan v2.1.

The examples can be read without signing in. Anything that writes or spends still needs the password. Each example's
test can be re-run on the stored records, with no model call. Merge 2 (uploading a paper and reading it live) is not
in this merge.

## 1. The results, stated plainly

- **The final whole suite on `b09c2d4`:** **3,302 passed, 0 failed** (1 warning), in 55:02, run locally in a separate
  copy of the branch (`git worktree`) with the development database server. The run before it, on 9e3f205, had one
  failure: a test of mine used a fake database address whose planted password the secrets check does not allow. It
  was fixed in b09c2d4, and that is the only change between the two.
- **The AdminShutdown tracebacks at the suite's end** (Stage B item 27): **not gone.** The final run printed 12, the same as before the fix. Item 27 stays open;
  see section 9.
- **The rehearsal (stop 4):** 15 checks, all passed (`docs/reviews/stage_b_step11_rehearsal.md`). It loaded a bundle
  with the owner's command on a scratch database built like the live one, then a corrected bundle over it as version 2.
- **The second-model review of the open pages (stop 3)** returned "do not approve" on version 3 of its note. It found
  no demonstrated hole and asked for stronger guarantees. The owner decided each finding, and all of them are done in
  this merge (note version 4, section 9). They are not yet reviewed again: they are in the list in section 8.

## 2. What changes on the live site

- **Pages.**
  - Home shows the two examples.
  - The menu is Projects, Assumptions and Help. The earlier pages (queries, runs, review, sources, agents) keep their
    addresses and are linked from the projects list and from Help.
  - New: `/projects`, and each project's eight steps and records CSV.
- **Reading without signing in** (a safeguard change; section 3.1).
- **Migration 0011** (seven new append-only tables; section 3.2). It runs at deploy, before the new code starts, for
  the web service and the worker (`render.yaml`'s `preDeployCommand`, unchanged).
- **The deployed image** gains the 30 spall PDFs under `data/papers/spall/` (the owner's decision 6, approved at
  stop 1) and `data/papers/paper_info.json` (titles, authors, years and journals from Crossref).
- **Unchanged:** no workflow change, no `render.yaml` change, no change to CLAUDE.md, the access layer, the agents,
  the spending code or the caps.
- **After deploy, the examples are not there until the owner loads them** (section 6). Until then Home says the
  examples are being loaded.

## 3. Safeguard changes

### 3.1 Reading without signing in (stop 3)

`docs/reviews/stage_b_step9_open_pages.md`, version 4.
- **What is open:** GET of Home, `/projects`, `/help`, `/assumptions`, and the two published examples' addresses,
  eight steps and stored records CSV. A project opens only if its slug is on `OPEN_PROJECT_SLUGS` (checked before any
  database connection) and every version is of the kind `example`.
- **Failing closed:** a failed or slow check answers with one fixed sentence (503) and runs no handler.
- **The handler checks again:** each handler checks the kinds of the versions it fetches, in the query that fetches
  them.
- **Stored CSVs:** each CSV is built once, at load, and served as stored.
- **Everything else needs sign-in,** with every other method.
- **Tests:** `tests/test_web_open_pages.py`, 79 tests. Among them:
  - a walk of every route;
  - every open address and parameter read with the database refusing writes;
  - every other method;
  - planted private values, checked absent from every open page, header and export;
  - a private version committed between the check and the handler;
  - forced failure and a slow check.
- **Two leaks found and fixed** before merge: a re-run's name shown to visitors not signed in, and a crash on an
  unknown paper number.

### 3.2 Migration 0011

`hypocurate/db/migrations/versions/0011_projects.py` (the plan's appendix A, approved 2026-11-29, with the owner's
later additions).
- **Tables:** `project`, `project_paper`, `reading`, `reader_record`, `reader_value`, `project_result` and
  `project_file`. All are append-only (trigger `hc_append_only`), and the downgrade refuses while any holds a row.
- **Added after the plan's approval, each by the owner's decision:**
  - `reading.paper_info` and the paper columns (title, first author, year, journal, DOI);
  - `ck_reading_cost_imported_only`: a stored reading cost only for an imported reading (the condition on decision A
    for the cost test; merge 2 computes a live reading's cost from `model_call`);
  - `project_file`: the stored CSV (finding 5 of the stop 3 review). The database checks its name, its size and that
    its SHA-256 is of its bytes.
- **The model** (`hypocurate/db/models.py`) mirrors the migration; `tests/test_migrations.py` compares the two.

### 3.3 The private-material checks (stop 1)

`tests/test_no_private_material.py` and `scripts/publish/scan.py` allow PDFs under `data/papers/spall/` by folder (the
owner's decision 6). The reference-table names stay forbidden. Each PDF's SHA-256 is in `data/papers/manifest.json`,
and `scripts/add_paper_hashes.py` adds new ones. Approved at stop 1, with the exact diff and the public-copy scan's
hits shown first.

### 3.4 The cost test (decision A)

`tests/test_data_model.py::test_no_table_stores_token_or_cost_totals` allows exactly `reading.cost_usd` and
`reading.cost_source`, with the reason beside it: a copy of the Stage A ledger's cost for an imported reading, shown
on the Reading screen and not counted by the caps. Any other token or cost column in any table still fails it.

## 4. Existing tests changed

Each change follows an owner's decision. None was skipped or deleted, and no tolerance was widened.

**Reading without signing in** (stop 3; the note's section 4):
- `test_help.py`: Help is open.
- `test_login.py`: the signed-out list uses `/queries`; the session tests use `/agents`; lookalikes of the open pages
  are added.
- `test_assumptions.py`: the register is open to reading; its lookalikes and a POST still need sign-in.

**The menu** (owner, 2026-11-29: Projects, Assumptions and Help; the earlier pages linked from the projects list and
Help):
- `test_midway_screens.py`: Home's links.
- `test_web_queries.py`: the phone menu's labels, and each earlier page still reachable.

**Migration 0011:**
- `test_migrations.py`: 0011's append-only triggers are listed beside the earlier ones.
- `test_migrations_step0010.py`: 0011 is now the head, as step 10b did for 0009's tests.

**The rest:**
- `test_data_model.py`: the cost test (section 3.4).
- `test_controlled_duplicates.py`: the scan of `data/` for answer material reads every byte of the PDFs (undecodable
  bytes replaced, none skipped).
- `test_no_private_material.py` and `test_publish_scan.py`: the folder rule (section 3.3).
- `tests/conftest.py`: item 27. Before a test database is dropped, every engine still on it is disposed of, which
  closes its idle pooled connections. It does not end the tracebacks (section 9).

## 5. The image

Built from `b09c2d4` with `docker build .`, as Render does:
- **Digest:** `sha256:1d2db6c0314c61f670dc61fc21760ea9994b5c45bdf962f97883318fe769ca26` (local tag
  `hypocurate:stageb-b09c2d4`, 1.29 GB). Render builds its own; this one is the proof's.
- **Contents:** `/app` holds `hypocurate/`, `data/` and `requirements.lock` only. There is no `tests/` and no `docs/`,
  so no answer material. `data/papers/spall/` holds the 30 PDFs (98 MB in `data/papers`).
- **Run against the rehearsal database:** the image's own code ran
  `python -m hypocurate.cli examples check-files` against `hc_rehearsal`. All three stored records CSVs (grain size
  v1, spall v1 and v2) equal a fresh build.

## 6. Steps for the owner: the live load

After the merge, Render deploys, and migration 0011 runs before the new code starts. Run steps 3 to 5 from the
**Codespace's terminal**: it already has the code, the Python environment and the files the bundle is built from. The
Mac would need a clone of the repository at the merged commit, Python 3.14 with `requirements.lock` installed, the
bundle file copied over, and `~/hc-work` for step 3. The Codespace is simpler.

The live database's address holds its password. **It is never typed into a command, a file or the history:** the two
`hypocurate examples` commands ask for it at a hidden prompt when `DATABASE_URL` is not set for them. Paste it there
from Render's page; nothing is shown as you paste, and it is used by that command only.

1. **Confirm the live run 11's dataset freeze** (never verified on live). Sign in to
   https://hypocurate-web.onrender.com and open `/runs/11`. The box "Dataset freeze" shows a fingerprint. It must be
   `7831493794c5cc996eb1fedc7844422fa2a7624252b655599a86cfc793a23ece`.
   - If it is: go on.
   - If it is not, do not load. Tell me what it shows. (The load would refuse anyway, writing nothing, with
     `refused, nothing written: grain-size-fcc-run-11: no completed run has the dataset freeze 783149379…`.)
2. **Check the schema.** Open https://hypocurate-web.onrender.com/health. `schema.revision` should be `0011` and
   `at_head` true.
3. **Build the bundle in the Codespace**, from the rebuilt preview database (development data at 0011). This step
   uses the local development database only, whose address is in the Codespace's `.env`:
   ```
   cd /workspaces/hypocurate && set -a && . ./.env && set +a
   DATABASE_URL="${DATABASE_URL%/*}/hc_preview" .venv/bin/python scripts/build_example_bundle.py ~/hc-work/spall/bundles/examples_live_v1.zip
   ```
   It prints the bundle's SHA-256 and each example's papers and records. Keep that SHA-256 for step 5.
4. **Allow the Codespace's address in Render, just before the load.** Render's database accepts connections only from
   the addresses on its list. Last time it refused your Mac until you allowed it.
   - Find the Codespace's public address with `curl -s https://api.ipify.org; echo`. This asks an outside service
     what address the request came from; it sends nothing else.
   - In Render, open the database's page and find its access-control list (inbound IP restrictions, on the
     database's Info or Networking page). Add that address as `<address>/32`.
   - The Codespace's address can change when it restarts, so check it again on the day.
   - You may remove the entry after step 6.
5. **Load the bundle into the live database**, in a new terminal (so `DATABASE_URL` is not set from step 3):
   ```
   cd /workspaces/hypocurate
   env -u DATABASE_URL .venv/bin/hypocurate examples load-bundle ~/hc-work/spall/bundles/examples_live_v1.zip --sha256 <the SHA-256 step 3 printed> --by "Khalid El-Awady"
   ```
   At the prompt `Database address (hidden; …):` paste the live address from Render (its *external* address).
   - **Use the fingerprint printed by the build you are loading.** Each build has its own, even from the same data,
     because the zip records when each file was written. A fingerprint from another build is refused, and nothing is
     written.
   - **If Render has not allowed the address,** the command prints one line and writes nothing, such as
     `could not reach the database, nothing written: connection failed: connection to server at "…", port 5432 failed: …`.
     The ending depends on how Render refuses it (a refused or timed-out connection, or a server message). Go back to
     step 4.
   - The load is all or nothing. If it is refused for any other reason, it prints
     `refused, nothing written: …` with the reason.
6. **Check the stored files:**
   `env -u DATABASE_URL .venv/bin/hypocurate examples check-files` (the same hidden prompt). It should list both
   examples with `"equal": true`.
7. **Check the site:**
   - Without signing in: Home shows both examples, each Result opens, and both CSVs download.
   - Signed in: "Re-run the test" on each Result shows "Re-run finished: the same numbers as stored".
8. **Remove the Codespace's address from Render's list**, if you wish.

The grain-size example also needs the pilot's 10 documents, by their PDF SHA-256. They are in the live database
(they came from it).

## 7. Deploy and revert

- **Revert before the load:** revert the merge commit on main and push. The tables of 0011 are empty, and a
  downgrade to 0010 removes them.
- **Revert after the load:** the downgrade refuses while the tables hold the examples, by design. Revert the code
  only; the stored examples stay in the database, unused by the earlier code.
- **CI time:** the GitHub suite step took 30–46 minutes in earlier runs, against a 90-minute job limit. This branch
  adds about 300 tests; its GitHub time will be known only after the push.

## 8. What the second model should review

1. **The open pages after its own review:** the stop 3 note's section 9 and `hypocurate/web/app.py` (the
   middleware, `OPEN_PROJECT_SLUGS`, `OPEN_CHECK_*`, the handlers' `open_kinds`); `hypocurate/projects/view.py`
   (`open_to_all`, `project(open_kinds=…)`); `tests/test_web_open_pages.py`. Does any open address still serve what
   it should not, or do anything but read?
2. **Migration 0011 and the model:** the seven tables, their checks, and `ck_reading_cost_imported_only`. Is anything
   updatable that should not be, or missing a check?
3. **The stored CSVs:** `bundle._store_records_csv`, `bundle.check_stored_files`, the CSV route. Can a request ever
   rebuild, or serve another version's file?
4. **The re-run:** `results.rerun`, `results.grain_rerun`, `results.spall_test`. It is stored beside the stored
   result and never changes it. Is "the same numbers as stored" decided correctly, within `RERUN_TOLERANCE`?
5. **The comparison without the plan:** `results.grain_comparison` and `comparison_group`. Grouping is as the test's,
   and run 11's numbers are byte-identical to before.
6. **The private-material checks** (section 3.3) and the cost test (section 3.4).
7. **The existing tests changed** (section 4): does each change follow from the decision it cites?
8. **The register:** 13 new entries in `hypocurate/assumptions.json`. Does each say what the code does?

## 9. Open items, not in this merge

- **For the owner after this review:** caching of the open pages, and opening the grain-size workbook (10.4 to 12.7 s
  per build; it stays sign-in only).
- **Item 27 is not fixed.**
  - *The first diagnosis:* a diagnostic (outside the repository) listed, before each test database was dropped, the
    connections still open to it: 59 tests in 20 files.
  - *The two changes made:* the command line now disposes of its engine (in the product), and the suite disposes of
    every engine on a database before dropping it.
  - *The result:* the whole suite still prints the same AdminShutdown tracebacks at its end (12 before, 12
    after). They come from connections still checked out when the suite ends, which are closed only as the program
    exits (SQLAlchemy's `_finalize_fairy`). Disposing of an engine does not close those, so the diagnosis was wrong.
  - *Still true:* they are not failures, and the run's result is unaffected.
  - *Kept:* both changes. The command line's change is plain hygiene; the suite's change is harmless, and its comment
    now says what it does and does not do.
  - *For the owner:* keep them or take them out. Finding which tests hold connections checked out at the end is a
    next step, not in this merge.
- **The preview** is on a forwarded Codespace port, private to the owner.
- **Merge 2:** uploads, live reading, migration 0012, and the reading caps.
