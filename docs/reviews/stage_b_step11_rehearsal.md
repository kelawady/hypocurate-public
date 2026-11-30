# Stage B, merge 1, step 11: the rehearsal (stop 4)

Version 2, 2026-11-29. Branch `stage-b-estimate` (not pushed). For the owner. Version 1 ran on commit 346cce5;
version 2 (section 5) ran on commit fda0d2f, after the review of the merge 1 packet.

## 1. What was rehearsed

On a scratch database built like the live one, the owner's load was done the way the owner will do it, then a deliberately
corrected bundle was loaded over it as version 2. Nothing touched the live site or the live database; no model was
called (the run's model calls went to the local stub).

**The database** (`hc_rehearsal`; script `~/hc-work/stage-b/build_db.sh`, outside the repository):
1. the development backup at schema 0010 (`devdb_0010_before_v2_proofs_20261128T2035.dump`, SHA-256 3d63a7f61fc1d802…),
   restored into an empty database;
2. upgraded with this branch's migrations, to 0011;
3. a run of run 11's shape (Q-0010's claim on MPEA and the extracted records, the fixed plan, every model call to the
   local stub): run 16, completed, dataset freeze 7831493794c5cc99…, the freeze the grain-size example names.

**The load** used the owner's command, `hypocurate examples load-bundle <bundle> --sha256 <hash> --by <name>`.

No container image was used: the rehearsal ran this branch's code from the Codespace's environment, so no image
digest applies. The image is built and its digest recorded in the packet (step 12).

## 2. The record

The checks are in `~/hc-work/stage-b/rehearse.py` (outside the repository); the full record, with every count, is
`~/hc-work/stage-b/rehearsal/rehearsal_record.json`.

| # | Check | Result |
|---|---|---|
| 1 | bundle 1 built | pass |
| 2 | a wrong SHA-256 is refused and writes nothing | pass |
| 3 | bundle 1 loaded with the owner's command | pass |
| 4 | loading bundle 1 again is refused (version 1 does not follow version 1) | pass |
| 5 | version 1: every step and CSV of both examples answers 200, signed in and not | pass |
| 6 | version 1: every version's stored records CSV equals a fresh build | pass |
| 7 | bundle 2 built (the spall example only, as version 2, title corrected) | pass |
| 8 | bundle 2 loaded over bundle 1 with the owner's command | pass |
| 9 | version 1 is kept beside version 2 | pass |
| 10 | version 2: every step and CSV of both examples answers 200, signed in and not | pass |
| 11 | version 1 is shown as replaced, with the reason | pass |
| 12 | the steps show version 2 | pass |
| 13 | version 2: every version's stored records CSV equals a fresh build | pass |
| 14 | a re-run attaches to version 2 and matches its stored result | pass |
| 15 | a re-run without signing in is refused | pass |

**Bundles.**
- Bundle 1: SHA-256 c63b8aba866b473b…; the grain-size example (10 papers, tested by run 16) and the spall example
  (30 papers, 841 records).
- Bundle 2: SHA-256 968be78956b70238…; the spall example only, as version 2, with the title "Spall strength and
  strain rate in metals (rehearsal correction)" and the reason "Rehearsal: a deliberately corrected title".

**What the checks cover.**
- **Screens.** "Every step and CSV answers 200" means the eight steps and the records CSV of both examples, read
  without signing in and signed in. After version 2, Home shows the corrected title.
- **Stored files.** "Equals a fresh build" compares each version's stored records CSV byte for byte with a build done
  at that moment (`hypocurate examples check-files`). After version 2 it covers all three versions.
- **The re-run.** It ran signed in, from the Result page's own form. It is stored against version 2 and matches
  version 2's stored result. Version 1 has none.

## 3. The preview, rebuilt at version 1

`hc_preview` was rebuilt the same way (the same backup; run 16, the same freeze) and loaded with the owner's command
from a bundle built from it (SHA-256 8e4476ee00f7df15…; its inner manifest is identical to bundle 1's; the zip's own
timestamps differ, so each build has its own hash). Both stored CSVs equal a fresh build. The preview is at
https://solid-enigma-r696g95wp9hx6g-8011.app.github.dev (the Codespace's forwarded port: only the owner can open it).

## 4. Found

Nothing failed. One note for the live load: a bundle's SHA-256 changes with every build, even from the same data,
because the zip records the time each file was written. The owner loads with the hash printed by the build being loaded.

## 5. Version 2: after the review of the merge 1 packet (commit fda0d2f)

The load command changed for the review (points 2 and 5): it prints where it will write and what it matches, and
writes only after the person types yes. Version 1's run predates that, so the rehearsal was run again on a database
built fresh the same way (`hc_rehearsal2`; run 16, freeze `7831493794c5…`), with the script answering the prompt
through the command's input. Four checks were added to the fifteen:
- answering anything but yes writes nothing (answered "no": 0 projects);
- the confirmation shows the host, port and database, the schema, the build's own contents lines, the run, "10 of the
  10" documents and "public at once" for both examples, and not the password;
- `hypocurate examples status` lists both examples with one stored file each;
- `hypocurate examples check-files`, through the command, finds every stored file equal.

**Result: 19 checks, all passed.** Bundle 1 `368eadf03929…`, bundle 2 `1dc463cadd00…`. Record:
`~/hc-work/stage-b/rehearsal2/rehearsal_record.json`; log `~/hc-work/stage-b/rehearsal2.log`; the script of version 1
is kept as `~/hc-work/stage-b/rehearse_v1.py`.

## 6. Version 3: after the review of packet version 2 (commit 2b550d9)

The commands now take the expected host, port and database name, and the load the expected run (the review of packet
version 2, point 2). Every command in the rehearsal is given the scratch database's values and the load
`--expect-run 16`. Two checks were added to the nineteen:
- another database than the expected one is refused before anything is read or written (0 projects);
- another run than the expected one (11, where the database's matching run is 16) is refused before the confirmation.

The build prints the manifest hash beside the zip hash; bundle 1's was
`197e0f2b2202426e9e2b49a1890c66bb5f64d0f74e75ec2ffe2956415a496e5b`, equal to the reviewed preview build's.

**Result: 21 checks, all passed**, on `hc_rehearsal3`, built fresh the same way (run 16, freeze `7831493794c5…`).
Bundle 1 `64791967e17e…`, bundle 2 `5f8bb7837aec…`. Record: `~/hc-work/stage-b/rehearsal3/rehearsal_record.json`; the
script of version 2 is kept as `~/hc-work/stage-b/rehearse_v2.py`.

## 7. Version 4: the grain-size example's run freeze (commit 6ec28c3, 2026-11-30)

The build script now names the live run 11's freeze (`e872ac75…`), which no scratch database has (packet section 13).
Bundle 1 is built with `--grain-run-freeze` set to the scratch database's run 16 (`7831…`), and the build prints that
the bundle is not for the live database. Three checks were added before the twenty-one:
- the default build names the live freeze and prints no warning;
- loading it with `--expect-run 16` is refused before the confirmation, nothing written;
- loading it without `--expect-run` shows "NONE FOUND (the load will refuse)" and the load refuses it, nothing written.

**Result: 24 checks, all passed**, on `hc_rehearsal5`, built fresh the same way. Record:
`~/hc-work/stage-b/rehearsal5/rehearsal_record.json`; log `~/hc-work/stage-b/rehearsal5.log`. A first run on `2eaacd6`
(the same code, before a date in its comments was corrected) also passed 24 of 24 (`hc_rehearsal4`). The script of
version 3 is kept as `~/hc-work/stage-b/rehearse_v3.py`.
