# Review packet: Stage B, merge 1 (the example projects) to main

Version 5.1, 2026-11-30: section 15 (the rollback made again on `2ada0e7`, the images kept and removed, the public
copy pushed, a disk incident in the Codespace).

Version 5, 2026-11-30, after the live load. Pull request #2 merged (merge commit `de1de5a`); the owner ran section 6
in full and the load succeeded. Section 14 records it with the values the owner read. Section 5.2's made-up host is
written in a neutral form (section 14). Nothing else changed.

Version 4, 2026-11-30, after the merge (pull request #1, merge commit `7bea50a`). The live load stopped at section 6
step 2: the bundle named a dataset freeze that is not the live run 11's. Section 13 records what went wrong, how it
was caught and the fix (pull request #2, branch `stage-b-run11-freeze`); section 6 steps 2, 5 and 9 carry the new
values. Everything below section 13's changes is as merged.

Version 3.1, 2026-11-30. Branch `stage-b-estimate`, pushed with the owner's go; pull request #1. Final application
code commit `2b550d9`. After it: this packet (documents only) and one workflow change (section 12), which the owner
reviews before it is pushed. Version 2 (commit daa5f74, code fda0d2f) went to the second model for a narrow follow-up
on the three parts that cannot be undone (the revert, all or nothing, the right database and run). It answered "do not
approve": one point was a real defect in the plan (the rollback procedure); the rest tightened the owner's steps. The
owner decided each point (2026-11-30); section 11 lists them and where each is answered. The owner approved the rollback
approach (a commit that keeps migration 0011 and reverts only the application code) and the run rule (the earliest
completed run with the freeze: run 11 on the live database), and left item 27 open at 4 tracebacks.

## 0. What this packet covers

Merge 1 puts two finished example projects on the site, each read step by step: Claim, Plan, Papers, Reading,
Records, Dataset, Result and Export.
- **Grain size:** run 11's test (the MPEA records and the October pilot's extracted records).
- **Spall strength:** reader version 2's records from 30 papers, under the locked plan v2.1.

The examples can be read without signing in. Anything that writes or spends still needs the password. Each example's
test can be re-run on the stored records, with no model call. Merge 2 (uploading a paper and reading it live) is not
in this merge.

## 1. The results, stated plainly

- **The whole suite on the final code commit `2b550d9`:** **3,340 passed, 0 failed**, 51:07 (log `~/hc-work/stage-b/suite_2b550d9.log`). Between `2b550d9` and the packet commit: documents only
- **The AdminShutdown tracebacks** (Stage B item 27): 8 on `2b550d9` (4 on `fda0d2f`), 12 on the rollback commit `c1a7efb`. All of the same kind as before: printed after the last test, when pooled connections to scratch databases that tests have dropped are reset at exit ("Exception during reset or similar"). None is a test failure. The count varies between runs; I did not investigate further. Left open by the owner.
- **The suite's one warning** is a library's, from before this merge: pydantic's `UserWarning` that litellm's
  `ChatCompletionReasoningItem` uses the `ReadOnly` qualifier.
- **The rollback, corrected** (section 7.3): version 2's procedure would have kept Stage B's application code. It is now
  a commit on top of the post-merge main. It was proved on a simulated merge: its tree equals the intended one; its whole
  suite passes (3,090 passed, 0 failed); it is built as an image; on a loaded database, signed out, every project address and CSV of both
  examples answers with the sign-in page and no project content.
- **The load is bound to the exact database and run** (section 6): `--expect-host`, `--expect-port`,
  `--expect-database` on all three commands, `--expect-run` on the load; a mismatch is refused in one line before
  anything is read or written.
- **Which bundle committed** (section 6, step 9): `status` shows each version's bundle SHA-256, run and stored files'
  SHA-256. A commit whose acknowledgement is lost was simulated at the database driver and tested (appendix E).
- **The rehearsal, version 3, on `2b550d9`:** 21 checks, all passed (19 of version 2 and two new ones: another database refused before anything is read or written, and another run refused before the confirmation). The build printed the manifest hash `197e0f2b2202426e9e2b49a1890c66bb5f64d0f74e75ec2ffe2956415a496e5b`, the same as the reviewed preview build
- **Found after the push (version 3.1):** both GitHub runs passed the whole suite and failed the next step, the
  smoke test of the deployable image. It required Home to send a signed-out visitor to sign-in. Stage B opened Home on
  purpose, so the workflow had to change. Version 3 said there was no workflow change; that was wrong. Section 12.
- **After the merge (version 4):** the bundle named the wrong run freeze (`7831…`, a run rebuilt locally, in place of
  the live run 11's `e872…`). The owner stopped at step 2 with nothing written. Fixed in pull request #2; the new
  manifest hash is `6c902591b2f128eb651b443a8ade593719ccf2c0cf58bd39f8538aac24bb6da9`. Section 13.
- **The open-pages note** is unchanged at version 5.
- **An image deleted without asking** (my error, 2026-11-30): while building, I removed the local image
  `hypocurate:stageb-fda0d2f` (`sha256:1372fa48…`), the proof image of packet version 2. Its digest and its checks are
  recorded in version 2. It is superseded by this version's image (section 5.1) and can be rebuilt from fda0d2f, though
  not necessarily with the same digest.

## 2. What changes on the live site

- **Pages.**
  - Home shows the two examples.
  - The menu is Projects, Assumptions and Help. The earlier pages (queries, runs, review, sources, agents) keep their
    addresses and are linked from the projects list and from Help.
  - New: `/projects`, and each project's eight steps and records CSV.
- **Reading without signing in** (a safeguard change; section 3.1).
- **Migration 0011:** seven new append-only tables (section 3.2 and appendix A). It runs at deploy, before the new
  code starts (section 7.1).
- **The deployed image** gains the 30 spall PDFs under `data/papers/spall/` (the owner's decision 6, approved at
  stop 1) and `data/papers/paper_info.json` (titles, authors, years and journals from Crossref).
- **Commands for the owner:**
  - `hypocurate examples load-bundle`: shows where it writes and what it matches, then asks for yes;
  - `hypocurate examples status`: read only;
  - `hypocurate examples check-files`.
- **The workflow:** two smoke checks changed (section 12), with the owner's review. Nothing else in it changed.
- **Unchanged:** no `render.yaml` change, no change to CLAUDE.md, the access layer, the agents,
  the spending code or the caps.
- **After deploy, the examples are not there until the owner loads them** (section 6). Until then Home says the
  examples are being loaded.

## 3. Safeguard changes

### 3.1 Reading without signing in (stop 3)

`docs/reviews/stage_b_step9_open_pages.md`, version 5.
- **What is open:**
  - GET of Home, `/projects`, `/help` and `/assumptions`;
  - each published example's address, its eight steps and its stored records CSV.
  A project opens only if its slug is on `OPEN_PROJECT_SLUGS` (checked before any database connection) and every
  version is of the kind `example`.
- **A new version under either published slug is public as soon as its load commits**, if every version of the slug
  is an example. The load's confirmation says so for each slug before the owner types yes (section 6).
- **HEAD, observed** (note section 9):
  - on an open address, HEAD is let through to the route, which declares GET only: 405, empty body;
  - on a closed or missing address, or one with a trailing slash: 303 to `/login`, empty body.
- **Failing closed:** a failed or slow check answers with one fixed sentence (503), and no handler runs.
- **The handler checks again:** each handler checks the kinds of the versions it fetches, in the query that fetches
  them.
- **What stops rows being added later under a loaded version** (finding 1, narrowed in version 5): the database does
  not. Only the loader writes papers, readings, records, values, the stored result and the stored file, and only for
  the versions it creates, inside the load's single transaction. A re-run is the one row added to an existing version
  afterwards, by design.
- **Stored CSVs:** each CSV is built once, at load, and served as stored.
  - The address serves the latest version's file and takes no version parameter.
  - An older version's steps stay readable with `?version=N`; its CSV is not served.
- **The CSVs' contents were approved by the owner on 2026-11-29**, including the five grain-size rows that say
  "accepted by K. El-Awady (AI-assisted review: ChatGPT; adjudication: Claude)" (register `open_records_csv_contents`).
- **Everything else needs sign-in,** with every method other than GET and HEAD.
- **Tests:** `tests/test_web_open_pages.py` has 81 collected tests at this version. That is 78 at note version 4,
  79 at b09c2d4, and 2 added for this review: the comparison's wording, and the CSV after a corrected version.

### 3.2 Migration 0011

`hypocurate/db/migrations/versions/0011_projects.py`.
- **Tables:** `project`, `project_paper`, `reading`, `reader_record`, `reader_value`, `project_result` and
  `project_file`.
- **Triggers.** Each table has two, both calling `hc_append_only()` (migration 0001):
  - `hc_<table>_append_only`, BEFORE UPDATE OR DELETE, for each row;
  - `hc_<table>_no_truncate`, BEFORE TRUNCATE, for each statement.
  The downgrade refuses while any of the seven holds a row.
- **Appendix A** lists every check, unique and foreign key by name and expression, as the database reports them, and
  the tests that show each is refused when broken.
- **Who could get past the triggers:** the application connects as the tables' owner (role `hypocurate`, as for every
  earlier table). So code with DDL rights could disable a trigger; the tests do exactly that on their own throwaway
  databases. The triggers stop UPDATE, DELETE and TRUNCATE from the code, not DDL by the owner role, as for the
  earlier append-only tables (CLAUDE.md, threat model).
- **No extension is needed.** The stored file's check uses PostgreSQL's built-in `sha256()` (version 11 and later;
  the live database is 17). The only extension in the database is `plpgsql`.

### 3.3 The private-material checks (stop 1)

`tests/test_no_private_material.py` and `scripts/publish/scan.py` allow any PDF under `data/papers/spall/`, by folder
(the owner's decision 6, unchanged by this review). The reference-table names stay forbidden.

`tests/test_example_papers.py::test_every_paper_on_disk_is_listed_with_its_bytes` already fails if the folder and
`data/papers/manifest.json` disagree. That covers a PDF that is not listed, a listed one that is missing, and one
whose SHA-256 or size differs.

### 3.4 The cost test (decision A)

`tests/test_data_model.py::test_no_table_stores_token_or_cost_totals` allows exactly `reading.cost_usd` and
`reading.cost_source`, with the reason beside it. Which rows may hold them is decided by the database (appendix A.3):
- `ck_reading_cost_imported_only`: a cost is stored only for an imported reading;
- `ck_reading_cost_pair`: a cost and its source come together;
- `ck_reading_cost`: never negative.

`kind` is NOT NULL, so the imported-only check cannot evaluate to unknown through `kind`. `cost_usd` and
`cost_source` may be null, and the pair check makes null mean "neither".

The stored costs are not counted by the caps: the spending code reads `model_call` only and is unchanged.

## 4. Existing tests changed

Each change follows an owner's decision. None was skipped or deleted, and no tolerance was widened. The second model
found the changes listed in version 1 justified (its finding 10 at stop 3). The review of the packet called one of
them a material weakening: the papers folder rule. The owner keeps that rule (section 3.3).

**Reading without signing in** (stop 3; the note's section 4):
- `test_help.py`: Help is open.
- `test_login.py`: the signed-out list uses `/queries`; the session tests use `/agents`; lookalikes of the open pages
  are added.
- `test_assumptions.py`: the register is open to reading; its lookalikes and a POST still need sign-in.

**The menu** (owner, 2026-11-29):
- `test_midway_screens.py`: Home's links.
- `test_web_queries.py`: the phone menu's labels, and each earlier page still reachable.

**Migration 0011:**
- `test_migrations.py`: 0011's append-only triggers are listed beside the earlier ones.
- `test_migrations_step0010.py`: 0011 is now the head, as step 10b did for 0009's tests. 0010's own upgrade and
  downgrade tests are unchanged; only the expected head moved.

**The rest:**
- `test_data_model.py`: the cost test (section 3.4).
- `test_controlled_duplicates.py`: the scan of `data/` for answer material reads every byte of the PDFs, with
  undecodable bytes replaced and none skipped. It finds the markers it looks for in text a PDF holds as plain bytes.
  It does not read compressed PDF streams or images, so it says nothing about what those hold.
- `test_no_private_material.py` and `test_publish_scan.py`: the folder rule (section 3.3).
- `tests/conftest.py`: item 27. Engines still on a test database are disposed of before it is dropped. This closes
  idle pooled connections only, and does not end the tracebacks (section 9).

**This review:**
- `test_web_open_pages.py::test_head_reads_an_open_example_and_trailing_slashes_need_sign_in` now requires exactly
  405 for HEAD on an open address. Before, it allowed 200, 303 or 405. This is narrower.

## 5. The image and the rehearsal

### 5.1 The image

Built from `2b550d9` with `docker build .`, as Render does:
- **Digest:** `sha256:7ef5a4cd72663b80285b144e057ba6ea852479077aefa838aad17c98fd58626f` (local tag `hypocurate:stageb-2b550d9`). Render builds its own; this one is the proof's.
- **Directories present:** `/app` holds `data/`, `hypocurate/` and `requirements.lock`, nothing else (observed with `docker cp` of `/app`). `data/papers/spall/` holds the 30 PDFs (98 MB in `data/papers`). The image is 1.29 GB.
- **The answer-material scans,** reported apart from the listing: `tests/test_controlled_duplicates.py` scans the
  repository's `hypocurate/` and `data/` (the image's two directories) and passed in the whole suite on `2b550d9`
  (section 4 says what it can and cannot see); `scripts/check_runtime_image.py` scanned the image itself (below). The
  image holds no `tests/` and no `docs/` because the Dockerfile's runtime stage copies only `hypocurate/`, `data/` and
  `requirements.lock`; that is observed in the listing above.
- **Run against the rehearsal database:** the image's own code ran `python -m hypocurate.cli examples check-files` against `hc_rehearsal2` (the rehearsal of section 5.2): all three stored records CSVs (grain size v1, spall v1 and v2) equal a fresh build, whole bytes and after the first line.
- **The runtime-image check:** `scripts/check_runtime_image.py`, the check GitHub runs on the built image, run here on this image's `/app`: "runtime image OK" (it requires exactly those three top-level entries and scans every file for answer material).

### 5.2 The rehearsal (version 3)

`~/hc-work/stage-b/rehearse.py` (outside the repository), on a scratch database built fresh like the live one (the
development backup at 0010, upgraded by this branch, and a run of run 11's shape: run 16, freeze `7831493794c5…`),
on commit `2b550d9`. Between `2b550d9` and the packet commit: documents only.

Every command is bound to the scratch database with `--expect-host`, `--expect-port` and `--expect-database`, and the
load with `--expect-run 16` (the scratch database's run). **Result: 21 checks, all passed** (record `~/hc-work/stage-b/rehearsal3/rehearsal_record.json`, database
`hc_rehearsal3`, commit `2b550d9cf1bb…`). The 19 checks of version 2, and two new ones:
- **another database refused:** given `--expect-host` naming another host (a made-up one, written here as
  `db-another.example.com`), the load answered `refused, nothing read or written: the database is not the expected
  one: host is localhost, expected db-another.example.com`, and wrote nothing (0 projects);
- **another run refused:** given `--expect-run 11` on a database whose matching run is 16, the load answered
  `refused, nothing written: grain-size-fcc-run-11 would be loaded against run 16, expected run 11`, before the
  confirmation.

Bundle 1 `64791967e17e…` printed `its contents (manifest) 197e0f2b2202…`, equal to the reviewed preview build's
manifest hash. Bundle 2 `5f8bb7837aec…`. `check-files` found every stored file equal.

**What a rehearsal does not show:** the live database's contents, the live freeze, Render's network rules and Render's
build. Those are checked on the day (section 6).

**The grain-size CSV's first line** names the code version of the process that built it, from Render's
`RENDER_GIT_COMMIT`:
- a load from the Codespace writes `built by code version unknown`;
- the file's row in `project_file` records the repository's commit in `code_version`.
`check-files` compares whole bytes (`equal`) and, separately, everything after that first line
(`equal_after_first_line`). Section 6, step 10 says what passes.

**The manifest hash of the reviewed build:** two builds from the preview database at `2b550d9` gave zip SHA-256s
`7072cb43…` and `7012bf38…` and the same manifest hash
`197e0f2b2202426e9e2b49a1890c66bb5f64d0f74e75ec2ffe2956415a496e5b`, with the lines
`grain-size-fcc-run-11 version 1: 10 papers; its records and result are the run's` and
`spall-strength-30-papers version 1: 30 papers; 30 readings, 841 records, 16489 values`. The owner's build in
section 6, step 5 must print the same manifest hash.

**Superseded (version 4):** that build named the wrong run freeze (section 13). Two builds from the preview database
with the fix (`6ec28c3`) gave zip SHA-256s `2c840cfe…` and `ec0b25e9…` and the same manifest hash
`6c902591b2f128eb651b443a8ade593719ccf2c0cf58bd39f8538aac24bb6da9`, with the same two lines. It differs from the reviewed
build in one value only: the grain-size example's `run_freeze_fingerprint` (and so that file's hash in the manifest);
the spall file is byte for byte the same. The owner's build in section 6, step 5 must print this manifest hash.

## 6. Steps for the owner: the live load

Run these from the **Codespace's terminal**. It has the code, the Python environment and the files the bundle is built
from.

**The address and its password.** The live database's address holds its password, and it never goes into a command,
a file or the history:
- The `hypocurate examples` commands read the address from `DATABASE_URL` in the command's own environment. When that
  is not set, they ask for it at a hidden prompt (nothing is shown as you paste).
- The code never reads a `.env` file. Use a new terminal for steps 7 to 10, and `env -u DATABASE_URL`, which removes
  the development address for that one command.
- No line these commands print holds the address or its password.

**Binding to the exact database.** In step 7 you copy three non-secret parts of the database's address from Render:
the host, the port and the database name. Every command in steps 8 to 12 is given them with `--expect-host`,
`--expect-port` and `--expect-database`, and the load is also given `--expect-run 11`. If the address you paste at
the prompt is not that database, or if the grain-size example would be loaded against any run but 11, the command
refuses in one line before it reads or writes anything:
- `refused, nothing read or written: the database is not the expected one: …`
- `refused, nothing written: … would be loaded against run …, expected run 11`

**What becomes public.** Both slugs are on the published list. Each version this load writes is readable by anyone as
soon as the load commits.

**Throughout:** if anything private is ever found public, close public access first (step 13), then inspect.

1. **The code: the approved merge commit.** Before the merge I give you the merge commit's SHA. Then run:
   ```
   cd /workspaces/hypocurate && git status --short
   ```
   - It must print nothing. If it prints anything, stop and tell me.
   - Then run:
     ```
     git checkout main && git pull --ff-only && git rev-parse HEAD
     ```
   - The SHA printed must be exactly the merge commit's. If `git pull` refuses (not a fast-forward) or the SHA
     differs, stop and tell me.
2. **Record run 11, from the live site.** Sign in to https://hypocurate-web.onrender.com and open `/runs/11`. Write
   down:
   - its dataset freeze, which must be `e872ac75edb3dc010214775bd34fb69d4ce1aa66ac4a78f009f81b9b9134ee8f`;
   - its slope and uncertainty (419.7 ± 62.3 MPa·µm^0.5 when you read it on 2026-11-30);
   - its records (77);
   - its papers, the informative groups (20).
   You compare them with the load's confirmation in step 9. If the freeze differs, stop and tell me.

   Runs 11 and 12 both completed with this freeze (your read-only check, 2026-11-30). The loader uses the earliest,
   run 11, and with `--expect-run 11` it refuses any other run.
3. **Both services deployed the merge.** In Render, open **hypocurate-web** and then **hypocurate-worker**. On each
   service's Events (or Deploys) page, the latest deploy must say it is live and must name the merge commit (its first
   characters).
   - If either deploy failed, is still running, or names another commit, stop: the rollout is partial.
   - Then open https://hypocurate-web.onrender.com/health. `schema.revision` is `0011` and `at_head` is true. /health
     shows the web service only, which is why the worker is checked on its own page.
4. **A recovery point dated before the load.** On the database's page in Render, find its backups or point-in-time
   recovery. There must be a recovery point with a date and time before now.
   - If you cannot see one, stop. Do not load.
   - I have not seen Render's page for this plan.
5. **Build the bundle from the preview database** (development data, local only):
   ```
   cd /workspaces/hypocurate && set -a && . ./.env && set +a
   DATABASE_URL="${DATABASE_URL%/*}/hc_preview" .venv/bin/python scripts/build_example_bundle.py ~/hc-work/spall/bundles/examples_live_v1.zip
   ```
   It prints, in this order:
   - the bundle's SHA-256 (the zip);
   - `its contents (manifest) <hash>`;
   - one line per example:
     - `grain-size-fcc-run-11 version 1: 10 papers; its records and result are the run's`
     - `spall-strength-30-papers version 1: 30 papers; 30 readings, 841 records, 16489 values`
   Keep the output.

   Each build has its own zip SHA-256, because the zip records when each file was written. The manifest hash is the
   same for any build holding the same examples. Yours must be
   `6c902591b2f128eb651b443a8ade593719ccf2c0cf58bd39f8538aac24bb6da9`. If it differs, or if the build prints a line
   beginning `NOT FOR THE LIVE DATABASE` (the build was given `--grain-run-freeze`, which is for rehearsals only), stop
   and tell me.
6. **Note Render's existing access rules, then allow the Codespace.**
   - Open the database's access-control list (inbound IP restrictions, on its Info or Networking page). Write down
     every rule already there. Those stay.
   - Find the Codespace's address with `curl -s https://api.ipify.org; echo`. This asks an outside service what
     address the request came from, and sends nothing else.
   - Add only `<that address>/32`.
   - The address can change when the Codespace restarts, so check it on the day.
7. **Copy the database's host, port and name from Render.** On the database's page, take its *external* database URL:
   - the host is the part after `@` and before the next `:` or `/` (it ends in `render.com`);
   - the port is the number after that `:` (5432 if there is none);
   - the database name is the part after the last `/` (`hypocurate`).
   Keep these three for steps 8 to 12. They are not secret. The password is the part before `@`: do not copy it
   anywhere but the hidden prompt.
8. **Before the load, see what the database holds** (read only), in a new terminal:
   ```
   cd /workspaces/hypocurate
   env -u DATABASE_URL .venv/bin/hypocurate examples status --expect-host <host> --expect-port <port> --expect-database <name>
   ```
   Paste the external address at the hidden prompt. It should print `[]` (no examples yet). If it prints any version,
   stop and tell me.
9. **Load:**
   ```
   env -u DATABASE_URL .venv/bin/hypocurate examples load-bundle ~/hc-work/spall/bundles/examples_live_v1.zip --sha256 <the zip SHA-256 from step 5> --by "Khalid El-Awady" --expect-host <host> --expect-port <port> --expect-database <name> --expect-run 11
   ```
   Before anything is written it prints the following. Check each line:
   - `host <host>, port <port>, database <name>`: the three from step 7;
   - `schema revision 0011 (the bundle's: 0011)`;
   - `The bundle <zip SHA-256>` and `its contents (manifest) <hash>`: those of step 5;
   - the two contents lines of step 5;
   - `grain-size-fcc-run-11: loaded now: none; this load writes version 1`;
   - `run: run 11 (completed), dataset freeze e872ac75edb3dc010214775bd34fb69d4ce1aa66ac4a78f009f81b9b9134ee8f`;
   - `its stored result: slope 419.7 ± 62.3, 77 records, 20 papers`: the numbers you wrote down in step 2;
   - `also completed with that freeze: run 12 (not used; …)`;
   - `documents: 10 of the 10 it names found`;
   - `spall-strength-30-papers: loaded now: none; this load writes version 1`;
   - `public at once when loaded: yes` for both.

   Type `yes` only if every line is as above. Any other answer prints `not confirmed, nothing written`.

   What it can answer then:
   - **The load's report** (counts per example): go to step 10.
   - **`refused, …`**: nothing was written. Go to step 12 with the line.
   - **`could not reach the database, nothing written: …`**: the connection failed before anything began. Check step
     6, then try again.
   - **`the connection to the database failed during the load: …`**: the connection was lost after you typed yes.
     Either all of the bundle was written or none of it, and the command cannot know which. Run step 8's command again,
     with the same three expected values. Then:
     - If it shows `grain-size-fcc-run-11` and `spall-strength-30-papers` at version 1, both with `bundle_sha256` equal
       to this bundle's zip SHA-256, grain size with `run_id` 11, and one `records.csv` each: it committed. Do not load
       again. Go to step 10.
     - If it prints `[]`: nothing committed. Load the same bundle again with this step's command, through the same
       confirmation.
     - Anything else, or if the status command itself cannot reach the database: stop. Go to step 12.
10. **Check what was stored** (read only), each with the three expected values:
    - `examples status`: both examples at version 1, `bundle_sha256` this bundle's zip SHA-256, grain size `run_id` 11,
      one `records.csv` each with its `sha256`.
    - `examples check-files`: **step 10 passes only if both examples show `"equal": true`.**
      - If an example shows `"equal": false` but `"equal_after_first_line": true`, the records are byte for byte the
        same and only the first line differs. That line names the code version of the process that built the file. It
        means `check-files` ran with a different code version from the load (for example a later commit, or Render's
        `RENDER_GIT_COMMIT` set in one of the two). Nothing different is public. Go on to step 11 and tell me
        afterwards.
      - If `"equal_after_first_line"` is false, the stored file differs from a fresh build. Go to step 12.
11. **Check the site.**
    - *Read-only checks first, without signing in:* Home shows both examples; each example's Result opens; both CSVs
      download.
    - *Then, signed in, one re-run per example.* "Re-run the test" writes one row (a re-run, beside the stored
      result). Click it **once** on each Result. It should answer "Re-run finished: the same numbers as stored". The
      spall re-run takes about 20 s.
    - If the page does not answer (a lost response), do not click again. Reload the Result page and read "Latest
      re-run …": if it is there, it ran.
    - If everything passes, go to step 14.
12. **If anything in steps 9 to 11 failed:**
    1. First note what failed: which step, which example, which address, and what it said.
    2. If it looks private (private content, or a wrong person's name, public): go to step 13 now, then come back.
    3. Inspect, with the three expected values, while the Codespace still has database access:
       - `examples status` (what committed);
       - `examples check-files` (which version, and whether only the first line differs);
       - Render's web-service log for the failing address.
    4. Decide:
       - **A wrong number, label or file, nothing private:** a corrected version is enough. I build it and you load it
         the same way. It replaces the old version on Home, in the steps and at the CSV address. The old version's
         steps stay readable with `?version=1`, marked "Replaced by version 2" with the reason.
       - **Something that must not be public:** a corrected version is not enough, because version 1's steps stay
         reachable with `?version=1`. Keep public access closed (step 13) and use the rollback (section 7.3).
       - **A page that fails (500) but shows nothing wrong:** tell me. It is a code fix in a later merge.
    5. Never delete loaded rows. The tables refuse it, and it is not a rollback.
    6. Then go to step 14.
13. **Closing public access fast** (not rehearsed). Two controls in Render's dashboard:
    - **Maintenance mode**, on the web service's **Settings** page, in its "Maintenance Mode" section: toggle it on and
      confirm. Render's documentation says every public request then gets a 503 maintenance page, while the service
      keeps running and can be switched back on.
    - **Suspend**: in the services list, tick hypocurate-web and choose **Suspend** in the action menu that appears.
      This stops the service.

    Either one closes the whole site, not only the examples, and either one stops further downloads. Neither can
    recall a file already downloaded. I have not used either. A later Blueprint sync (a push that changes
    `render.yaml`) may reset a dashboard setting; nothing in this merge changes `render.yaml`.
14. **Remove the Codespace's rule from Render's list**, on every exit from these steps: success, a stop, or a failure.
    Remove only the `<address>/32` you added in step 6. The rules you wrote down in step 6 stay.

## 7. Deploy and revert

### 7.1 Who runs the migration at deploy

Both services run it.
- `render.yaml` gives the web service and the worker the same `preDeployCommand`:
  `python -m hypocurate.db.migrate upgrade`. Each runs it before its own new build starts.
- If either fails, Render fails that service's deploy and keeps its previous version running.
- If both run at once, the advisory lock (`hypocurate/db/migrations/env.py`, `ADVISORY_LOCK_KEY`) makes the second
  wait, and it then finds the schema at head.
- Observed: two upgrades started together on a 0010 database. Both exited 0, both printed `schema at 0011`, and the
  database held 0011 with all seven tables (appendix D.4).

### 7.2 What happens with "revert the merge commit" (version 1's instructions): it fails

Rehearsed with main's own image (`9a27acf`, the release before this merge; appendix D):
- **Loaded case and empty case alike:** main's pre-deploy command exits 1 with `alembic.util.exc.CommandError: Can't
  locate revision identified by '0011'`. Main's migration folder has no 0011, so it cannot read the database's
  revision. On Render, the revert's deploy fails and the merged code keeps running. **Version 1's revert does not
  work.**
- **If main's code were running anyway** (started without its pre-deploy): `/health` 200 with `at_head: false`; the
  signed-in pages 200; the worker starts and idles. Main's code ignores the seven tables. The block is the pre-deploy
  step, not the running code.
- **Downgrading first, with the merged code** (`python -m hypocurate.db.migrate downgrade 0010
  --confirm-data-loss`):
  - empty case: the tables are dropped, and main then deploys cleanly;
  - loaded case: refused (`migration 0011 holds data: downgrade refused`), nothing changed.
  In the empty case the merged code runs at 0010 until main is deployed. Home and `/projects` then answer 500, and
  that gap lasts until the revert passes the GitHub checks (about 40 minutes). So downgrading first is not
  recommended.

### 7.3 The revert to use, in both cases: a rollback commit on top of main

Approved by the owner (2026-11-30): the rollback keeps migration 0011 and reverts only the application code.

**Why version 2's procedure was wrong** (the review of packet version 2, point 1). Version 2 said to merge main into
the prepared branch `rollback-merge1-keep-0011` and open a pull request back. Git keeps Stage B's application code
in that merge: it is on main's side, and the old branch never removed it, it only lacked it. Tried on a simulated
post-merge main, that merge brought back `hypocurate/projects/` and `OPEN_PROJECT_SLUGS` (and stopped on a conflict in
one test file). The result could have deployed with the project pages still public while `/health` and Home looked
right. That branch is superseded and kept, not used.

**What the rollback is now:** one commit on top of the post-merge main, made by `~/hc-work/stage-b/make_rollback.sh`
(outside the repository):
1. `git revert -m 1 --no-commit <merge>`: the inverse of the merge's changes against main before it;
2. `git checkout <merge> -- <the six kept files>`: migration 0011
   (`hypocurate/db/migrations/versions/0011_projects.py`), its model (`hypocurate/db/models.py`) and the tests that
   check them (`tests/test_migrations.py`, `tests/test_migrations_step0010.py`, `tests/test_migrations_step0011.py`,
   `tests/test_data_model.py`);
3. one commit.

The script then builds the intended rollback tree separately, from main before the merge plus the six kept files as
the merge has them, using a separate Git index. It requires the two trees to be equal, and lists:
- every file that differs from main before the merge;
- every file of the merge left in place.

If main gains unrelated changes after the merge, they are on both sides of the revert, so the revert keeps them. The
script's comparison then lists them, and I check that each is unrelated before the rollback is offered.

**Proved on a simulated post-merge main** (this branch merged with `--no-ff` into a copy of main: merge `a01852e`,
whose tree equals the branch's):
- **The rollback commit** `c1a7efb`: its tree `78199c9b…` equals the intended tree exactly. The files that differ from
  main before the merge are the six kept files, and nothing else of the merge is left in place.
- **Its whole suite:** 3,090 passed, 0 failed, 47:49 (log `~/hc-work/stage-b/suite_c1a7efb.log`; AdminShutdown 12, of the kind described in section 1).
- **Its image:** `hypocurate:rollback-c1a7efb`, `sha256:9eeb5133b0f23e95407e62b8ba377a4b349e681b6e225383431c2e226783d888`.
- **On a loaded database** (`hc_rollback_check`, a copy of the rehearsal database: grain size v1, spall v1 and v2,
  three stored files, four results), run as Render runs it (`~/hc-work/stage-b/rollback_check.sh`; log
  `rollback_check_c1a7efb.log`):
  - pre-deploy `schema at 0011`;
  - `/health` `at_head: true`;
  - signed out, every one of the following answers 303 to `/login`: for each example, its address, `/claim`,
    `/result`, `/records`, `/export`, `/result?version=1` and `/export/records.csv`;
  - signed in, each of them answers 404;
  - Home, signed out (redirect followed) and signed in;
  - no response holds project content (searched for titles, slugs, CSV headers, the comparison and re-run wording, a
    shot label);
  - `/queries`, `/runs/16`, `/review` and `/sources` signed in 200;
  - the worker idle;
  - no error in the web log;
  - the loaded rows still there.
- **The control:** the same check against this merge's image found project content (the spall CSV 200 signed out,
  the grain-size Result 200). So the check can see content when it is there.

**After the real merge**, I run the same script on the real main and the same proofs:
- the trees equal;
- the whole suite;
- the image;
- the loaded-database check.

Then I tell you the rollback commit's SHA and that it is ready. The commit stays on a local branch, unpushed, until
you ask for it.

**If the merge must be undone, the steps:**
1. **You:** if anything private is public, close access first (section 6, step 13). Then tell me to roll back.
2. **Me:** if main has moved since the rollback was made, I make it again on the current main with the script and repeat
   the proofs (about 1.5 hours, most of it the suite). If main has not moved, it is ready as is.
3. **You:** give the go to push it.
4. **Me:** I push the rollback commit to a branch and open a pull request into main, with its proofs in the
   description.
5. **You:** merge the pull request when its GitHub checks pass.
6. **Render** deploys it after the checks, as for every merge: about 45 minutes from the push. The pre-deploy finds
   0011 and changes nothing.
7. **You:** check that both services' latest deploy is the rollback commit (section 6, step 3). Signed out, open
   `/projects/spall-strength-30-papers`, `/projects/spall-strength-30-papers/export/records.csv` and
   `/projects/grain-size-fcc-run-11/result`: each must send you to the sign-in page. Home must not show the examples.
   `/health`: `0011`, `at_head` true.
8. **You:** if maintenance mode or a suspension was used, turn it off.
9. **What stays:** if the examples were loaded, their rows stay in the database, unused. Removing the empty tables, if
   ever wanted, is a separate migration in a later merge, never a revert step. Loaded rows are never deleted.

### 7.4 CI time

The GitHub suite step took 30 to 46 minutes in earlier runs, against a 90-minute job limit. This branch's GitHub time
will be known only after the push.

## 8. What the second model should review

The owner is not sending version 3 for another review unless something changes the picture. If it is reviewed: the
rollback procedure and its proofs (section 7.3, appendix D.6), and the owner's steps (section 6).

## 9. Open items, not in this merge

- **For the owner later:** caching of the open pages, and opening the grain-size workbook (10.4 to 12.7 s per build;
  it stays sign-in only).
- **Item 27 is not fixed** (deferred by the owner, 2026-11-29). The tracebacks come from connections still checked out
  when the suite ends. Disposing of engines does not close those. The merge's two changes are kept: the command line
  disposes of its engine, and the suite disposes of idle engines before dropping a database. The item is on the
  Stage B list with what was learned. The tracebacks are not failures.
- **The re-run button says "a few seconds".** The spall re-run takes about 20 s on the preview. The wording is
  unchanged in this merge.
- **The branch `rollback-merge1-keep-0011`** (version 2's rollback) is superseded by the procedure of section 7.3 and
  kept, not used. Deleting it is the owner's call.
- **The papers folder rule** stays as the owner decided (section 3.3). No statement of the basis for distributing the
  PDFs is added.

## 10. The review of version 1, point by point (owner's decisions, 2026-11-29)

| Review point | Decision | Where |
|---|---|---|
| 1. Revert against a populated 0011 | Rehearse both cases with main's real commands; propose the fix | Section 7, appendix D |
| 2. All or nothing | Show the transaction; late-failure and concurrent tests; a read-only `status`; the lost-connection wording | Appendix E, section 6 steps 7 and 8 |
| 3. The open-pages note | Finding 3 approved; finding 10 added; finding 1 narrowed; finding 2 stated; HEAD observed; timing historical; counts reconciled | Note version 5; section 3.1 |
| 4. The database's checks | An appendix of the actual definitions and the tests | Appendix A, section 3.2 |
| 5. The right database and run | The confirmation; the run rule; the redaction tests; which setting wins; the recovery steps | Section 6, appendix E |
| 6. The re-run and the comparison | The exact text, the tolerance and fields, a failing case; the comparison's rules and counts | Appendix B |
| 7. Existing tests changed | The papers folder rule stays as decided | Sections 3.3 and 4 |
| 8. Missing evidence | The 14 register entries; the image's directories and the scan stated separately; the rehearsal's commit and the gap; the warning named | Appendix C, sections 1 and 5 |

## 11. The review of version 2, point by point (owner's decisions, 2026-11-30)

| Review point | Decision | Where |
|---|---|---|
| 1. The rollback procedure (a real defect) | A commit on top of the post-merge main that reverts the application changes and keeps 0011; proved on a simulated merge; rebuilt on the real main after the merge | Section 7.3, appendix D.6 |
| 2. Bind the load to the exact database and run | `--expect-host`, `--expect-port`, `--expect-database` on all three commands, `--expect-run` on the load; step 2 corrected | Section 6, appendix E |
| 3. Which bundle committed | `status` shows bundle, run and file SHA-256; step 9's rule after a lost connection; the lost acknowledgement simulated and tested | Section 6 step 9, appendix E |
| 4. The owner's steps | Section 6 rewritten: clean tree and fast-forward to the given SHA; both services' deploys; a recovery point or stop; the manifest hash; the cross-reference; what step 10 passes; one re-run each; failure before cleanup; close access first | Section 6 |
| 5. Suspending the live site | Not rehearsed; where the controls are, stated | Section 6, step 13 |

## 12. After the push: the workflow's smoke checks (version 3.1)

**What failed.** Pull request #1 at `235aad6`: both GitHub runs (push 46346432949, pull request 46346437355) passed
"Run the suite in the test image" and failed "Smoke-test the default image's default command" at:
```
test "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8001/)" = 303
```
The step after it ("Start web, worker and database with Compose") has the same check on port 8000.

**Why.** The checks were written when every page needed the password, so Home answered 303 to `/login`. In this merge
Home is open. Measured locally with this merge's image (`hypocurate:stageb-2b550d9`, `sha256:7ef5a4cd…`), signed out:

| Database | `/` | `/queries` | `/review` | `/health` |
|---|---|---|---|---|
| never migrated (the first smoke step's) | 500 (`relation "project" does not exist`) | 303 `/login` | 303 `/login` | ok, revision null |
| migrated to 0011 (the Compose step's) | 200 ("being loaded") | 303 `/login` | — | ok, 0011, at head |

Main's image (`9a27acf`) on a database never migrated: `/` 303, `/queries` 303.

Home answering 500 on a database that was never migrated does not happen on Render, where the pre-deploy migrates
before the new code serves. It is the case already noted in section 7 (a downgrade first leaves Home answering 500). It
is not fixed here; the owner chose the workflow change alone (2026-11-30).

**Why nothing caught it before.** The local suite checks the workflow file's text (`tests/test_skeleton.py`), not what
its steps do. Neither the rehearsal nor this packet ran the smoke steps.

**The change** (`.github/workflows/tests.yml`, two steps; nothing else in the workflow):
- *the default image's smoke step* (database never migrated): `/queries` must answer 303, in place of `/`. The
  protection checked is the same, on a page that still needs the password.
- *the Compose step* (database migrated): `/queries` must answer 303, and `/` must answer 200 (the open Home).

**Tested locally** (`~/hc-work/stage-b/smoke_local.sh`, outside the repository). It runs the two steps' check lines,
taken from the workflow file, against this merge's image. Step 1 runs on a fresh database never migrated. Step 2 runs on a
fresh database migrated by the image's own command, with web and worker started from the image. The development
database is not used.
- with the changed workflow: both steps pass, the worker is running, no error in the web log, `SMOKE OK`
  (`~/hc-work/stage-b/smoke_new.log`);
- the control, with the workflow before the change: both steps fail, `SMOKE FAILED`
  (`~/hc-work/stage-b/smoke_control.log`), as on GitHub.

The script is not the GitHub job. It does not use Compose's network or Compose's own migrate service, and GitHub's run
on the pushed commit is the check that counts.

**Rule 9.** A workflow change needs the owner's explicit review. This one changes only check lines; it adds no
condition and cannot skip a step. It is pushed only after the owner approves the diff.

## 13. After the merge: the run freeze the bundle named (version 4)

**What went wrong.** The grain-size example names its site run by the run's dataset freeze fingerprint, and the loader
finds the run with that freeze in the database it loads into. The build script named
`7831493794c5cc996eb1fedc7844422fa2a7624252b655599a86cfc793a23ece` as run 11's. It is not. It is the freeze of a run I
rebuilt for Stage A's A1 proof (2026-11-27) in a copy of the development database: the same claim, MPEA and the
extracted records, the fixed plan, every model call to a local stub. That run is run 16 of the preview and rehearsal
databases. It has the same 77 records and the same result, but not the same freeze: the plan a freeze covers holds the
question's hypothesis version id, which is a database row id (16 there, 10 on the live database). So its plan
fingerprint (`501f3f28…`) and its freeze differ from the live run's (`8ad45067…`, `e872ac75…`). I put it in the build
script at step 3 (2026-11-29) as run 11's without checking the value against the live database. That live runs 11 and
12 share a freeze was right: the owner checked it on the live site on 2026-11-02 (`docs/reviews/midway_publish.md`),
and the read-only check below confirms it. The value itself was never taken from the live site.

**Why the rehearsals did not catch it.** Every rehearsal was built on the same rebuilt run, so the freeze always
matched there. The development database's own runs 11 and 12 are other runs (97 records each).

**How it was caught.** At section 6 step 2 the owner compared the live `/runs/11` with the packet: the freeze differed
and everything else matched. The owner stopped there, with nothing written and nothing changed in Render. Had the load
gone on, it would have refused at step 9 ("no completed run has the dataset freeze 7831…"), also with nothing written.

**The owner's read-only check of the live database** (2026-11-30; `~/hc-work/stage-b/live_run11_readonly.sql`, every
statement a SELECT inside a read-only transaction that was rolled back; the Codespace's access rule added before and
removed after):
- runs 11 and 12 completed with `e872ac75…`, 77 records each;
- run 11's stored estimate `419.73474127880974`, standard error `62.309086460668425`, 77 records: equal to the bundle's
  expected numbers, which stay as they are;
- run 11's plan fingerprint `8ad45067…`, hypothesis version 10;
- the 10 grain-size papers' documents found: 10;
- schema `0011`.

**The fix** (pull request #2, approved by the owner on 2026-11-30, no second-model review):
- `scripts/build_example_bundle.py` names `e872ac75…`; the option `--grain-run-freeze` names a scratch database's run
  for rehearsals, and the build then prints `NOT FOR THE LIVE DATABASE: …`;
- tests (`tests/test_example_load_safety.py`): the default is the live freeze, the option overrides it and refuses a
  malformed value, the example carries the freeze given; a bundle naming a freeze no run has is refused and writes
  nothing (there was no such test before). Mutation checks: with the old constant, or with the option ignored, the first
  test fails;
- register entry `example_grain_run_freeze`, with `7831…` and its origin in its history.

Unchanged: the application code, the loader and its checks, the re-run, the stored CSV, the workflow, `render.yaml`.
On the live database the records, the result and the CSV are still read from the run at load time, and the re-run
compares the run's stored analyses with a recomputation, using the run's stored freeze. Every completed run of the
development copy re-runs exactly (12 of 12 analyses each), including runs computed by October's code (the latest on 22
October); the live run 11 was computed on 23 October, so that is evidence, not proof.

**The bundle:** the new manifest hash is `6c902591b2f128eb651b443a8ade593719ccf2c0cf58bd39f8538aac24bb6da9` (two builds
from the preview database). It differs from the reviewed build in the grain-size example's freeze only; the spall file
is byte for byte the same (section 5.1).

**The rehearsal, version 4,** on a fresh scratch database (`hc_rehearsal5`, run 16, freeze `7831…`), on `6ec28c3`: 24
checks, all passed. The 21 of version 3, with bundle 1 built with `--grain-run-freeze` set to run 16's freeze, and three
new ones:
- the default build names the live freeze and prints no warning;
- loading it there with `--expect-run 16` is refused before the confirmation (`would be loaded against run None,
  expected run 16`), nothing written;
- loading it without `--expect-run` shows `run: NONE FOUND (the load will refuse)` and the load refuses it (`no completed
  run has the dataset freeze e872ac75edb3…`), nothing written.

**The rollback:** pull request #2 changes files that merge 1 created, so the rollback `436b936` no longer applies on
top of it. After the merge of pull request #2 I make it again on the new main with the same script and repeat its
proofs (section 7.3), before the owner starts the live load.

## 14. The live load (version 5)

The owner ran section 6 on 2026-11-30, on main `de1de5a` (pull request #2's merge commit). Every step passed; the
values below are as the owner read them.

- **Steps 1 to 5:** `HEAD` `de1de5a86bcb5598d3a10be8fdf065f7ce99b08a`; the live run 11's dataset freeze `e872ac75…`;
  both services live at `de1de5a`; point-in-time recovery available (3 days); the bundle
  `cfb5c00212be0ebc3fb7d1b5eaca31062c1617e49d48fb758958597d54bff5be` with manifest `6c902591…` and no `NOT FOR THE
  LIVE DATABASE` line. (The bundle's own hash differs from build to build; the manifest is the fixed value.)
- **Step 8:** `status` printed `[]` before the load.
- **Step 9:** confirmed and loaded. The load took about 15 to 20 minutes over the network.
  - grain size: version 1, project 1, run 11; `records.csv` 2,364,929 bytes, SHA-256 `ec5bde9f…`;
  - spall strength: version 1, project 2; 30 papers, 30 readings, 841 records, 16,489 values; dataset `7fd7bdd5…`;
    `records.csv` 330,878 bytes, SHA-256 `106a3853…`.
- **Step 10:** `status` shows both examples at version 1 from this bundle; `check-files` reports `"equal": true` for
  both, built by `de1de5a`.
- **Step 11:** signed out, Home, both Results pages and both CSV files are right. Signed in, one re-run each: grain
  size matched all 12 stored analyses; spall strength matched (178 records).
- **Step 12:** the Codespace's access rule is removed from Render; the two earlier rules are unchanged.

**The rollback, made again on the new main** (section 7.3) before the load, and not used: commit `e33455f` on the local
branch `rollback-merge1-de1de5a`, unpushed. Because pull request #2 changed files that merge 1 created, it reverts pull
request #2 and then merge 1, keeping the same six files (`~/hc-work/stage-b/make_rollback2.sh`). Its tree is the
intended tree (main before merge 1, `9a27acf`, plus the six kept files) and the same tree as the earlier rollback
`436b936`. The whole suite: 3090 passed. Image `hypocurate:rollback-e33455f`,
`sha256:a363e7e9920db3eb0f242bea505802c94e443e8de1e92a39a7eb4c6841e53097`. The loaded-database check on a copy of the
rehearsal database: pre-deploy at `0011`, every project address 303 signed out and 404 signed in, no project content
anywhere, the worker running. It still reverts the workflow's smoke checks too; if it is ever used, that part needs the
owner's review (rule 9).

**The public copy.** Its scan flagged the made-up host in section 5.2 and in one test
(`tests/test_example_load_safety.py`): written in the shape of a Render database host, though not the live database's.
Both now read `db-another.example.com` and `db-other.example.com`; the test still refuses a host that is not the
expected one. Because the scan reads every version in the history, `scripts/publish/replacements.txt` gains the two
old strings as literal lines, so the public copy's older versions are rewritten too (owner, 2026-11-30).

## 15. After the live load: the rollback made again, and the images kept (version 5.1)

Pull request #3 (merge commit `2ada0e7`) changed a file merge 1 created, so the rollback was made again on main
`2ada0e7` (`~/hc-work/stage-b/make_rollback3.sh`): commit `db673e7` on the local branch `rollback-merge1-2ada0e7`,
unpushed. It reverts pull request #3, pull request #2 and merge 1, and keeps the same six files. Its tree is the
intended tree (main before merge 1, `9a27acf`, plus the six kept files), the same tree as the earlier rollbacks.
- the whole suite: 3090 passed (a fresh run; see the disk incident below);
- its image `hypocurate:rollback-db673e7`,
  `sha256:e0226b775da0843b61bbd5a969633fa64ab0b2c9bead4549d18367b593578ccf`;
- the loaded-database check on a copy of the rehearsal database (`hc_rollback_check4`): pre-deploy at `0011`, all 14
  project addresses 303 signed out and 404 signed in, no project content anywhere, the worker running.

The image of the live code, main `2ada0e7`: `hypocurate:main-2ada0e7`,
`sha256:8cccefdca22efb33905bafb3307ad6b27db2f076fa83769ef759343b0c80d1b8` (built locally; Render builds its own).

Superseded and removed from the Codespace (owner, 2026-11-30): the rollback `e33455f` (section 14) and the rollback
`436b936` made on `7bea50a` before pull request #2, whose image was `hypocurate:rollback-436b936`,
`sha256:7dad97919f86625e8605e6dbb99c16fc74c6eca265afc397c3500b3ad47e7287` (its tree `78199c9…`, suite 3090 passed,
the loaded-database check passed). The other images removed (`stageb-2b550d9`, `stageb-b09c2d4`, `main-9a27acf`, `rollback-373e686`, `rollback-c1a7efb`,
`rollback-e33455f`) have their digests recorded in sections 5.1, 7.3 and 14 and Appendix D.

**The public copy.** Built from main `2ada0e7` with the two new filter lines (section 14) and scanned: clean (every
check passed, 2267 file versions and 577 commit messages). The owner pushed it on 2026-11-30: `hypocurate-public` moved
`d233e32..0b24a47`.

**A disk incident during the rollback's first suite run.** Building the live code's image while the suite ran filled
the Codespace's disk. The local Postgres stopped and its crash recovery could not finish without space. Clearing
Docker's build cache freed 2.1 GB; Postgres then recovered by itself. The kept databases were checked afterwards: the
development database (at `0010`, its runs and freezes as before), `hc_preview` (the same manifest `6c902591…`) and
`hc_rehearsal5`. That suite run's result was void and is not counted; the suite above is a fresh run. Nothing on the
live site was involved. For merge 2 (owner): no image is built while the suite runs, and the clean-up is done
first, so merge 2 starts with room.

## Appendix A. Migration 0011's checks, as the database reports them

Read from the database's catalogue (`pg_constraint`, `pg_get_constraintdef`, `pg_indexes`, `pg_trigger`) on the
scratch database `hc_revert_empty` at 0011, not from the migration's source. The model (`hypocurate/db/models.py`)
mirrors these, and `tests/test_migrations.py` compares the model with the migrated database.

### A.1 Triggers (all seven tables)

| Table | Trigger | When | Events | Level | Function |
|---|---|---|---|---|---|
| each of the seven | `hc_<table>_append_only` | BEFORE | UPDATE OR DELETE | each row | `hc_append_only()` |
| each of the seven | `hc_<table>_no_truncate` | BEFORE | TRUNCATE | each statement | `hc_append_only()` |

Tested: `test_migrations_step0011.py::test_every_new_table_is_append_only`, for each table × UPDATE, DELETE and
TRUNCATE CASCADE, checking the refusal comes from the trigger ("is append-only"), not from a foreign key.
`test_the_downgrade_refuses_while_any_new_table_holds_a_row` checks the downgrade.

### A.2 Unique indexes with a condition (not constraints)

| Table | Index | Definition |
|---|---|---|
| `reading` | `uq_reading_one_import` | `UNIQUE (project_paper_id) WHERE kind = 'imported'` |
| `reader_value` | `uq_reader_value_one_used` | `UNIQUE (record_id, field) WHERE used` |
| `project_result` | `uq_project_result_one_stored` | `UNIQUE (project_id) WHERE kind = 'stored'` |

### A.3 Constraints

**`project`**

| Constraint | Kind | Definition (from the database) |
|---|---|---|
| `ck_project_bundle_sha256` | check | `CHECK ((bundle_sha256 ~ '^[0-9a-f]{64}$'::text))` |
| `ck_project_claim` | check | `CHECK (((claim = btrim(claim)) AND ((length(claim) >= 1) AND (length(claim) <= 500))))` |
| `ck_project_created_by` | check | `CHECK (((created_by = btrim(created_by)) AND ((length(created_by) >= 1) AND (length(created_by) <= 200))))` |
| `ck_project_kind` | check | `CHECK ((kind = 'example'::text))` |
| `ck_project_one_test_source` | check | `CHECK (((run_id IS NULL) <> (plan_key IS NULL)))` |
| `ck_project_plan_key` | check | `CHECK (((plan_key IS NULL) OR (plan_key ~ '^[a-z][a-z0-9_]{1,62}$'::text)))` |
| `ck_project_plan_pair` | check | `CHECK (((plan_key IS NULL) = (plan_sha256 IS NULL)))` |
| `ck_project_plan_sha256` | check | `CHECK (((plan_sha256 IS NULL) OR (plan_sha256 ~ '^[0-9a-f]{64}$'::text)))` |
| `ck_project_profile` | check | `CHECK ((profile ~ '^[a-z][a-z0-9_]{1,62}$'::text))` |
| `ck_project_profile_sha256` | check | `CHECK ((profile_sha256 ~ '^[0-9a-f]{64}$'::text))` |
| `ck_project_replace_reason` | check | `CHECK (((replace_reason IS NULL) OR ((replace_reason = btrim(replace_reason)) AND ((length(replace_reason) >= 1) AND (length(replace_reason) <= 500)))))` |
| `ck_project_replaces` | check | `CHECK ((((version = 1) AND (replaces_version IS NULL) AND (replace_reason IS NULL)) OR ((version > 1) AND (replaces_version IS NOT NULL) AND (replaces_version = (version - 1)) AND (replace_reason IS NOT NULL))))` |
| `ck_project_slug` | check | `CHECK ((slug ~ '^[a-z0-9][a-z0-9-]{2,59}$'::text))` |
| `ck_project_title` | check | `CHECK (((title = btrim(title)) AND ((length(title) >= 1) AND (length(title) <= 200))))` |
| `ck_project_version` | check | `CHECK ((version >= 1))` |
| `fk_project_run_id` | foreign key | `FOREIGN KEY (run_id) REFERENCES run(id)` |
| `fk_project_slug_replaces_version` | foreign key | `FOREIGN KEY (slug, replaces_version) REFERENCES project(slug, version)` |
| `pk_project` | primary key | `PRIMARY KEY (id)` |
| `uq_project_slug_version` | unique | `UNIQUE (slug, version)` |

**`project_paper`**

| Constraint | Kind | Definition (from the database) |
|---|---|---|
| `ck_project_paper_data_file` | check | `CHECK (((data_file IS NULL) OR (data_file ~ '^data/papers/[a-z0-9_-]+/[^/]+[.]pdf$'::text)))` |
| `ck_project_paper_doi` | check | `CHECK (((doi IS NULL) OR (doi ~ '^10[.][0-9]{4,9}/\S+$'::text)))` |
| `ck_project_paper_first_author` | check | `CHECK (((first_author IS NULL) OR ((first_author = btrim(first_author)) AND ((length(first_author) >= 1) AND (length(first_author) <= 200)))))` |
| `ck_project_paper_journal` | check | `CHECK (((journal IS NULL) OR ((journal = btrim(journal)) AND ((length(journal) >= 1) AND (length(journal) <= 200)))))` |
| `ck_project_paper_label` | check | `CHECK (((label = btrim(label)) AND ((length(label) >= 1) AND (length(label) <= 200))))` |
| `ck_project_paper_material` | check | `CHECK (((material IS NULL) OR ((material = btrim(material)) AND ((length(material) >= 1) AND (length(material) <= 200)))))` |
| `ck_project_paper_one_source` | check | `CHECK (((data_file IS NULL) <> (document_id IS NULL)))` |
| `ck_project_paper_pages` | check | `CHECK (((pages IS NULL) OR (pages >= 1)))` |
| `ck_project_paper_pdf_sha256` | check | `CHECK ((pdf_sha256 ~ '^[0-9a-f]{64}$'::text))` |
| `ck_project_paper_position` | check | `CHECK (("position" >= 1))` |
| `ck_project_paper_title` | check | `CHECK (((title IS NULL) OR ((title = btrim(title)) AND ((length(title) >= 1) AND (length(title) <= 500)))))` |
| `ck_project_paper_year` | check | `CHECK (((year IS NULL) OR ((year >= 1900) AND (year <= 2100))))` |
| `fk_project_paper_document_id` | foreign key | `FOREIGN KEY (document_id) REFERENCES document(id)` |
| `fk_project_paper_project_id` | foreign key | `FOREIGN KEY (project_id) REFERENCES project(id)` |
| `pk_project_paper` | primary key | `PRIMARY KEY (id)` |
| `uq_project_paper_project_id_label` | unique | `UNIQUE (project_id, label)` |
| `uq_project_paper_project_id_position` | unique | `UNIQUE (project_id, "position")` |

**`reading`**

| Constraint | Kind | Definition (from the database) |
|---|---|---|
| `ck_reading_cost` | check | `CHECK (((cost_usd IS NULL) OR (cost_usd >= (0)::numeric)))` |
| `ck_reading_cost_imported_only` | check | `CHECK (((cost_usd IS NULL) OR (kind = 'imported'::text)))` |
| `ck_reading_cost_pair` | check | `CHECK (((cost_usd IS NULL) = (cost_source IS NULL)))` |
| `ck_reading_cost_source` | check | `CHECK (((cost_source IS NULL) OR ((cost_source = btrim(cost_source)) AND ((length(cost_source) >= 1) AND (length(cost_source) <= 200)))))` |
| `ck_reading_imported_by` | check | `CHECK (((imported_by = btrim(imported_by)) AND ((length(imported_by) >= 1) AND (length(imported_by) <= 200))))` |
| `ck_reading_kind` | check | `CHECK ((kind = 'imported'::text))` |
| `ck_reading_paper_info` | check | `CHECK ((jsonb_typeof(paper_info) = 'object'::text))` |
| `ck_reading_profile` | check | `CHECK ((profile ~ '^[a-z][a-z0-9_]{1,62}$'::text))` |
| `ck_reading_profile_sha256` | check | `CHECK ((profile_sha256 ~ '^[0-9a-f]{64}$'::text))` |
| `ck_reading_reader` | check | `CHECK (((reader = btrim(reader)) AND ((length(reader) >= 1) AND (length(reader) <= 200))))` |
| `ck_reading_reader_sha256` | check | `CHECK ((reader_sha256 ~ '^[0-9a-f]{64}$'::text))` |
| `ck_reading_source_sha256` | check | `CHECK ((source_sha256 ~ '^[0-9a-f]{64}$'::text))` |
| `fk_reading_project_paper_id` | foreign key | `FOREIGN KEY (project_paper_id) REFERENCES project_paper(id)` |
| `pk_reading` | primary key | `PRIMARY KEY (id)` |

**`reader_record`**

| Constraint | Kind | Definition (from the database) |
|---|---|---|
| `ck_reader_record_label` | check | `CHECK (((label = btrim(label)) AND ((length(label) >= 1) AND (length(label) <= 500))))` |
| `ck_reader_record_position` | check | `CHECK (("position" >= 0))` |
| `ck_reader_record_seen_only` | check | `CHECK ((jsonb_typeof(seen_only_in_figures) = 'array'::text))` |
| `fk_reader_record_reading_id` | foreign key | `FOREIGN KEY (reading_id) REFERENCES reading(id)` |
| `pk_reader_record` | primary key | `PRIMARY KEY (id)` |
| `uq_reader_record_reading_id_position` | unique | `UNIQUE (reading_id, "position")` |

**`reader_value`**

| Constraint | Kind | Definition (from the database) |
|---|---|---|
| `ck_reader_value_field` | check | `CHECK ((field ~ '^[a-z][a-z0-9_]{0,62}$'::text))` |
| `ck_reader_value_location` | check | `CHECK (((location IS NULL) OR (length(location) <= 2000)))` |
| `ck_reader_value_page` | check | `CHECK (((page IS NULL) OR (page >= 1)))` |
| `ck_reader_value_position` | check | `CHECK (("position" >= 0))` |
| `ck_reader_value_quote` | check | `CHECK (((quote IS NULL) OR (length(quote) <= 2000)))` |
| `ck_reader_value_raw` | check | `CHECK (((jsonb_typeof(raw) = 'object'::text) AND ((raw ->> 'field'::text) = field) AND ((raw ->> 'tag'::text) = tag)))` |
| `ck_reader_value_status` | check | `CHECK ((status = ANY (ARRAY['usable'::text, 'alternate'::text, 'not_readable'::text, 'unknown_field'::text, 'tag_not_allowed'::text, 'not_carried'::text])))` |
| `ck_reader_value_tag` | check | `CHECK ((tag = ANY (ARRAY['stated'::text, 'calculated'::text, 'figure'::text, 'figure_by_eye'::text, 'reference'::text, 'assumed'::text])))` |
| `ck_reader_value_text` | check | `CHECK ((length(text) <= 2000))` |
| `fk_reader_value_record_id` | foreign key | `FOREIGN KEY (record_id) REFERENCES reader_record(id)` |
| `pk_reader_value` | primary key | `PRIMARY KEY (id)` |
| `uq_reader_value_record_id_position` | unique | `UNIQUE (record_id, "position")` |

**`project_result`**

| Constraint | Kind | Definition (from the database) |
|---|---|---|
| `ck_project_result_code_version` | check | `CHECK (((code_version = btrim(code_version)) AND ((length(code_version) >= 1) AND (length(code_version) <= 200))))` |
| `ck_project_result_computed_by` | check | `CHECK (((computed_by = btrim(computed_by)) AND ((length(computed_by) >= 1) AND (length(computed_by) <= 200))))` |
| `ck_project_result_dataset_sha256` | check | `CHECK ((dataset_sha256 ~ '^[0-9a-f]{64}$'::text))` |
| `ck_project_result_kind` | check | `CHECK ((kind = ANY (ARRAY['stored'::text, 're_run'::text])))` |
| `ck_project_result_matches` | check | `CHECK (((kind = 'stored'::text) = (matches_stored IS NULL)))` |
| `ck_project_result_numbers` | check | `CHECK ((jsonb_typeof(numbers) = 'object'::text))` |
| `fk_project_result_project_id` | foreign key | `FOREIGN KEY (project_id) REFERENCES project(id)` |
| `pk_project_result` | primary key | `PRIMARY KEY (id)` |

**`project_file`**

| Constraint | Kind | Definition (from the database) |
|---|---|---|
| `ck_project_file_built_by` | check | `CHECK (((built_by = btrim(built_by)) AND ((length(built_by) >= 1) AND (length(built_by) <= 200))))` |
| `ck_project_file_code_version` | check | `CHECK (((code_version = btrim(code_version)) AND ((length(code_version) >= 1) AND (length(code_version) <= 200))))` |
| `ck_project_file_content` | check | `CHECK (((octet_length(content) >= 1) AND (octet_length(content) <= 20971520)))` |
| `ck_project_file_name` | check | `CHECK ((name = 'records.csv'::text))` |
| `ck_project_file_sha256` | check | `CHECK ((sha256 = encode(sha256(content), 'hex'::text)))` |
| `fk_project_file_project_id` | foreign key | `FOREIGN KEY (project_id) REFERENCES project(id)` |
| `pk_project_file` | primary key | `PRIMARY KEY (id)` |
| `uq_project_file_project_id_name` | unique | `UNIQUE (project_id, name)` |


**Nullability of the columns the cost and file checks read:** `reading.kind` NOT NULL; `reading.cost_usd` and
`reading.cost_source` nullable; `project_file.project_id`, `name`, `content` and `sha256` NOT NULL. So
`ck_reading_cost_imported_only` (`cost_usd IS NULL OR kind = 'imported'`) is never unknown: when `cost_usd` is
null it is true, otherwise `kind` is a value. `ck_project_file_sha256` and `ck_project_file_content` read NOT NULL
columns only.

**What ties children and files to their version.** Every child has a NOT NULL foreign key to its parent:
`project_paper.project_id` → `project.id`, `reading.project_paper_id` → `project_paper.id`,
`reader_record.reading_id` → `reading.id`, `reader_value.record_id` → `reader_record.id`, `project_result.project_id`
and `project_file.project_id` → `project.id`. Each version is its own `project` row (`uq_project_slug_version`), so a
child belongs to exactly one version. `fk_project_slug_replaces_version` and `ck_project_replaces` make version N > 1
name version N − 1 of the same slug, with its reason. `uq_project_file_project_id_name` allows one stored file of each
name per version.

### A.4 The tests that show each refused

`tests/test_migrations_step0011.py` (each inserts a row that breaks one rule and expects the database to refuse it):
- versions: `test_a_corrected_load_is_the_next_version_with_a_reason`, `test_a_version_out_of_order_or_without_a_reason_is_refused` (3 cases),
  `test_a_version_cannot_replace_one_that_was_never_loaded`, `test_a_slug_and_version_are_loaded_once`,
  `test_a_project_tests_either_a_site_run_or_a_locked_offline_plan`;
- papers: `test_a_paper_may_be_a_pdf_in_any_one_folder_under_data_papers`, `test_a_paper_file_outside_one_folder_under_data_papers_is_refused` (paths outside one folder),
  `test_a_paper_is_a_file_or_a_document_never_neither`, `test_a_paper_s_title_author_year_journal_and_doi_are_checked` (out-of-range year, malformed DOI and others),
  `test_a_paper_may_carry_its_title_author_year_journal_and_doi`;
- readings and costs: `test_one_imported_reading_per_paper_and_its_cost_names_its_source`,
  `test_a_cost_is_never_negative_and_a_cost_and_its_source_come_together` (new: a negative cost, a source without a
  cost, a cost without a source refused; both or neither accepted),
  `test_only_an_imported_reading_stores_a_cost` (with the kind check lifted as merge 2 will, a `first_read` or
  `re_read` with a cost is refused by `ck_reading_cost_imported_only` and accepted without one),
  `test_a_reading_holds_its_paper_level_facts_as_an_object`;
- values: `test_a_value_s_stored_form_names_its_own_field_and_tag`, `test_one_used_value_per_record_and_field`,
  `test_a_value_tag_outside_version_2_s_tags_is_refused`;
- results: `test_one_stored_result_and_a_re_run_says_whether_it_matches`;
- stored files: `test_a_stored_file_is_one_per_name_named_from_the_list_and_its_hash_is_of_its_bytes` (a second file
  of the same name, a name not on the list, a SHA-256 not of the bytes, empty content), and
  `test_a_stored_file_is_at_most_the_size_limit` (new: 20 MB accepted, one byte more refused);
- the whole: `test_every_new_table_is_append_only`, `test_the_downgrade_refuses_while_any_new_table_holds_a_row`.

`tests/test_example_load_safety.py::test_the_database_enforces_one_row_per_slug_and_version_even_without_the_lock`
shows `uq_project_slug_version` refusing a duplicate version written outside the loader.

**An older version's file.** `test_web_open_pages.py::test_after_a_corrected_version_the_csv_is_that_versions_stored_file_and_the_older_pages_stay_readable`
(new): after version 2, the CSV address answers with version 2's stored bytes exactly (an HTTP assertion against that
version's `project_file` row, with every builder replaced by one that fails), names `v2` in its file name, ignores a
`?version=1`, and version 1's Records step stays readable with `?version=1`.

## Appendix B. The re-run and the comparison without the plan

### B.1 What a re-run compares (`hypocurate/projects/results.py`)

- **Tolerance:** `RERUN_TOLERANCE = 1e-9`, relative: `|re-run − stored| ≤ 1e-9 × max(1, |stored|)`, so absolute
  below 1. Counts are whole numbers, so they agree only when equal.
- **Missing and non-finite values** (`same`): two missing values agree; a value missing on one side differs; a NaN or
  infinite number agrees with nothing, itself included. *Fixed in this version:* before, an infinite stored value
  agreed with any finite one, because the tolerance itself became infinite.
- **Grain size** (`grain_rerun`): the run's frozen records rebuilt from the stored rows, the same statistics function
  (`analysis.analyse`), and every stored analysis of the run (pooled, per source and sensitivity; 12 on the preview)
  compared on records, alloys, groups, residual degrees of freedom, slope, standard error and p-value. The number of
  analyses must match. The dataset fingerprint is the run's stored freeze; it is **not** recomputed, and the screen
  says so.
- **Spall** (`spall_test`, `compare_spall`): plan v2.1's test on the stored records, compared on the primary set's
  eligible records, papers, materials, slope, standard error and p-value. The dataset fingerprint **is** recomputed
  from the stored records and must be equal.
- **Stored, never changed:** a re-run is its own `project_result` row of kind `re_run`, with `matches_stored`.
- **The test of a value beyond tolerance:** `tests/test_project_result.py::test_the_re_run_tolerance_and_missing_and_non_finite_values`
  (a slope 3e-9 relative beyond is reported as `k: stored -0.0373, re-run …`; half the tolerance agrees; a missing
  p-value is reported; NaN and infinity never agree). Also `test_a_re_run_that_differs_says_what_differs`,
  `test_a_grain_size_re_run_that_reads_a_value_differently_is_caught` (a 0.1% change in what the rebuild reads is
  caught) and `test_the_re_run_button_stores_a_re_run_and_says_what_differs` (the screen says "differs" and what).

### B.2 The screen text (the preview, this version, quoted from the rendered pages)

The grain-size example on the preview is a run of run 11's shape (run 16 of the A1 proofs, 77 records), so its numbers
are not live run 11's.

**Grain size, after "Re-run the test", signed in:**
> Re-run finished: the same numbers as stored (every one of the run's 12 stored analyses). Stored / Re-run: Slope
> 419.7 / 419.7; Uncertainty (one standard error) 62.3 / 62.3; Records 77 / 77. Run by preview check. The same records
> and the same locked plan, the statistics again: a few seconds, no model call. It never changes the stored result.
> The re-run rebuilds the run's frozen records from the stored rows and checks every stored analysis. The dataset
> fingerprint is the one stored when the dataset was frozen; it is not recomputed.

**Spall, after "Re-run the test", signed in:**
> Re-run finished: the same numbers as stored. Stored / Re-run: Slope -0.037 / -0.037; Uncertainty (one standard
> error) 0.122 / 0.122; Records 178 / 178. Run by preview check. The same records and the same locked plan, the
> statistics again: a few seconds, no model call. It never changes the stored result. The re-run rebuilds the records
> from the stored rows, recomputes the dataset fingerprint from them, and compares it and the plan's numbers with the
> stored ones.

**Without signing in** the same box reads "Latest re-run, 29 Nov 2026, 22:23 UTC: the same numbers as stored …",
without "Run by", after "Sign in to re-run the test."

**When a re-run differs** the box is styled as a difference and reads "Re-run finished: differs from the stored
result." followed by the side-by-side numbers and "What differs: <each difference>." (tested in
`test_the_re_run_button_stores_a_re_run_and_says_what_differs`).

### B.3 The comparison without the plan (grain size only; for spall it is stored and not shown)

**Screen text (preview):**
> Without the plan's rules, the same data give a slope of 194.7 ± 45.0 MPa·µm^0.5 from 153 records in 40 papers or
> datasets (the plan's test: 77 records in 20 papers or datasets). This is a comparison, not a second test: it has no
> verdict. The locked plan's test is the only basis for the verdict.
> Switched off: every rule of the plan for which records the test uses (its scope, exclusion and duplicate rules).
> Kept as in the test: the model, one baseline per alloy, at least two grain sizes per alloy, and the grouping (each
> paper; the Texas A&M dataset as one group). A record with no paper of its own counts as its own group here; the test
> leaves it out. Every record that gives both a grain size and a yield strength is used.

The sentence on the basis of the verdict and the counts beside the plan's test are new in this version
(`test_the_comparison_names_what_is_switched_off_and_kept_with_counts_beside_both_and_the_basis_of_the_verdict`
checks the wording against the computed numbers). A folded table, "What each of the plan's rules changes on its own",
gives each scope rule alone (phase, test type, room temperature) and all three together, with records and alloys.

**Run 11's numbers before and after the grouping change** (stop 4): the comparison computed on the run of run 11's
shape gave 194.7 ± 45.0 from 153 of 212 records, 27 alloys, 40 groups, before and after; the two outputs were
compared as whole JSON and were byte-identical. That shows the change kept this example's numbers; it does not show
that `comparison_group` is right in general, which `test_the_comparison_groups_each_record_as_the_test_does_texas_am_as_one_dataset`
covers on a Texas A&M case.

## Appendix D. The revert, rehearsed

Images: main `hypocurate:main-9a27acf` (`sha256:4f87104948861231bb5ac93ab4b18a48175f729f458e6252f1489c72be67e65b`),
the rollback `hypocurate:rollback-373e686` (`sha256:50eb5bd28e3c8f80598554f378d80f88c46d975941b97c8b05914aefc42a70b8`),
this merge `hypocurate:stageb-b09c2d4` (`sha256:1d2db6c0314c61f670dc61fc21760ea9994b5c45bdf962f97883318fe769ca26`).
Each run as Render runs it: `HYPOCURATE_ENV=production`, the pre-deploy command, then the web service (the image's
default command, uvicorn) and the worker (`python -m hypocurate.worker`), on the local database server. Script:
`~/hc-work/stage-b/revert_try.sh`; logs beside it. Databases:
- *loaded*: `hc_revert_full`, a copy of `hc_rehearsal` (0011, grain size v1 and spall v1 and v2, three stored files);
- *empty*: `hc_revert_empty`, built like the live one and upgraded to 0011, nothing loaded (copies `_a` and `_b`).

**D.1 Main's code on the loaded database.**
- Pre-deploy: exit 1, `alembic.util.exc.CommandError: Can't locate revision identified by '0011'`.
- Started anyway: `/health` 200, `{"web":"ok","database":"ok",…,"schema":{"revision":"0011","at_head":false}}`;
  signed in, `/`, `/queries`, `/runs/16`, `/review`, `/sources` 200; the worker started and logged "worker idle:
  nothing to claim; database reachable"; no error in the web log.

**D.2 Main's code on the empty database.** The same: pre-deploy exit 1 with the same error; started anyway, the same
answers.

**D.3 Downgrading first with the merged code.**
- Empty, without `--confirm-data-loss` in production: refused, exit 2.
- Empty, with it: `schema at 0010`, exit 0. Then main's pre-deploy: `schema at 0010`, exit 0; `/health` 200 with
  `at_head: true`; signed-in pages 200; worker idle.
- The gap: the merged code at 0010 answered `/health` 200 (`at_head: false`), `/help` 200, but `/` 500, `/projects`
  500 and `/projects/grain-size-fcc-run-11` 503.
- Loaded, with it: exit 1, `migration 0011 holds data: downgrade refused`; the database stayed at 0011 with its 3
  versions.

**D.4 Two upgrades at once** (the merged image, on the empty copy after D.3 took it to 0010): both started within 1 ms
of each other, both exited 0 with `schema at 0011`; the database held 0011 and all seven tables.

**D.5 Version 2's rollback commit (`373e686`; superseded by D.6, kept for the record).** It showed that main's code
with 0011 kept deploys and runs at 0011; it did not show what a pull request back to main would contain (D.6).
- Loaded: pre-deploy `schema at 0011`, exit 0; `/health` 200 with `at_head: true`; signed in, `/`, `/queries`,
  `/runs/16`, `/review`, `/sources` 200; worker idle; no error in the web log; afterwards the database still held
  grain size v1, spall v1 and v2 and three stored files.
- Empty: the same answers.
- Its migration and data-model tests (`test_migrations.py`, `test_migrations_step0010.py`,
  `test_migrations_step0011.py`, `test_data_model.py`): 254 passed. Its whole suite (packet version 2): 3,088 passed, 0 failed.

**D.6 The rollback, corrected (packet version 3).**
- *Version 2's procedure tried:* on a copy of `rollback-merge1-keep-0011`, merging the simulated post-merge main
  (`a01852e`) brought in `hypocurate/projects/` (`__init__.py`, `bundle.py`, `cli.py`, …) and `OPEN_PROJECT_SLUGS` in
  `hypocurate/web/app.py`, with a conflict in `tests/test_migrations_step0011.py` only. The merge was aborted and the
  copy removed.
- *The corrected rollback:* `make_rollback.sh` on the simulated merge `a01852e` gave commit `c1a7efb`, tree
  `78199c9bdf391677a7c41ad1dba35d3c21739668`, equal to the intended tree built from main (`9a27acf`) plus the six kept
  files from the merge. The files differing from main before the merge are exactly the six kept ones.
- *Its image:* `sha256:9eeb5133b0f23e95407e62b8ba377a4b349e681b6e225383431c2e226783d888`.
- *On `hc_rollback_check`* (loaded): pre-deploy `schema at 0011`; `/health` `at_head: true`. For both examples, the
  address, `/claim`, `/result`, `/records`, `/export`, `/result?version=1` and `/export/records.csv` answered 303 to
  `/login` signed out and 404 signed in. Home was checked both ways. No response matched any project-content pattern.
  `/queries`, `/runs/16`, `/review` and `/sources` answered 200 signed in; the worker was idle; the web log was
  clean; afterwards the database still held 3 versions and 3 files.
- *The control:* the merged image (`2b550d9`) on the same database: the spall CSV answered 200 signed out with
  content, and the grain-size Result answered 200 with content.
- *Its whole suite:* 3,090 passed, 0 failed, 47:49 (log `~/hc-work/stage-b/suite_c1a7efb.log`; AdminShutdown 12, of the kind described in section 1).

**Not rehearsed:** Render's own dashboard rollback (whether it runs the pre-deploy command), and suspending the web
service.

## Appendix E. All or nothing, and the right database

### E.1 The transaction

`hypocurate/projects/bundle.py`:
- `load` (line 142) reads and checks the bundle (SHA-256, the manifest's hashes) before connecting, then calls
  `run_transaction(engine, run)` (line 164). `run_transaction` (`hypocurate/db/retry.py`, line 38) is
  `with engine.begin() as conn: return fn(conn)`: one transaction, committed when `run` returns, rolled back on any
  exception. It retries the whole transaction only on a deadlock or serialization failure (SQLSTATE 40P01, 40001),
  after the rollback.
- Inside, in order: the loader's advisory lock (`pg_advisory_xact_lock`, line 155, released at commit or rollback);
  the schema check; the confirmed preview taken again (line 159); then for each example (line 162) `_load_example`:
  the `project` row (line 223), each paper (293), its reading (304), records (314) and values (326), the result (361)
  and the stored file (`_store_records_csv`, line 239; insert at 248).
- Nothing outside the seven tables is written. For grain size the CSV is built by `workbook.records_csv`, which reads
  the run's committed rows through its own read-only snapshot connection, and is then inserted in the load's
  transaction.

### E.2 The tests (`tests/test_example_load_safety.py`)

- `test_a_late_failure_leaves_every_table_as_it_was_and_the_same_bundle_then_loads` (3 cases): a real database error
  (`SELECT 1 / 0`) after the first example is fully inserted, its stored file included, during the second example's
  paper, its result, or just after its stored file is inserted. Seen from a separate engine, the row count of **every
  table in the database** equals the count before; the same bundle then loads, adding exactly 2 projects, 2 papers,
  2 readings, 2 records, 4 values, 2 results and 2 files, and nothing to any other table.
- `test_a_connection_lost_during_the_load_writes_nothing_and_the_command_says_run_status`: the loader's own database
  session is terminated (`pg_terminate_backend`) during the second example; every table is as before; the command
  prints "the connection to the database failed during the load … either all of the bundle was written or none of
  it. Run 'hypocurate examples status' …" and never "nothing written" after the confirmation.
- `test_two_loads_started_together_publish_once_and_never_a_partial_or_duplicate_version`: the first load is held
  inside its transaction after its first example; the second waits on the advisory lock (seen in `pg_locks`), and
  nothing of the first is visible before its commit; released, the first commits both examples and the second is
  refused ("does not follow"); exactly one version 1 of each slug, two files.
- `test_the_database_enforces_one_row_per_slug_and_version_even_without_the_lock`.
- `test_the_database_changing_between_the_confirmation_and_the_load_refuses_it`.
- `test_with_two_completed_runs_of_the_freeze_the_earliest_is_used_and_named`: two completed runs of the same query
  with the same freeze (the second a re-run, as live run 12 is): `match_run` returns the earlier; the loaded project's
  `run_id` is the earlier; its stored CSV equals the earlier run's CSV; the confirmation names the earlier and lists
  the later as not used, with the rule.
- `test_a_run_number_that_is_not_finite_is_refused_not_passed`.
- `test_the_load_shows_where_and_what_before_writing_and_writes_only_on_yes`: "", "no", "y", "YES please" and "Yes"
  write nothing; "yes" writes; the printed text holds host, port and database, the schema, the bundle's SHA-256, the
  build's contents lines, the version lines, and no password.
- `test_a_published_slug_is_shown_as_public_at_once`, `test_the_build_and_the_load_print_the_same_contents_lines`.
- `test_status_lists_every_version_with_its_counts_and_files_and_is_read_only`: every statement it sends is the
  read-only transaction setting or a SELECT.
- `test_no_output_or_log_line_holds_the_address_or_the_password` (6 cases: an unreachable database, a refusal, an
  unexpected error whose own text holds the address and password, a connection lost mid-load, `status`,
  `check-files`): with a made-up password in the address, neither the address nor the password appears in standard
  output, standard error or any log record (all loggers at DEBUG), and no traceback is printed.
- `test_the_address_comes_from_the_environment_only_and_a_dotenv_file_is_not_read`: with a `.env` holding another
  address in the working folder and `DATABASE_URL` not set, the command asks at the hidden prompt; with
  `DATABASE_URL` set, it uses it and does not ask.

**Added for packet version 3:**
- `test_a_database_that_is_not_the_expected_one_is_refused_before_anything_is_read_or_written` (9 cases: a wrong host,
  port or database name, on load-bundle, status and check-files): one line, `refused, nothing read or written: the
  database is not the expected one: …`; no SQL statement sent; no confirmation asked; nothing written.
- `test_the_expected_database_given_exactly_lets_each_command_go_on` (the host compared without regard to case).
- `test_an_unexpected_run_is_refused_before_the_confirmation_and_the_expected_one_loads`: two completed runs with the
  same freeze; `--expect-run <the later>` is refused before the confirmation, and nothing written; `--expect-run <the
  earlier>` loads against it.
- `test_two_builds_of_the_same_examples_have_the_same_manifest_hash_and_the_confirmation_shows_it`: builds at two
  times differ in zip SHA-256, agree in manifest hash, and other examples give another manifest hash.
- `test_a_commit_whose_acknowledgement_is_lost_is_reported_as_uncertain_and_status_shows_this_bundle`: simulated at
  the database driver. The server commits the load, and the client then receives a connection error in place of the
  reply. It is not a real network fault, but it is what the client sees when the acknowledgement is lost. The command
  prints the "either all … or none" message, and `status` then shows both versions with this bundle's SHA-256 and
  their stored files' SHA-256, equal to the stored rows.

**Mutation checks** (each made on purpose, its test failing, then undone): a commit after each example (4 tests
fail); the latest run instead of the earliest (1); no loader lock (1); no scrubbing (1: the unexpected error whose
text holds the address; the other paths never print it); "Yes" accepted (1); no re-check inside the transaction (1);
the NaN check removed (1).

## Appendix C. The register entries this merge adds (14)

Each entry as `hypocurate/assumptions.json` holds it: its statement, the settings it names (`tests/test_assumptions.py`
checks that each exists and holds the value shown) and the tests that cover what it says. Reworded since version 1,
each with its earlier wording in its history: `example_number_tolerance` and `result_comparison_without_plan`
(version 2), `example_load_confirmation_and_run_rule` (version 3); `open_pages_without_sign_in` has the wording
before the stop 3 review in its history.

**C1. `open_pages_without_sign_in`: Example projects readable without signing in.** Without signing in, a visitor may read, with GET only: Home, the projects list, Help, the assumptions register, and each published example's address, its eight steps and its records CSV. A project opens only when its slug is on the published list (the two examples), checked before any database connection, AND every version of the slug is of the kind 'example'; an unknown or missing kind is closed. The database check has a statement time limit and an overall limit; if it fails or takes longer, the page stays closed with a generic answer and no handler runs. Each open handler checks again, in the query that fetches the versions it shows, so a private version committed after the check is not served. A slug not on the list, one that is closed and one that does not exist all send the visitor to sign in with the same status, location, headers and body. Without signing in, Home and the projects list show only published examples, and a re-run is listed without the name of the person who ran it. Every other address and every other method needs sign-in, as before: the re-run, the run, query, review, sources and agents pages, every run address (the grain-size example's workbook included). HEAD is answered 405 (FastAPI's GET routes), with no body. An open page only reads: it writes nothing, calls no model and starts no work, and it shows no spending line and no re-run form.

- Settings: python:hypocurate.web.app:OPEN_READ_METHODS = `["GET", "HEAD"]`; python:hypocurate.web.app:OPEN_READ_PATHS = `["/", "/assumptions", "/help", "/projects"]`; python:hypocurate.web.app:OPEN_PROJECT_PATH; python:hypocurate.web.app:OPEN_PROJECT_KINDS = `["example"]`; python:hypocurate.projects.view:open_to_all; python:hypocurate.web.app:OPEN_PROJECT_SLUGS = `["grain-size-fcc-run-11", "spall-strength-30-papers"]`; python:hypocurate.web.app:OPEN_CHECK_SECONDS = `3.0`; python:hypocurate.projects.view:OPEN_CHECK_TIMEOUT_MS = `2000`; python:hypocurate.web.app:OPEN_CHECK_FAILED = `"This page could not be opened just now. Try again later."`.
- Tests: `test_exactly_the_listed_addresses_are_open_without_signing_in`; `test_each_open_page_reads_without_signing_in_and_writes_nothing`; `test_an_open_page_offers_no_action_and_no_spending_when_read_without_signing_in`; `test_writes_other_methods_and_other_addresses_still_need_sign_in`; `test_the_open_project_pattern_matches_only_the_steps_and_the_csv`; `test_a_project_that_is_not_an_example_needs_sign_in_at_every_address`; `test_a_slug_that_does_not_exist_answers_exactly_like_one_that_needs_sign_in`; `test_home_and_the_projects_list_show_only_examples_without_signing_in`; `test_a_project_with_any_version_that_is_not_an_example_is_closed`; `test_the_grain_size_examples_records_csv_is_open_at_the_projects_address_and_is_the_runs_csv`; `test_no_run_address_is_opened_and_the_workbook_still_needs_sign_in`; `test_lookalikes_of_the_open_pages_need_sign_in`; `test_the_published_list_holds_the_two_examples`; `test_an_example_not_on_the_published_list_is_closed_without_a_database_lookup`; `test_a_failed_check_keeps_the_page_closed_with_a_generic_answer_and_runs_no_handler`; `test_a_slow_check_keeps_the_page_closed`; `test_the_check_query_has_a_time_limit`; `test_an_uploaded_version_after_an_example_closes_every_version`; `test_an_unknown_or_missing_kind_is_closed`; `test_a_private_version_committed_after_the_check_is_not_served`; `test_every_open_address_and_parameter_reads_with_the_database_refusing_writes`; `test_every_other_method_on_an_open_example_needs_sign_in`; `test_head_reads_an_open_example_and_trailing_slashes_need_sign_in`; `test_the_listed_parameters_are_every_parameter_the_open_handlers_take`; `test_no_private_value_reaches_an_open_page_link_header_or_export`; `test_no_review_note_or_other_query_reaches_the_grain_size_examples_open_pages`.

**C2. `reading_cost_copy`: A stored reading cost: a copy of the Stage A ledger's, for imported readings only.** The table 'reading' stores a cost (cost_usd, with cost_source naming where it came from) only for an imported reading: a copy of the Stage A ledger's cost of reading that paper, shown on the Reading screen. It is not counted by the spending caps, which read model_call only. A live reading's cost (merge 2) is computed from its model_call rows and never stored a second time; a database rule refuses a cost on a reading of any other kind. Apart from these two columns, no table but model_call holds a token or cost column.

- Settings: sql:ck_reading_cost_imported_only; sql:ck_reading_cost_pair.
- Tests: `test_only_an_imported_reading_stores_a_cost`; `test_one_imported_reading_per_paper_and_its_cost_names_its_source`; `test_no_table_stores_token_or_cost_totals`.

**C3. `result_comparison_without_plan`: The Result screen's comparison without the plan.** Beside the test, the Result screen gives the same data without the plan's rules: the same model and code as the test (statistics.descriptive_fit), on every record of the frozen pool that gives both values, with the plan's eligibility rules switched off. Only the model's own requirement stays on: at least two distinct predictor values per material. It is a comparison, not a second test: no p-value, no verdict, and it never changes the verdict. For grain size each scope rule of the locked plan (phase, test type, temperature) is also applied alone; the temperature rule keeps a record only when a number is stated within 20 to 25 °C, as the site's eligibility does (a band with no number is 'scope not confirmed'), which gives 195.8 ± 45.6 where the owner's figure counting three such records gave 196.7 ± 45.8. Each record is grouped as the test groups it, under the locked plan's grouping for its source (MPEA and the pilot's records by paper, Texas A&M by the whole dataset); a record with no group under it (a paper-grouped record without a DOI, which the test leaves out) is its own group in the comparison. For spall the comparison is stored with the result and not shown. The grain-size screen states, beside the comparison, its records and groups and the plan's test's records and groups; that it is a comparison with no verdict and that the locked plan's test is the only basis for the verdict; what is switched off (every rule of the plan for which records the test uses: its scope, exclusion and duplicate rules) and what is kept (the model, one baseline per alloy, at least two grain sizes per alloy, and the grouping); and that a record with no paper of its own is its own group here while the test leaves it out.

- Settings: python:hypocurate.projects.results:grain_comparison; python:hypocurate.pipeline.statistics:descriptive_fit; python:hypocurate.pipeline.narrowing:RT_MIN = `20.0`; python:hypocurate.pipeline.narrowing:RT_MAX = `25.0`; python:hypocurate.projects.results:comparison_group.
- Tests: `test_the_comparison_without_the_plan_counts_and_fits_what_the_rules_say`; `test_the_comparison_groups_each_record_as_the_test_does_texas_am_as_one_dataset`; `test_the_descriptive_fit_is_the_same_fit_and_gives_no_verdict`; `test_the_descriptive_fit_states_why_there_is_no_uncertainty`; `test_the_comparison_names_what_is_switched_off_and_kept_with_counts_beside_both_and_the_basis_of_the_verdict`.

**C4. `result_cautions`: The Result screen's cautions.** The Result screen shows at most three cautions, chosen by code from stored facts in this order: the plan was written after some data were seen; the simulation check found the method over-confident; leaving out the most influential paper turns the slope's sign; one paper or dataset carries at least 30% of the information about the slope.

- Settings: python:hypocurate.projects.results:CAUTION_LIMIT = `3`; python:hypocurate.projects.results:SHARE_CAUTION = `0.3`; python:hypocurate.projects.results:cautions.
- Tests: `test_the_cautions_come_from_stored_facts_in_order_and_at_most_three`; `test_a_share_below_the_threshold_is_not_a_caution`.

**C5. `example_number_tolerance`: When a re-run or a loaded example equals the stored numbers.** 'Re-run the test' says the re-run equals the stored result when every compared value agrees: numbers within a relative 1e-9 (absolute 1e-9 below 1), so counts agree only when they are the same whole number; two missing values agree and a value missing on one side differs; a number that is not finite (NaN or infinite) agrees with nothing, itself included. For grain size every stored analysis of the run (pooled, per source, sensitivity) is compared on records, alloys, groups, residual degrees of freedom, slope, standard error and p-value, and the number of analyses must match; the dataset fingerprint is the run's stored freeze, not recomputed. For spall the primary set's eligible records, papers, materials, slope, standard error and p-value are compared, and the dataset fingerprint is recomputed from the stored records and must be equal. The example loader refuses a grain-size bundle whose run's stored numbers differ from the bundle's expected ones by more than the same relative 1e-9, or are not finite. Both compare numbers the same code computed; the tolerance only absorbs floating-point rounding.

- Settings: python:hypocurate.projects.results:RERUN_TOLERANCE = `1e-09`; python:hypocurate.projects.bundle:NUMBER_TOLERANCE = `1e-09`.
- Tests: `test_the_grain_size_re_run_reproduces_every_stored_analysis_of_the_run`; `test_a_grain_size_re_run_that_reads_a_value_differently_is_caught`; `test_a_re_run_that_differs_says_what_differs`; `test_the_re_run_tolerance_and_missing_and_non_finite_values`; `test_a_run_number_that_is_not_finite_is_refused_not_passed`.

**C6. `records_value_tags`: The Records screen's tags and the labels that need a look.** Each value on the Records screen carries at most these tags: C (calculated), F (from a figure), A (assumed or looked up) and ! (needs a person's look). '!' is set by code when the value carries one of a fixed list of the reader's labels (unverified, unit unverified, readings disagree, conflict, outside plausible range, possible duplicate and the others in the list). A strain rate derived from a velocity trace's unloading slope is marked as an estimate. Tags are display only: they never decide inclusion.

- Settings: python:hypocurate.projects.records:TAG_WORDS = `{"C": "calculated", "F": "from a figure", "A": "assumed or looked up", "!": "needs a person's look"}`; python:hypocurate.projects.records:REVIEW; python:hypocurate.projects.records:tags; python:hypocurate.projects.records:ESTIMATE_WORDS = `"an estimate from the velocity trace's unloading slope, not a measured value"`.
- Tests: `test_the_four_tags_follow_decision_2`; `test_a_trace_strain_rate_is_an_estimate_and_nothing_else_is`.

**C7. `records_known_issues`: Known affected values of the spall example, shown beside them.** Nine notes, found after the read in a later analysis, are shown beside the values they concern, under 'Found after the read, in a later analysis'. Code matches each note to stored values by paper, field and source (a quote it contains or a figure). They change no stored value and no result.

- Settings: file:hypocurate/projects/known_issues.json:Found after the read, in a later analysis; python:hypocurate.projects.records:issues_for.
- Tests: `test_the_known_issues_are_matched_by_paper_field_and_source`.

**C8. `paper_details_from_crossref`: The papers' titles, authors, years and journals.** Each paper's title, first author, year, journal and DOI shown on the Papers and Reading steps are taken from Crossref by the DOI printed in the paper (by its PII for Paper 16; by title for Paper 22, checked against the journal line it prints); for the grain-size example, by the DOI stored with each document. Year is the print year where Crossref has one. Each title was checked by code against the paper's first pages; Paper 1's exponents were restored and marked as corrected.

- Settings: file:data/papers/paper_info.json:Taken from Crossref by the DOI printed in each paper.
- Tests: `test_every_stored_paper_has_its_details_and_each_is_well_formed`; `test_the_dois_are_distinct`; `test_the_papers_step_shows_title_first_author_journal_year_and_a_doi_link`.

**C9. `records_number_display`: How the Records screen shows numbers.** A value is shown to three significant figures, never with more digits than a printed value shows; a strain rate is shown as a power of ten (3.08 × 10⁵). The full stored value stays in the side panel. Display only.

- Settings: python:hypocurate.projects.records:SIGNIFICANT_FIGURES = `3`; python:hypocurate.projects.records:shown.
- Tests: `test_numbers_are_shown_to_three_significant_figures_with_powers_of_ten`.

**C10. `project_step_words`: The plain words of the Plan and Dataset steps.** The spall plan's rules are written on the Plan step in plain words from the locked plan itself, one row per part; every number comes from the plan. The Dataset step names the reasons a record is left out in plain words, from a fixed list keyed by the code's own reasons; a reason not on the list is shown by its code name, never hidden.

- Settings: python:hypocurate.projects.steps:REASON_WORDS; python:hypocurate.projects.steps:TRANSFORM_WORDS; python:hypocurate.projects.steps:ALTERNATIVE_WORDS; python:hypocurate.projects.steps:VALUE_TAG_WORDS; python:hypocurate.projects.steps:spall_plan_rows.
- Tests: `test_the_spall_plan_rows_are_written_from_the_locked_plan`; `test_a_changed_plan_changes_its_rows_so_no_number_is_written_in_code`; `test_the_dataset_step_leads_with_counts_that_add_up`; `test_the_dataset_counts_sum_to_the_records_kept`.

**C11. `open_pages_run_and_query_numbers`: Run and query numbers shown as plain text without signing in.** On the grain-size example's open pages, a visitor who has not signed in sees the numbers of its query and run (for example 'query 12, tested in run 16') and the query's words as written, as plain text with a sign-in link, not as links. The query and run pages themselves need sign-in.

- Settings: file:hypocurate/web/templates/project_step.html:sign in</a> to open the query and run pages.
- Tests: `test_no_run_address_is_opened_and_the_workbook_still_needs_sign_in`; `test_no_review_note_or_other_query_reaches_the_grain_size_examples_open_pages`.

**C12. `open_records_csv_stored`: Each example's records CSV is built once at load and served as stored.** Each example version's records CSV is built once, when the version is loaded, and stored with it (table project_file; the database checks the file's name, its size and that its SHA-256 is of its bytes). The open address serves those stored bytes after the access check, never from /static/, and never rebuilds them on a request; if the stored file is missing the address answers as closed. For the grain-size example the file is its run's records CSV. The rehearsal compares every stored file with a fresh build ('hypocurate examples check-files'); the grain-size file's first line names the code version that built it, so a build by a later commit differs there only. The workbook is not stored and stays sign-in only.

- Settings: python:hypocurate.db.models:PROJECT_FILE_NAMES = `["records.csv"]`; python:hypocurate.db.models:PROJECT_FILE_MAX_BYTES = `20971520`; sql:ck_project_file_sha256; python:hypocurate.projects.bundle:check_stored_files.
- Tests: `test_the_spall_csv_is_the_stored_file_and_is_not_rebuilt_on_a_request`; `test_the_grain_size_csv_is_the_stored_file_equal_to_a_fresh_build_and_is_not_rebuilt`; `test_a_missing_stored_file_answers_as_closed_and_is_never_rebuilt`; `test_a_stored_file_is_one_per_name_named_from_the_list_and_its_hash_is_of_its_bytes`; `test_the_stored_records_csv_equals_a_fresh_build_and_a_change_is_found`.

**C13. `open_records_csv_contents`: What the two open records CSVs publish.** The owner approved the contents of both open records CSVs for publication. The spall CSV has 29 columns: paper, DOI, shot, possible duplicate, then for each of spall strength, strain rate, initial temperature, material and experiment type its value, unit, tags, labels and source; it holds the version's own records only. The grain-size CSV is its run's records CSV, 86 columns (record, source, item, alloy, kind of data, paper reference and DOI, source document, value and link provenance, extraction method, compilation match, each harmonised field with its unit, status and citation, values as reported, used in the test, eligible, rule, flags, sensitivity sets), with the run's own records only. It is published as it is, including the reviewer's attribution 'accepted by K. El-Awady (AI-assisted review: ChatGPT; adjudication: Claude)' in five rows (the pilot's extracted records).

- Settings: python:hypocurate.projects.steps:CSV_FIELDS = `["spall_strength", "strain_rate", "initial_temperature", "material", "experiment_type"]`; python:hypocurate.pipeline.workbook:records_csv.
- Tests: `test_the_spall_csv_has_one_row_per_record_and_neutralises_formulas`; `test_the_grain_size_csv_is_the_stored_file_equal_to_a_fresh_build_and_is_not_rebuilt`; `test_no_private_value_reaches_an_open_page_link_header_or_export`.

**C14. `example_load_confirmation_and_run_rule`: The example load shows where it writes and what it matches, writes only on 'yes', and uses the earliest matching run.** Before writing, 'hypocurate examples load-bundle' prints the destination (host, port and database name; never the password), the database's schema revision, each example's slug, version, papers, readings, records and values from the bundle (the same lines the build script prints), the version loaded now and the version this load writes, for a site run's example the run it matches with its dataset freeze and stored result and every other completed run with that freeze, how many of the documents it names are found, and whether each slug is public at once when loaded. It then asks the person to type yes; any other answer writes nothing. Inside the load's transaction, after its lock, the same check is taken again, and any difference refuses the load. When several completed runs have the example's dataset freeze, the loader uses the earliest (the lowest run number); the stored CSV and result are that run's. 'hypocurate examples status' lists, read only, every version, its counts, results and stored files. No line these commands print holds the database address or its password. The owner can bind each command to the exact database: '--expect-host', '--expect-port' and '--expect-database' on load-bundle, status and check-files, and '--expect-run' on load-bundle; any given part that differs is refused with one line before anything is read or written (the run before the confirmation is asked). The build and the confirmation print the bundle's manifest hash beside its zip hash: two builds holding the same examples have the same manifest hash. 'status' shows each version's bundle SHA-256, run and stored files' SHA-256.

- Settings: python:hypocurate.projects.bundle:RUN_RULE = `"the earliest completed run with that dataset freeze (the lowest run number)"`; python:hypocurate.projects.cli:CONFIRM_PROMPT = `"Type yes to write this to the database; anything else stops with nothing written: "`; python:hypocurate.projects.bundle:match_run; python:hypocurate.projects.bundle:status.
- Tests: `test_with_two_completed_runs_of_the_freeze_the_earliest_is_used_and_named`; `test_the_load_shows_where_and_what_before_writing_and_writes_only_on_yes`; `test_the_database_changing_between_the_confirmation_and_the_load_refuses_it`; `test_status_lists_every_version_with_its_counts_and_files_and_is_read_only`; `test_no_output_or_log_line_holds_the_address_or_the_password`; `test_a_database_that_is_not_the_expected_one_is_refused_before_anything_is_read_or_written`; `test_the_expected_database_given_exactly_lets_each_command_go_on`; `test_an_unexpected_run_is_refused_before_the_confirmation_and_the_expected_one_loads`; `test_two_builds_of_the_same_examples_have_the_same_manifest_hash_and_the_confirmation_shows_it`; `test_a_commit_whose_acknowledgement_is_lost_is_reported_as_uncertain_and_status_shows_this_bundle`.
