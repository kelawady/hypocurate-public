# Review packet: Stage B merge 2b, the reader's helper made at the start of every reading

2026-12-03, for the owner and the second model. Branch `helper-link-fix` from main `bc1635e` (merge 2). **Approved by
the second model at round 3 on `857ab1b`** (2026-12-03): "I approve Stage B merge 2b at 857ab1b." No further findings.
The commit that adds this packet changes only `docs/reviews/`. Nothing in this work touched the live site or the live
database, and no model call was made.

## 1. What failed on the live site

The owner's first live re-read after merge 2's deploy (L6, Paper 8, job 1, 20:56 UTC) failed before any request:
"The reading failed. FileNotFoundError: [Errno #] No such file or directory: '…'", $0.00, 0 requests, every stage "Not
run". The owner confirmed the cause read-only in the worker's Shell: `/tmp/hc-parse/venv/bin/python` did not exist;
`/tmp` existed, freshly made; `/app/data/papers/spall` held its 31 files.

- **Why:** the frozen reader starts its helper Python at one fixed path, `/tmp/hc-parse/venv/bin/python`
  (`hypocurate/reader/read.py:43`, `PARSE_PYTHON_DEFAULT`, used at stage 1 and at the end;
  `hypocurate/reader/figures/plots.py:32`, `PARSE_PYTHON`, used at stage 4 to cut figure crops). The Dockerfile makes
  that path as a link when the image is built. On Render the worker's `/tmp` starts empty, so the link was not there.
  The failing call was `runner.read_paper` → `reader/read.py:81` (`pdf_text`), the reading's first step.
- **Why the rehearsals did not show it:** every local run of the image used the image's own `/tmp`.
- **Why `HYPOCURATE_PARSE_PYTHON` is not the fix:** `read.py` reads that setting, but `plots.py` has none. A reading
  would pass stage 1 and fail at stage 4, after paid requests in stages 1 to 3.
- The owner made the same link by hand in the worker's Shell as a temporary measure (it lasts until the worker
  restarts); L6 then passed (job 4) and L7 passed (job 5).

**Everything a reading uses under `/tmp`** (from the code):

| Path | Made | Empty `/tmp` |
|---|---|---|
| `/tmp/hc-parse/venv/bin/python` (`reader/read.py`, `reader/figures/plots.py`) | at image build | **missing: the failure** |
| the reading's work folder, `tempfile.mkdtemp("hc-reading-…")` (`reading/child.py`) | at run time | made then |
| the guarded process's scratch folders (`access/guarded.py`) | at run time | made then |
| `/tmp/hc-parse/hf` (`documents/store.py`, the old parser) | not used by live readings | — |

## 2. The change, as approved at `857ab1b`

**`hypocurate/reading/helper.py` (new), `ensure()`.** Nothing at the helper's path is ever started before it is shown
to be the intended interpreter. In order:
1. **`HYPOCURATE_PARSE_PYTHON`** must be unset, or exactly the string `HELPER` (`/tmp/hc-parse/venv/bin/python`).
   Anything else, including an empty value, is refused before anything is made or started. It is never compared by
   real file and never started. `reader/read.py:81` reads it at each call, in the same reading process, after
   `ensure()`; nothing in the process changes its environment in between.
2. **If nothing is at the path, or a link pointing nowhere:** the folders `hc-parse`, `venv` and `bin` are walked in
   order; each, found or just made (mode 755), must be a real folder (`lstat`: a link is refused), owned by the user
   the reading runs as or by root, and not writable by group or others, before anything is made inside it. Then a
   link to `TARGET` is made under a name of its own (`<path>.<process>.<thread>.new`) and renamed over the path in one
   step (`os.replace`): the path is never removed, so a reading starting at the same moment never finds it missing. If
   the rename fails, that name is removed.
3. **Whatever is then at the path:** the three folders pass the same checks; the path must be a link (`islink`) whose
   real file is `TARGET`'s real file. An existing valid link is kept as it is.
4. **Only then** is it started, with `-I` as the frozen reader starts it, and it must import `pymupdf`, `PIL` and
   `numpy`, what the two helper scripts import.

Anything else: `HelperUnavailable`. The visitor sees "The reader's helper program could not be started, so the paper
was not read. No request was sent and nothing was spent." (no path); the detail goes to the server's log
(`hypocurate.reading.helper`, a warning).

- **`TARGET = sys.executable`**, fixed in code; no setting is read for it. `render.yaml` starts the worker as
  `python -m hypocurate.worker` (`/usr/local/bin/python` in the image), and the worker starts each reading as
  `[sys.executable, "-m", "hypocurate.reading.child"]` (`reading/jobs.py`, `start_child`). Only tests change it.
- **`hypocurate/reading/child.py`:** `do_job` calls `helper.ensure()` after the two fingerprint checks and before the
  work folder, the bindings, the client and the paper. On `HelperUnavailable` the job ends "failed" with the words.
- **No frozen file changes.** `read.py` and `plots.py` keep their fixed path; the fingerprint still computes to
  `d0bbac372ec54ca8130d88636c4b5cdb561fbd3c7d4147b22bcb40cd669274e1` (test). The Dockerfile's link stays; it is no
  longer relied on.
- **The register:** a new entry, `reading_helper_link`, with its settings (`HELPER`, `NEEDS`, `UNAVAILABLE`,
  `PARSE_PYTHON_SETTING`, `FOLDERS`, `ensure`) checked by `tests/test_assumptions.py`, and two history lines.

**Root-owned folders are accepted** as well as the reading's user's: CI's test image makes `/tmp/hc-parse` as root in
the Dockerfile while the tests run as `app`, and only root could change a root-owned folder. On Render the reading
makes the folders as `app`. Flagged to the second model at round 2; it raised no finding.

**`HYPOCURATE_PARSE_PYTHON` is set nowhere:** `git grep` finds it only where it is read (`reader/read.py`,
`documents/store.py`), in `helper.py`, the register and the tests; not in `render.yaml`, the Dockerfile,
`docker-compose.yml`, the workflows or `.env.example`; absent from the environment of the image of `857ab1b`. **The
owner checked Render (2026-12-03): it is set on neither hypocurate-worker nor hypocurate-web** (names checked, no
values revealed).

**The Codespace:** `/tmp/hc-parse/venv` there is a real venv built by hand after each restart; its `bin/python`
resolves to the same interpreter as the tests' Python. Its folders came out mode 756 and are now set to 755 after
every rebuild (the restart notes say so). The new tests do not use that folder.

## 3. Safeguards and the file guard: not touched

- **The file guard:** the reading process runs outside it (CLAUDE.md rule 2; `reading/child.py`'s docstring); analysis
  runs keep it. Nothing in the guard changes.
- **Safeguard 2 (what the reader and the Figure Reader may see):** the new step runs before `bind_reading` and adds
  nothing to any role's input. It starts no model and reads no paper.
- **Safeguard 1 (the spending path):** the new step runs before `client_factory`, so before the client exists, before
  the token count and before any reservation. A refusal is like the fingerprint refusal next to it: the job ends
  "failed" with no `model_call` row.

## 4. The review, round by round

| Round | On | The second model held for | What changed |
|---|---|---|---|
| 0 (the owner's checks) | before `f613566` | — | Two readings at once: the step removed a dead link then made a new one, so a second reading could remove the first's good link and a third find nothing (a real gap; catching "no such file" alone still failed about one run in three under eight threads). Now made under its own name and renamed in one step. `TARGET` fixed in code. The check uses `-I`. |
| 1 | `f613566` | 3 must-fix, 1 can-follow: (1) something already at the path was started to check it; (2) a conflicting `HYPOCURATE_PARSE_PYTHON` was not refused; (3) the owner's steps lacked the `/runs` check before worker restarts; (4) a failed rename could leave its own name | (1) the folder, link and real-file checks before anything is started; (2) the override refused unless its real file was `TARGET`'s; (3) M2 and M4 (section 6); (4) the name removed. Commits `85fb502`, `7751f96`. |
| 2 | `7751f96` | 1 must-fix, 1 can-follow: (1) an override whose real file is `TARGET`'s can still be another environment (another venv on the same binary, with its own packages and `.pth` start-up code), and the probe ran `HELPER`, not the override (it reproduced this); (2) the folders were checked only after all three were made | (1) the override must be unset or exactly `HELPER`, never compared by real file, never started; (2) each folder checked before anything is made inside it. Commit `857ab1b`. |
| 3 | `857ab1b` | — | **Approved:** "I approve Stage B merge 2b at 857ab1b." No further findings. |

## 5. Tests (`tests/test_reading_helper.py`, 27 with the cases), seen failing first

Each test starts from an empty folder standing in for a fresh `/tmp`: the helper's path is pointed into it in the
reading modules (their values in memory; no file changes). Whole readings run through `child.do_job` on replays (the
recorded client and the replaying provider of `tests/test_reading_access.py`); no model call.
- the helper's path equals both frozen modules' path, its target is the running Python, the fingerprint is `d0bbac…`;
- from an empty `/tmp` a whole reading makes the helper and runs through the figures: stages 1 to 5 finished, the
  figure located, its crop cut by the helper (stage 4's path through `plots.py`);
- a helper already there that works is kept (same inode, time and target); a dead link is made again;
- the races: a reading that loses the race to make the link carries on; a dead link is replaced in one step and the
  path is never removed; eight readings starting at once, twenty rounds, half over a dead link: none fails, one
  working link is left, nothing beside it;
- the check starts the helper with the frozen reader's `-I` (asserted against both frozen modules' source);
- **refused without starting anything** (each unexpected program writes a marker if started; every case asserts the
  marker is absent and its own reason in the log): a helper that cannot import what it needs; an unexpected program at
  the path; a link to another program; a folder on the way that is a link; a folder writable by others; an override
  set to another program; and, through a whole reading, the same cases plus a link that cannot be made: no request or
  token count reaches the provider, no `model_call` row, no stage started, the paper not opened, the words exactly the
  plain message;
- the override: to another venv on the same binary whose `.pth` writes a marker when it starts (the test first shows
  the trap works): refused, never started, nothing made at the path; to a venv without the packages: refused; exactly
  `HELPER`: allowed; unset: allowed;
- `hc-parse` a link to an empty folder: refused, and that folder stays empty;
- a failed rename leaves no name of its own behind.

**Before the code:** with a stand-in module that did nothing, 5 of the first 7 failed, the empty-`/tmp` reading exactly
as Render did. Before the race fix, the dead-link and eight-thread tests failed.

**Mutation checks** (each part undone alone; a test must fail): 9 for the first version, 8 for round 1 (two first
survived because their cases were also refused by another rule; each case now asserts its own reason, and both are
caught), 4 for round 2. All caught:

```
1 child.py does not call ensure()                       r1 the path need not be a link
2 ensure() makes no link                                 r2 the link's real file not compared with TARGET's
3 ensure() skips the import check                        r3 a folder on the way may be a link
4 the dead link is removed, then made (not one step)     r4 a folder may be writable by group or others
5 the refusal shows the error's own words (paths)        r5 the folders not checked at all
6 an existing working helper is always replaced          r6 HYPOCURATE_PARSE_PYTHON not checked
7 the link points at a fixed /usr/local/bin/python       r7 a failed rename leaves its own name
8 the check runs the helper without -I                   r8 the refusal detail not logged
9 the private name is left behind                        s1 the override compared by real file (round 1's rule)
                                                         s2 the override not checked at all
                                                         s3 an override equal to HELPER refused too
                                                         s4 the folders checked only after all are made
```

## 6. Results

- **Whole suite on `857ab1b`:** 3,717 passed, 0 failed, in 57:18. (`f613566`: 3,701; `7751f96`: 3,713.) The commit
  that adds this packet: its whole suite is in its commit message and the pull request's description.
- **The image of `857ab1b`:** `hypocurate:m2b-857ab1b`,
  `sha256:a77f76ad789b0483af6cb914d65fe7789a5d83210acde21d70f3cbd4e43099e1`, built from `git archive 857ab1b`: 308 files
  equal to the commit by git blob hash; user `app`; command `uvicorn hypocurate.web.main:app`; "runtime image OK"; no
  `.env`; `HYPOCURATE_PARSE_PYTHON` absent from its environment; `/app` holds only `data`, `hypocurate` and
  `requirements.lock`.
- **The image check with an empty `/tmp`** (new, from now on part of every image check:
  `~/hc-work/stage-b/check_image_reading.sh`): a practice reading inside the image with `--tmpfs /tmp` (no model, no
  key, nothing spent), Paper 10 on a scratch database. **Passed** on `857ab1b` (and on `f613566` and `7751f96`): the
  link target inside the image `/usr/local/bin/python`; stages 1 to 5 finished; 2 figures located; 0 `model_call`
  rows. Main's image (`bc1635e`) was not put through it (disk); the empty-`/tmp` test reproduces its failure exactly.

## 7. The owner's steps for this deploy (M1 to M8)

The reading check (merge 2's packet, section 7.3a) applies throughout. New, from merge 2's L6, and kept for every
future deploy:
- **any deploy that restarts the worker (code or settings) happens with readings paused;**
- **after it, wait for the worker's deploy to show Live, plus 10 minutes, before unpausing:** at L6, job 3 was taken by
  the old worker instance in the first minute after the worker's deploy went live;
- **the `/runs` check immediately before anything that restarts the worker;**
- **a free key check from the worker's Shell before the first paid reading.**

1. **M1, pause first.** Web service, Environment: `HYPOCURATE_READINGS_PAUSED=1`, Save. Wait until the deploy is Live,
   then 10 minutes. Signed in, the caps card says "Readings are paused by the site's owner"; stop every reading listed;
   reload until "None", then twice more a minute apart.
2. **M2, the merge.** Every GitHub check on the pull request's final commit must have passed. **Immediately before
   merging** (the merge deploys new worker code, which restarts the worker), signed in, open Runs (`/runs`): no run's
   Status may say "queued", "waiting at the rules lock" or "running". If one does, wait until it has ended and check
   again; readings stay paused throughout. Merge with "Create a merge commit". Then both services' Events pages show a
   deploy Live naming the merge commit; `/health` shows schema `0012` at head. **Wait for the worker's Live plus 10
   minutes.**
3. **M3, the frozen reader.** In the worker's Shell:
   ```
   cd /app && python -c 'from hypocurate.reading import freeze; print("computed from the files:", freeze.check())'
   ```
   It must print `computed from the files: d0bbac372ec54ca8130d88636c4b5cdb561fbd3c7d4147b22bcb40cd669274e1`.
4. **M4, the provider key (free).** In the worker's Shell:
   ```
   cd /app && python -c 'import anthropic; m = anthropic.Anthropic().models.list(limit=1); print("key accepted:", len(m.data) == 1)'
   ```
   It must print `key accepted: True`. It lists models only: no tokens, no cost, and it never prints the key. A 401
   means the key is wrong or expired: make a new one; **immediately before saving it on the worker** (which restarts
   the worker), check Runs (`/runs`) as in M2 and wait while any run is queued, waiting at the rules lock or running;
   save it on the worker only, and start again at M2's wait. Readings stay paused throughout. **Note the key's expiry
   date** at the provider.
5. **M5, the helper is no longer made by hand.** Do not make the link in the Shell. The first reading makes it.
6. **M6, unpause.** `HYPOCURATE_READINGS_PAUSED=0` (or remove it), Save; wait for Live; the card no longer says paused.
7. **M7, one paid re-read and one upload, as at L6 and L7.** Re-read Paper 8; then upload a public PDF and, while it
   exists, check signed out in a private window: its Reading, Records, Export and CSV addresses go to the sign-in page;
   the re-read's `reading?job=N` shows the stored Reading screen; `/projects` lists only the two examples. Then delete
   it. If either fails, stop: no retry until its reason is looked at.
8. **M8, what is left.** Note the total left, the month, and the visit on the caps card.

**After the merge:** L10 of merge 2 is made again on the new main (the rollback of merge 2 to merge 1, with the same
proofs), not before. Until it is accepted, a rollback of merge 2 needs that work first.

**Undoing this change alone:** a plain revert of its merge brings back merge 2's behaviour on Render, where every
reading fails before any request at $0 unless the link is made by hand. It is not needed to protect anything: the
change only adds refusals and a link.

## 8. The owner's other follow-ups (not in this change)

From the live steps record of merge 2 (2026-12-03):
- The comparison table says "New reading: 69 values used, in 3 records" while the reading made 9 records; the page
  does not say what the other 6 are.
- The caps card's "2 finished readings here cost $0.46 to $0.85; the middle one $0.46": "the middle one" reads oddly
  with two readings.
- Adding the empty-`/tmp` image check to CI is a workflow change, for the owner's review.
