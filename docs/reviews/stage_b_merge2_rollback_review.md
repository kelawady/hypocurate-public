# Stage B merge 2, step 13: the rollback patch (for the second model's review)

Written for: the second model (ChatGPT) reviewing one change, and the owner.
**Approved by the second model at round 2 on commit `d7988c1` (2026-12-03), for the rehearsed scope:** the two
examples and the rehearsed rollback paths (section 8).

Date: 2026-12-02. Branch: `rollback-m2-sim` (the simulated rollback of merge 2 on top of merge 1; pushed to the private repository as a backup since
2026-12-03, no pull request).

## 1. What the rehearsal found

Merge 2's plan said a rollback of merge 2 leaves merge 2's rows in the database, unused, because
"merge 1's screens read only `kind = 'imported'` readings and `kind = 'example'` projects".
The step 13 rehearsal showed that statement was false. On a copy of the rehearsal database, after the paid
re-read of Paper 8 (line 10), the paid upload and its deletion (line 11) and a stopped re-read, merge 1's
code (the live image, 2ada0e7, with 0012 and its models) showed:

- **signed out:** 73 of 110 pages differed from merge 1's. The spall example said "31 papers", listed Paper 8
  twice on Papers and Reading, counted 438 records instead of 435, and showed Paper 8 with 6 records
  instead of 3 (its re-read's records added to the stored ones).
- **signed in:** the deleted upload was listed as a third project with merge 1's eight steps. Its Records page
  answered 500 (a template error), and its `/remove` address reset the connection.
- **not seen on a page, but worse:** a re-run of the spall example after a rollback would have rebuilt its
  records from every reading, re-reads included, and so tested different data than the stored result.

The cause: merge 1's queries join `reading` with no filter on its kind, and list projects of every kind to
signed-in visitors. In merge 1 a paper only ever had its imported reading, and every project was an example.

## 2. The patch

Two named settings in `hypocurate/projects/view.py`, the vocabularies of migration 0011:

```python
SHOWN_PROJECT_KINDS = ("example",)
SHOWN_READING_KINDS = ("imported",)
```

Each query below now carries `r.kind = ANY(:rk)` or `p.kind = ANY(:pk)`. A project with a version of another kind
is "not found" (`NoSuchProject`, 404), the same answer as for a slug that does not exist.

(Diff: section 6.)

## 3. Every merge 1 statement on the six tables, and whether merge 2's data reaches it (round 2)

Merge 1 = 2ada0e7. The six tables are project, project_paper, reading, reader_record, reader_value and project_file.

**The search** (round 2, finding 1; the commands and their full output are in `round2/search_*.txt` and
`round2/statements.txt`):
- **SQL:** a parse of every Python file in 2ada0e7 outside `tests/` and `docs/` (`round2/find_statements.py`). Each
  string literal, with adjacent literals joined and f-strings included, that names one of the six tables after FROM,
  JOIN, INTO or UPDATE counts as one statement. Result: **24 statements: 6 inserts, all in the example loader, and 18
  reads.** All 24 are in `hypocurate/projects/`.
- **The ORM:** `git grep` of the six model classes (`Project`, `ProjectPaper`, `Reading`, `ReaderRecord`,
  `ReaderValue`, `ProjectFile`) outside `models.py`. Nothing uses them: the matches are prose, and
  `scoring/profile_score.py` has its own `ReaderRecord` dataclass.
- **Templates and other files:** `git grep` for the tables after FROM, JOIN, INTO or UPDATE outside Python found
  nothing. Templates receive values from the web layer and run no SQL.
- **Table names built from a variable:** four places. Only one can name the six tables: 0011's downgrade check (D1
  below). `documents/bundle.py` names only the pilot tables, and `run_view._time` names only `plan` and
  `run_snapshot`.

**Merge 2's writes** to the six tables, for the "reached?" column (a0344b4):
- the example loader (unchanged);
- an upload: its `project` row (kind `uploaded_paper`, version 1) and its `project_paper`;
- a reading (re-read or first read): `reading`, `reader_record` and `reader_value`, under an existing `project_paper`.

The upload and re-read workflows create no `project_file` rows (the example loader inserts one, `bundle.py:255`).

**One row per statement.** Line numbers are merge 1's.

| # | Statement (2ada0e7) | Tables | Could merge 2's rows reach it? | Patch |
|---|---|---|---|---|
| V1 | `view.py:44` `latest` | project | yes: uploads | the whole slug hidden if any version is of another kind (`HIDDEN_SLUGS`) |
| V2 | `view.py:60` `open_to_all` | project | **already rejects other kinds.** It reads every version's kind, an upload's included, and that read is what makes it refuse, a mixed slug included | none |
| V3 | `view.py:69` `project` | project | yes: an upload's slug, signed in | another kind is NoSuchProject (404) |
| V4 | `view.py:86` `project`, papers | project_paper, reading, reader_record, reader_value | yes: a re-read duplicates a paper's row | imported readings only |
| R1 | `records.py:120` `spall_papers` | project_paper, reading, reader_record, reader_value | yes: re-read records | imported only |
| R2a | `records.py:135` `spall_paper`, the paper | project_paper | no. A re-read adds no `project_paper` row; an upload's row is under its own project, whose id V3 refuses | none |
| R2b | `records.py:140` `spall_paper`, its records | reading, reader_record, reader_value | yes | imported only |
| R3 | `records.py:187` `spall_value` | project_paper, reading, reader_record, reader_value | yes: a re-read value's id | imported only |
| R4 | `records.py:193` `spall_value`, others | reader_value | no. It reads by R3's value's exact `record_id`, an imported reading's; a re-read's records have their own ids | none |
| R5 | `records.py:228` `spall_counts` | project_paper, reading, reader_record, reader_value | yes | imported only |
| S1 | `results.py:114` `_spall_records` | project_paper, reading, reader_record, reader_value | **yes: a re-run would test re-read data** | imported only |
| T1 | `steps.py:162` `spall_records_csv_in` | project_paper, reading, reader_record, reader_value | yes | imported only |
| B1 | `bundle.py:134` `preview` | project | reads only the latest version number of the bundle's slug. A bundle naming an upload's slug would see "1"; the load then refuses (B3) | none |
| B2a | `bundle.py:180` `status`, versions and counts | project, project_paper, reading, reader_record, reader_value | yes: uploads, re-read counts | the whole slug hidden; imported counts |
| B2b | `bundle.py:192` `status`, stored files | project_file | the upload and re-read workflows create no `project_file` rows; an upload has none. Filtered by the same rule as B2a so the two agree | the whole slug hidden |
| B3 | `bundle.py:211` `_load_example` | project | **yes, before round 2: nothing stopped a bundle from naming an upload's slug.** Version 2 with a reason would have loaded an example version on top of the upload | **round 2:** the same statement also reads the slug's kinds; a slug with another kind is refused (`BundleRefused`), with a test |
| B4 | `bundle.py:267` `check_stored_files` | project, project_file | yes: uploads listed | the whole slug hidden |
| B5 | `bundle.py:282` `stored_file` | project_file | no. Its one caller (below) passes a project id that came through V3 | none |
| D1 | `0011_projects.py:261` downgrade check | all seven of 0011 | no page or command runs it. It refuses when any row exists, as it already does with the examples | none |
| (V5) | `view.py` `project`, stored result | project_result: **outside the six tables, listed for completeness** | no: `kind = 'stored'` | none |

Totals:
- **Of the 18 application reads, 13 were changed and five were retained** (V2, R2a, R4, B1, B5). Each row
  gives its reason.
- **Also listed:** D1, a migration check, and V5, outside the six tables.

In round 1 the table had 17 rows. It grouped B2a and B2b into one and R2a and R2b into one, and it counted V5.

**B5's callers** (`round2/search_stored_file.txt`):

```
$ git grep -n "stored_file\b" 2ada0e7 -- ":!tests"
hypocurate/projects/bundle.py:280:def stored_file(engine: Engine, project_id: int, name: str) -> bytes | None:
hypocurate/web/app.py:236:        data = pb.stored_file(engine, p["id"], "records.csv")
```

The caller is `project_records_csv` (`app.py:222-236`, route `/projects/{slug}/export/records.csv`): `p = pv.project(engine, slug, open_kinds=...)` (V3),
then `pb.stored_file(engine, p["id"], ...)`. The same holds at d66bdf2 and in the round 2 commit.

## 4. The new test

`tests/test_rollback_m2_kinds.py::test_merge_1_s_code_does_not_see_the_rows_merge_2_left`. It loads an example
under the published spall slug, so its pages are open to visitors who are not signed in. It saves every page,
the CSV, `status`, `check-files`, the re-run's input records and the project list. Then it adds what merge 2
leaves:

- a finished re-read of paper 1 with changed values and one extra record;
- a re-read stopped while queued;
- an upload, read once;
- an upload read and then deleted.

It then checks:

- every signed-out page is byte-equal to before;
- every signed-in page is byte-equal to before, except the month's spending line, which must now include the
  readings' calls (merge 1's monthly cap counts every model call; a rollback must not hide money already spent);
- a re-read's value id gives the same page as a value id that does not exist;
- the CSV, `status`, `check-files`, the re-run's records and the list are unchanged;
- both uploads are unlisted, and every address answers 404 signed in and 303 or 404 signed out;
- no row in any table changed while the pages were read.

**Mutation checks** (each must make the test fail):

| Removed | Result |
|---|---|
| the whole patch | fails (signed out, `/` changed) |
| view.latest's filter | fails (/projects errors: the cards ask for an upload that V3 now refuses) |
| view.project's kind check | fails (an upload's address answers 303 rather than 404) |
| view.project's papers filter | fails (signed out, `/` changed) |
| records.py's filters | fails (signed in, Records changed) |
| results.py's filter | fails (the re-run's records changed) |
| steps.py's filter | fails (the CSV changed) |
| bundle.py's filters | fails (`status` changed) |

**Round 2 mutation checks** (commit `d7988c1`; each rule undone alone, its test must fail):

```
CAUGHT  loader refusal removed: E       AssertionError: Regex pattern did not match. / 1 failed in 4.79s
CAUGHT  status/check-files per version, not whole slug: E           AssertionError: {'mixed-test', 'spall-test'} / 1 failed in 4.49s
CAUGHT  check-files per version, not whole slug: E           AssertionError: {'mixed-test', 'spall-test'} / 1 failed in 4.84s
CAUGHT  signed-in /projects lists nothing (an empty list must not pass): E       assert ('/projects/spall-test' in '<!doctype html>\n<html lang="en">\n<head>\n  <meta charset="utf-8">\n  <meta name="viewport" content="width / 1 failed in 4.38s
CAUGHT  re-run reads every reading kind (caught at the reconstructed-records comparison, `spall_records(...) == before["records"]`; the `spall_test` equality assertion after it was not reached by this mutation, and is not claimed separately): E       assert [('Paper1', [...ngth'])], {})] == [('Paper1', [..._tests': []})] / 1 failed in 6.77s

Loader refusal removed, each case alone (test_a_bundle_never_loads_onto_an_upload_s_slug):
  version 1: still refused, by the existing version-order rule ("upload-1: version 1 does not follow the latest loaded (1)"); the new refusal comes first with the clearer reason.
  version 2: "DID NOT RAISE BundleRefused": without the new refusal the bundle loads an example version onto the upload's slug (the gap of finding 3).
```

## 4b. Two changes to merge 1's tests in the rollback (the rollback keeps migration 0012)

The first full suite run on the rollback commit found 114 failures and errors (90 failed, 24 errors, of 3,437).
None came from the patch.

1. **The test bundle's schema.** `tests/test_web_projects.py::load` built bundles marked schema "0011". The
   rollback keeps 0012, so merge 1's loader rightly refused them. The rollback now keeps merge 2's version of this
   file, which marks the bundle with the database's head revision. It is the same file as merge 2's (a 4-line
   difference from merge 1's). The loader's schema check is unchanged.
2. **The kind helper.** `tests/test_web_open_pages.py::make_kind` turns a loaded example into a project of
   another kind. It now also drops 0012's kind-dependent constraints on its own test database, as merge 2's
   version does. Only that hunk is taken: merge 2's other two hunks test merge 2's `job` parameter, which
   merge 1's code does not read.

Then four signed-in assertions in `test_web_open_pages.py` conflicted with the patch: they asserted merge 1's design,
in which a signed-in visitor sees projects of every kind. The owner chose (2026-12-02) that after a rollback a
signed-in visitor sees nothing of a project of another kind. The four lines now assert:

- an address of the other project answers 404 signed in, and the project is still in the database (line 163);
- signed in, `/projects` does not list it, and it is still in the database (line 189);
- the same for a slug with one version of another kind (line 203);
- the planted-value test no longer reads its planted title and shot from signed-in pages. Its proof that the
  fixture planted them is now a database query (each is found once), followed by the new signed-in absence
  (line 672).

Every signed-out assertion in those tests is unchanged. After these changes, the six affected files and the new
test pass (155 tests).

## 5. Merge 2's own code, checked the other way

Merge 2's own code was checked for a query that should be limited to a kind and is not (a0344b4; 14 files, about
90 queries). It is consistently scoped:

- **Readings:** the examples' screens, CSV and re-run read only imported readings, or the one reading of a given
  job. An upload's screens read its first read.
- **Comparison:** a re-read is compared with the paper's imported reading.
- **Allowed only from the spall example:** re-reads (`can_reread`: kind example, the v2.1 profile) and uploads.
- **Delete:** only uploads, which the database also enforces.
- **Reader input:** the reader's input is the job's own paper.
- **Visibility:** an upload's pages and the figure crops are signed-in only.

Two small points, both in command-line tools, not pages:

- `examples status` lists uploads but counts only imported readings, so an upload shows 0 readings and 0 records;
- `examples check-files` lists each upload as having no stored CSV and as not equal.

Live has no uploads at deploy time, so the deploy's check is clean. After the first upload, though, check-files'
output would look like a failure. **Recommendation:** limit both to examples in merge 2 too, with a test. It is a
small change to code already approved, so it is the owner's call.

## 6. The diff

Commit `d66bdf2` on `rollback-m2-sim` (parent 3cfd4c2). Whole suite: 3,437 passed, 0 failed, 53:16. Image
`rollback-m2-d66bdf2` (sha256:d40a63d0…) content equal to the commit, 291 files.

(attached: `git show d66bdf2`)

## 7. The rehearsal, before and after

**Before (the plain rollback, 3cfd4c2):** described in section 1.

**After (the patched rollback, image `rollback-m2-wip`, sha256:d40a63d0…, the live image plus 0012, the models
and the five patched files).**

The rollback database is a copy of the rehearsal database. It holds:
- the finished re-read of Paper 8 (line 10, $0.50);
- a re-read stopped while queued;
- the deleted upload of Paper 28 (line 11);
- an upload made for this stage and stopped while queued (no request sent, $0).

The reference is merge 1 itself (the live image, unpatched) on a throwaway copy of the same database with merge 2's
rows taken out. Both therefore include the two re-runs the rehearsal did under merge 2 (a merge 1 feature).

| Check | Result |
|---|---|
| Images: each digest equal to the one recorded | pass |
| The copy holds the four kinds of merge 2 rows above | pass |
| The reference copy holds none of merge 2's rows | pass |
| Pre-deploy: recognises 0012, changes nothing | pass ("schema at 0012", every table's hash unchanged) |
| Signed out: all 110 pages byte for byte equal to merge 1's on the same data | **pass: 0 differ** |
| Signed out, against the pages saved this morning before merge 2 | 4 Result pages differ, by merge 1's own "Latest re-run" box from the rehearsal's 14:41 re-runs ("the same numbers as stored") |
| Signed in: every page equal to merge 1's on the same data, apart from the month's spending | **pass: 0 differ**; no page errors. The spending line reads $1.84 (the readings' $1.83 plus $0.0098 from run 16's stub-provider calls), so it still counts the readings, as the monthly cap does |
| Both uploads, kept and deleted: not listed; every address 404 signed in, 303 signed out | pass |
| A re-read value's number gives the same page as a value that does not exist | pass |
| `examples check-files`: the two examples only, every stored CSV equal | pass |
| Reading every page changed no row: merge 2's rows are where they were | pass (every table's hash unchanged) |
| Re-runs of both examples, with the re-reads in the database, match the stored results exactly | pass; they added only their two project_result rows |
| The rollback's worker runs and idles; the web log has no error | pass |

## 8. Round 2: approved (owner, 2026-12-03)

The second model approved the rollback patch at round 2, on commit `d7988c1`: "I approve the rollback patch for the
rehearsed scope." Nine of its ten round-1 items were resolved, and it found no further defect. Item 1 needed three
wording edits, made here and in the packet, with no code change and no new review round:
1. Section 3's totals now read "Of the 18 application reads, 13 were changed and five were retained", without the
   "can be reached / cannot" classification; each row gives its reason.
2. Merge 2's writes: "The upload and re-read workflows create no `project_file` rows". The example loader inserts
   one, at `bundle.py:255`.
3. The re-run mutation is caught at the reconstructed-records comparison. The `spall_test` equality assertion after it
   was not reached by that mutation and is not claimed separately (section 4, round 2 mutation checks).

**Scope of the approval:** the two examples (grain size and spall) and the rehearsed rollback paths. Those are a
re-read, a stopped re-read, a kept upload and a deleted upload, on a database at 0012, with merge 1's code and the
patch. It does not cover a rollback made again on the real main after the merge, which repeats the same proofs before
it is called ready (packet, owner's step L10).
