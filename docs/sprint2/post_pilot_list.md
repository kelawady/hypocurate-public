# Post-pilot list (after the merge; the review week)

Items deferred from the pilot, each with its source. None of them blocks the merge.

## From ChatGPT's merge review of 2026-10-23 (B items)

1. **Make S1's information lineage testable.** S1 is defined by event authorship (`pilot_s1_definition`). Add a dependency and replay test showing that a machine-authored event in S1 has no input from a person's decision, and report it clearly.
2. **Separate historical execution time from import time.** The bundle replays model calls with load-time timestamps. Test the monthly totals across the load, and label imported spending explicitly, so the live ledger does not attribute historical calls to the wrong month.
3. **Test a disagreeing re-report through the whole pipeline.** The survivor is the compilation (`pilot_rereport_survivor`). Add an end-to-end case with a value disagreement that checks counting, retained values and the visible qualifier. The four accepted re-reports today all agree.

## Carried from earlier decisions

4. **Error reason on failed provider calls** (owner, 2026-10-23, approved as a safeguard change): store the HTTP status, the provider's error type and at most 200 characters of its message on the model_call row, with a test that a planted prompt string never appears there. *Narrowed by the owner on 2026-12-01 (safeguard 1, round 2): the test shows that a planted string inside quotes never appears. An unquoted echo of request content can remain in the message; a second test shows it is kept within the 200 characters, with only the three fields stored.*
   - It needs a column on `model_call`. 0010 adds no column to an existing table, because the six reference dumps read every column. So it is a later migration.
5. **The survivor default should flip when the paper states the number and the compilation's value is a digitization** (owner, 2026-10-23; design open point in `pilot_rereport_survivor`).
6. **The full second-model review of the whole branch** (owner's condition (d) for the merge).
7. **Cumulative per-document cost enforcement.** For the pilot the owner approved the cap per document invocation ($2; register `pilot_document_cap`, 2026-10-23), so a re-extracted paper starts a new $2. After the pilot: enforce a cap per paper across all its invocations.
8. **Pipeline view (R13)**, cut from the pilot by the owner.
9. **An additive H2 bundle for the live database** (owner, 2026-10-23). The first bundle was loaded into empty pilot tables, and the loader refuses non-empty ones by design. For the pilot, the H2 inventory is reported locally, for the note. The live `/pilot/h2` page shows the counts by cause with no paper read.

## From the midway submission (owner, 2026-11-02)

10. **The slope without the plan, from the system itself** (plan it with the spall work). The owner computed it outside
    the app from run 12's records CSV: all 212 records give 195 ± 45 MPa·µm^0.5 (153 usable, 27 alloys, 40 papers),
    against the plan's 419.7 ± 62.3. Reproduce it with the app's own statistics code as a **descriptive comparison,
    not a new sensitivity set**: it never changes the verdict and is labelled as not the plan's test, so the final report
    can cite it from the system. Open before planning: what "usable" means here (the owner's 153 against the 212
    stored), and where the number is shown (run page, workbook or a report table).
11. **`scripts/publish/public_copy.sh --push`** uses the Codespace token, which cannot write to `hypocurate-public`.
    Make it push with the owner's own GitHub sign-in (`env -u GITHUB_TOKEN … gh auth git-credential`), as done by hand
    for the re-sync of 2026-11-02.

## Stage B list (owner, 2026-11-27, on the A1 description)

12. **The stored grain-size names** (`single_grain_size`, `n_alloys_two_grain_sizes`, `grain_size_range`,
    `same_alloy_1_at_pct`, `min_grain_sizes`), kept by A1 because they are stored in run results and feed
    fingerprints. Revisit with a migration and the owner's approval.
13. **The access layer's grain-size vocabularies** (`access/allowlist.py`: `MODELS`, `TRANSFORMATIONS`,
    `EXCLUSION_RULES`, `CONDITION_RANGE_FIELDS`, `ALLOY_CLASSES`; `access/vocabulary.py`), untouched in Stage A.
    A spall plan through the web pipeline needs them generalized (safeguard change).

Done in Stage A: item 10 (C3: the app's code gives 194.73 ± 44.99 on run 12's 212 records, as the owner's 195 ± 45;
`docs/reviews/stageA_a7_test_three_ways.md`) and item 11 (`public_copy.sh --push` with the owner's own sign-in,
rehearsed locally; the real push is the owner's).

## Stage B list (owner, 2026-11-27, on the A9 results)

Any fix below is a **version 2** of the frozen figure tool or text-only reader: its results are never mixed with the
Stage A test numbers (`docs/reviews/stageA_a9_diagnosis.md` gives the causes).

14. **Plausible ranges per field in the profile**, so a value far outside what the property can be (a metal density
    1,000 times too small, as Papers 1 and 2 print it with the unit "kg/m3") is flagged.
15. **A hard stop at the approved amount for each run** (the Stage A test figure pass ran to $11.17 against $8-10
    approved; the ledger's budget stops only at the stage total).
16. **The figure tool, version 2** (Stage A diagnosis): `pixels.fit_axis` refuses an axis whose labels all snap to one
    position (now a TypeError; five test figures), and a series on a right-hand axis that was not calibrated is not
    read on the left axis (Paper 25 Fig. 8; the locator's box cut off the right axis).
17. **The `hc-runtime-8b` Docker image was lost in a Codespace restart (2026-11-27) and can only be rebuilt** (owner:
    not now). No hash of it was ever recorded, so a rebuilt image cannot be shown to equal it. About 10 October runtime
    image configs left in the local container store could not be identified as it and were removed with their stale
    leases (owner, 2026-11-28). The restart also lost `hypocurate:runtime` and `hypocurate:test`, which can be rebuilt
    from the repository.
18. **Record the digest of any image a proof depends on, at the time the proof is made** (owner, 2026-11-28), so the
    image can later be identified or its rebuild compared.
19. **The site reads each uploaded paper twice by default, with the cost shown** (owner, 2026-11-28, reader version 2
    decision 2): one reading lost Papers 11's and 13's strain rates in development round 1; two readings combined
    (a field one lacks filled from the other; a disagreement labelled "readings disagree") remove most of that variance.
20. **Fix the shared number parser when the site's reader is built** (owner, 2026-11-28, reader version 2 decision 6):
    Stage A's `reader/values.parse` reads a bare power of ten followed by a unit ("10^4 s^-1", "10^4 s-1") as 10 and
    does not read "10^{6} s^{-1}". Version 2 corrects it in its own code only (`v2/records.parse_value`), so Stage A's
    freeze stands; the site must not carry the bug.
21. **The spall profile defines strain rate as the tensile (unloading) rate** (owner, 2026-11-28, after the held-out
    report): a compressive, plastic-wave or model rate is recorded with its own label and kept out of the primary set.
    The reference table's strain-rate column mixes these (Papers 1, 2 and 12 compressive or plastic-wave, Paper 10 a
    model rate; `docs/reviews/v2_strain_rate_classes.md`), and version 2 used compressive figure points (Paper 1) and a
    model rate (Paper 10) as strain rates.
22. **Rename the trace slope's "steepest" label** (owner, 2026-11-28, after the slope diagnosis): version 2 records
    "pixel measurement, steepest", but Stage A's `traces.features` fits one least-squares line over the middle 60% of
    the drop from peak to pull-back minimum (20% to 80%). The label must say what the value is.
23. **Convert a bulk sound speed printed in km/s** (owner, 2026-11-28): on Paper 24 version 2 kept "4.58 km s^-1" as
    4.58 with "unit unverified" (and "outside plausible range"), so no strain rate was derived from its traces.
24. **A strain rate from a trace is an estimate** (owner, 2026-11-28): recorded with two measurements, the overall
    fit and the steepest-window slope, shown as a low-to-high range, labelled unverified, and kept out of the primary
    set. A paper's own printed or plotted tensile rate is always preferred. (No single slope rule reproduces the
    papers: a steepest window fixed on Paper 14 closes the gap on Papers 12 and 14 and part of 15 but overshoots
    Papers 24 and 27 by up to 47%.)
25. **Matching figure points, panels and insets to shots** (owner, 2026-11-28): Paper 3 Fig. 6, Paper 18 Fig. 4c,
    Paper 8's inset.
26. **The format-2 profile check keeps its promises** (owner, 2026-11-28, from the second-model review; deferred because
    the loader is inside the version 2 freeze): `profiles._check_v2` should raise `ProfileError`, not `AttributeError`,
    on a `conflict_preferences` entry that is not a mapping, and should check that the reference table file is beside
    the profile (its message says so; `is_file()` on the joined path does not enforce it).
27. **Pooled database connections left open at the suite's shutdown** (owner, 2026-11-28): after the last test,
    SQLAlchemy finalises pooled connections whose test databases teardown has already dropped, and prints
    `AdminShutdown` ("terminating connection due to administrator command") tracebacks: 12 and 8 in two local runs of
    the merge's suite, 1 on GitHub (run 46196987512). Not failures. Find which test module leaves pooled connections
    open at shutdown and dispose of them (`engine.dispose()`).
    **Still open after Stage B merge 1** (owner, 2026-11-29). What merge 1 learned: the tracebacks come from
    connections still checked out when the suite ends, and disposing of engines does not close those (a dispose
    closes only connections back in the pool). Merge 1 added two changes, kept by the owner's decision: the command
    line disposes of its engine when a command ends (`hypocurate/cli.py`), and `tests/conftest.py` tracks the engines
    tests create and disposes of them when a test database is dropped. The final suite on b09c2d4 still printed 12.
    The next step is to find the tests that leave a connection checked out (not closed or not returned) at the end.
28. **Home answers 500 on a database that was never migrated** (owner, 2026-11-30, for merge 2; found on pull request
    #1). This merge's Home reads the `project` table, so on a database below 0011 it answers 500
    (`relation "project" does not exist`), where main's Home answered 303 to `/login`. This cannot happen on Render: the
    pre-deploy migrates before the new code serves. It is the same case as packet section 7.2 (a downgrade first leaves
    Home answering 500 until main is deployed). The CI smoke step that runs on a database never migrated now checks
    `/queries` instead of `/` (`aa1184c`, owner-approved).

## Stage B list (owner, 2026-11-30, with the merge 2 plan)

29. **Revisit the reader fixes after merge 2 (items 16, 21, 22, 23, 24, 25, 26),** as the next merge or a reader
    version 3 with its own freeze and held-out check. Items 19 and 20 are already inside version 2: two readings
    combined (19), and version 2's own number parser (20). Merge 2 runs version 2 exactly as frozen (owner's decision
    B, 2026-11-30).
30. **Count an analysis run's refused request as a reading's is counted** (owner, 2026-12-01, at stop 3 of merge 2):
    a request the provider refused with an error status before any of the answer arrived was not billed. Live
    readings count it at zero (register `reading_spending_path`); analysis runs still count every failed call at its
    largest possible cost (register `request_failure_policy`), so the month counts the two ways. That only overstates
    the month. Align the runs in a later merge, with the owner's approval (a safeguard change).
31. **End a reading left queued too long** (owner, 2026-12-03, at step 14 of merge 2): a reading that has waited in
    the queue longer than a set time is ended "stopped: expired" instead of being read later with nobody watching.
    It matters after a rollback of merge 2: merge 1's worker never claims a reading, so one left queued would be read
    when merge 2 is deployed again (merge 2 packet, section 7.3a). Until this is built, the owner's reading check
    before a deploy, a change of settings or a rollback runs in this order: pause, and wait 10 minutes after its
    deploy is live, so that the old unpaused web instance has gone (Render's shutdown sequence; packet section 7.3b);
    stop every reading listed; reload until "None", then twice more a minute apart; make the change; run its checks;
    unpause. What prevents a new submission is the pause switch
    (HYPOCURATE_READINGS_PAUSED), set first and kept through the change and its checks; the caps card's "None" only
    shows that the queue is empty at that moment (the second model's review, paste 3). Not in merge 2.
