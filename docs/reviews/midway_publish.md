# Midway submission: merge, deploy and public copy (summary, 2026-11-02)

For the owner and a second-model review (ChatGPT). The review is advice; the tests decide. The build itself (Plan
panel, on-screen cleanup, README) is described in [midway_screens.md](midway_screens.md).

## Merge and deploy
- `readme-course-staff` (cc2f3f2) fast-forwarded onto `main` (owner's go). It carried `pilot-live-record` (final
  report, P6 tables, H2 inventory, S2 scoring), C, B and A. No migration, no `render.yaml` or workflow change.
- Whole suite locally before the push: 2619 passed (46:40). GitHub suite step on `main`: 39:27.
- Render deployed at 11:22 UTC: `/health` showed cc2f3f2, schema 0010 at head. Signed out, `/health` and `/login`
  answer 200 and every other page redirects to sign-in (303).
- Owner's check on the live site: run 12, dispatched again from Q-0010, has the same rules-lock and freeze
  fingerprints, statistics, sensitivity sets and verdict (supported) as run 11. Only the cost ($0.080), the Analyst's
  text and one Critic label differ. Critic labels never decide anything (CLAUDE.md, rule 1).

## Public copy
- `kelawady/hypocurate-public` is a filtered copy of `main` for course staff. It is not connected to Render. The site
  is deployed from the private repository only.
- The filter removes four PDFs and the publishing scripts from every commit, and replaces a network address, local
  paths, the private section of `docs/DEVELOPING.md` and three phrases in `docs/PRD_sprint1.md`. The scan then checks
  every file version and commit message for those items and for credential patterns.
- The first scan of the filtered copy found the review packet's own description of the filter. Two filter lines now
  drop that description (59f24a4). The re-scan is clean.
- Created by the owner (the Codespace token cannot create repositories) and pushed from the Codespace with the owner's
  own sign-in. First CI run there (44ec311): green, suite step 35:38.
- Re-sync after the bundled push below: commits keep their IDs, so the history only grows. Command (private
  repository only): `scripts/publish/public_copy.sh`, then `--push` after the scan has been read.

## Bundled push (552bdb6)
- 59f24a4: the filter lines above.
- 056fbd3: README. While another run of Q-0010 is open, the Dispatch again button is not shown (it is refused only
  if two people press it at the same moment); wait and reload. The README had said the button is refused.
- 552bdb6: README. Re-running the main result costs about $0.08 (run 12 cost $0.080). The owner made this edit in the
  public copy first. It is made here so that a re-sync keeps it.
- Whole suite locally: 2619 passed (46:41). GitHub suite step on `main`: 39:19. Render deployed 552bdb6 at 13:20 UTC
  (schema 0010 at head; signed-out checks as above).
- Re-sync: the copy of 552bdb6 scanned clean and replaced 44ec311 in the public repository (8c98237, same README
  text). Public CI on 8c98237: green, suite step 41:23.
- The `--push` option of `public_copy.sh` uses the Codespace token, which cannot write to the public repository; the
  push was made by hand with the owner's sign-in. The script is to be corrected with the next change.

## Housekeeping
- Disk: the screenshot tools and two scratch databases removed (owner's list). Disk 92%.
- Kept: `hc-runtime-8b`, `hc_b1_check`, the development-database dump (until the public copy is final).

## Open
- Edits made directly in the public repository are overwritten by the next re-sync. Changes go into the private
  repository.
- Table 1 of the midway report: the owner corrects it in v0.11 (conditions equal in "Same record", 10 residual degrees
  of freedom in the minimums).
