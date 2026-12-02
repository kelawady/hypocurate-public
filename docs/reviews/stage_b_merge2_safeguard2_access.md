# Stage B merge 2, safeguard 2: what the reader and the Figure Reader may see (stop 4)

Version 2026-12-01 v4 (v1 went to the second model's first round; v2 answered it, section 5, and went to round 2;
v3 answered round 2, section 6, and went to round 3; v4 records the approval at round 3, section 7). Branch
`stage-b-merge2`. For the owner, and for the second model's review. The code goes to the reviewer as text pasted into
the message, not as attached files: `~/hc-work/stage-b/review_safeguard2_paste.md` holds this description followed by
the code. No model was called; nothing was spent.

## 1. What it does, in plain words

A live reading reads one paper with reader version 2, frozen. Its two roles are the **reader** (text readings and
Stage A's formula pass) and the **Figure Reader** (locating figures, then reading each one).

**CLAUDE.md rule 2** says what each may be told. The reader gets the paper and the profile's field definitions and
reading instructions, never the claim, its direction, the plan or other papers' values. Merge 2 adds:

1. **Two access roles,** `reader` and `figure_reader` (`hypocurate/access/allowlist.py`).
   - **Where they live:** at a new stage, `reading`, which holds while the reading job is running and no stop has been
     asked. It is not a run stage; a reading has no run.
   - **What each reads:** exactly two fields:
     - `reading_paper`: the job's paper only. For an upload it is the stored PDF's bytes. For an example it is the
       file's name under `data/papers/`. In both cases it comes with the hash the job names and the name the
       reader's records carry. The access layer reads no file; an existing safeguard test enforces that. The trusted
       reading process reads the file and checks its hash.
     - `reading_profile`: the locked profile's name and fingerprint.
   - **The limits:** no other role reads anything at `reading`, and neither role reads anything at any other stage.
2. **A binding,** made by the trusted dispatcher (`dispatch.bind_reading(engine, job, role)`).
   - **What it binds:** one of the two roles to one reading job.
   - **When it is refused:** for any other role, a job that is not running, or a job with a stop asked. Every binding,
     granted or refused, is in the audit log.
   - **What it records:** the binding's context names the job and the role, and no run.
3. **Every request goes through its binding.**
   - **When the reading starts:** the reading process binds both roles and takes the paper through the reader's
     access object.
   - **Before each request:** the site's client reads the profile through the access object bound to that request's
     role. It sends nothing, and writes a refusal to the audit log, if there is no such binding, if the binding is for
     another job or another role, or if it no longer holds (the job ended).
   - **A stop asked meanwhile:** it ends the reading "stopped", not "failed".
   - **The stop's boundary** (the same rule as safeguard 1): a stop that wins the job's row lock prevents the next
     reservation; a request already reserved may still be sent and is counted. The access check comes before the
     token count, so a stop asked after it is caught by the reservation, which reads the job's status and stop under
     its row lock (`reading/client.py`, `RecordedClient._reserve`) and raises `StopAsked` before generation is reserved or streamed; the authorized token-count request may already have reached the provider (the token count is not billed). A test asks a stop while the
     token count is made: one token count, no generation request reserved or streamed, and no call recorded.
   - **The job's profile and reader** (round 1): before any request, the reading process refuses a job whose profile
     is not the one the runner loads (`freeze.PROFILE`) or whose reader fingerprint is not the frozen reader's
     computed from the deployed files. It ends "failed" with the reason. The queue sets both from the same constants
     and the job's row cannot change afterwards, but nothing checked them when the job runs; now it does.
   - **An example's file** (round 1): the path is resolved and refused unless it lies inside `data/papers/`, before
     the file is opened. The database already refuses a stored path that climbs out
     (`data_file ~ '^data/papers/[a-z0-9_-]+/[^/]+[.]pdf$'`); the resolve check also catches a link that points
     outside.
   - **A reading context names only its reading job** (round 1): the access context refuses a reading job together
     with a run, an invocation, a source, an agent setting or a parsed document.
4. **What the model receives is what the frozen code builds.** The frozen reader builds its own requests from the
   paper and the locked profiles; merge 2 changes none of it (decision B). What it sends:
   - **Text readings:** the PDF, and the reading instructions and field definitions.
   - **The formula pass:** the PDF, the formula library's names, and the reader's own earlier records as text.
   - **The Figure Reader:** crops that trusted code cut from the paper. For the specified figure tasks (identifying a
     plot's markers, describing a trace's curves, reading a figure by eye) it also gets up to 500 characters of
     whitespace-normalized text from the paper's first page, which can hold a title, authors, an abstract's
     hypothesis, a result or a citation. The locator sees whole pages at 100 dpi.
   - **No caption is sent on the site's path.** The frozen functions that can add a caption are
     `reader_model.describe_traces` and `by_eye.read_traces` / `by_eye.read_plot`, each with an optional `caption`
     that defaults to empty. Every production caller leaves it empty: `v2/figure_pass.py` lines 392 (`traces.read_traces`,
     which passes its own empty default on to `describe_traces`), 395 (`v2/figures.read_plot`, which has no caption),
     401 and 405 (`by_eye.read_traces` and `by_eye.read_plot`, no caption); `plots.read_plot` calls
     `identify_markers`, which takes no caption. Stage A's own figure pass (`reader/figure_pass.py` lines 273 and 276,
     not on the site's path) passes none either.

   The tests check the requests themselves (section 3), not the code that builds them.

## 2. Points for the reviewer to answer, one by one

1. **The complete input.**
   - **What the test does:** it reads a real paper through the frozen reader, end to end, on the site's path: real page
     text, real rendering and cropping, with a simulated locator reply. Since round 1 it runs through the reading
     process's own path (`child.do_job`: the bindings, the paper through the reader's access object and its hash
     check, the Stopping wrapper). It then accounts for every block of every request:
     - each system prompt is one the frozen code builds from the locked profiles;
     - each document is the job's PDF;
     - images go to the Figure Reader only;
     - each text block is one of the frozen code's own asks, or the formula pass's wording around the reader's own
       records, or (where the code adds it) the first page's opening text before an ask;
     - the tools are the frozen formula tool, and there is no thinking block.

     And since round 1, every field of every request equals the value the frozen code builds: model, system prompt,
     messages, tools, output settings with their schema, and output limit, with no thinking. Each image is compared
     byte for byte with the same trusted code's render of the fixture PDF: each locator image with that page at 100
     dpi, each Figure Reader image with the crop at the located box. Each token count sends exactly its request's
     model, system prompt, messages and tools.
   - **The question:** is that accounting complete, or is there a way for other content to reach a request?
2. **Planted values.**
   - **Where the markers go:** in the claim, in another paper's stored values and title, in this paper's stored values,
     and in the name of the person who asked.
   - **The plan:** its own wording, the strings that are not also in the profile, is checked as well.
   - **The result:** none reaches any request, nor any token count.
   - **And a reading twice** (round 1): the same paper read twice through the reading process, with the PDF, the
     profile and the simulated replies held fixed, and everything rule 2 keeps from the reader different: the
     claim's words, its direction reversed, the plan, the other paper's stored values, this paper's earlier stored
     values and the person who asked. Every request and every token count is identical, byte for byte. This also
     covers a change of direction alone, which a marker cannot show.
   - **The question:** are these the right places?
3. **The binding.**
   - **What it covers:** the context names a reading job and a role.
   - **The stage:** it is read under a share lock on the job's row, so a stop or an end waits for the read in
     progress.
   - **The question:** can an access object be used for another job, after its job ended, or for the other role?
4. **Readings run outside the file guard** (owner, 2026-12-01).
   - **What the guard does:** analysis runs work in a child process under the file guard, a tripwire against
     accidental file access. It refuses reading `data/`, writing outside a scratch folder, and starting another
     program.
   - **Why readings cannot use it:** the frozen reader must do all three. It reads the paper's PDF, writes figure crops
     to its own folder, and starts the helper Python (pymupdf) for page text and images.
   - **How readings run instead:** in their own process, started by the worker and dying with it (tested: killing
     the worker kills the reading process within two seconds, `test_the_reading_process_dies_with_the_worker_that_started_it`,
     with the mechanism's own tests in `tests/test_guarded_parent.py`). That process takes exactly one job number on its
     standard input; the worker can select only a reading job through this entry point. Tests show:
     - anything else on its input is refused;
     - analysis runs are still started under the guard exactly as before.
   - **Why that is acceptable:**
     - The guard is not a sandbox (CLAUDE.md, threat model). Only trusted, reviewed code runs, and models never
       execute code.
     - The deployed image holds no `tests/` and no `docs/`.
     - What a reading's model sees is fixed by the access roles and tested on its requests (points 1 and 2).
   - **The question:** is this acceptable under the stated threat model?
5. **The Figure Reader's input and CLAUDE.md rule 2.**
   - **What rule 2 says today:** the Figure Reader sees a crop "with its caption".
   - **What the frozen code does:** on the site's path it sends no caption (section 1, item 4, with the callers). With
     the specified figure tasks it sends up to 500 characters of whitespace-normalized text from the paper's first
     page (its own comment: "so that a series credited to the paper's own authors is not taken for other work"). That
     text can hold a hypothesis, a result or a citation; it is the paper's own text, which the reader already has.
   - **The owner's decision (2026-12-01):** reword rule 2 to say exactly this. The wording is in section 4.
   - **The question:** can a paper's opening text carry anything rule 2 keeps from the reader?
6. **An open address's new parameter** (merge 1's open-pages safeguard).
   - **What was added:** step 4 added `job` to the project step pages, which are open without signing in for the
     examples.
   - **Signed out:** it is ignored. Live readings are for signed-in visitors only. Since round 1 the parameter is
     taken as text and read only for a signed-in visitor (a malformed value used to be answered 422 before the
     handler ran); signed in, a value that is not a number is a 404. A test shows a signed-out visitor gets the same
     status and the same page on the Papers, Reading and Records steps with `job` omitted, naming a real private job,
     naming a job that does not exist, and malformed.
   - **The tests:** merge 1's open-pages test lists and exercises it, including against a database that refuses
     writes.
   - **The question:** does this change what an open page can show or do?
7. **Code roles and the access layer's rules.**
   - **What is unchanged:** the two roles use the layer's existing transaction, policy check (role, stage, list) and
     audit rows.
   - **What was added:** the stage check (`reading_stage`) and three denial codes.
   - **The question:** is anything in the layer's guarantees weakened for the other roles?

## 3. Tests (all passing)

`tests/test_reading_access.py`, 28 tests (17 at v1):
- **Binding:**
  - both roles bind to a running job, read exactly their two fields, and are refused any other;
  - no other role binds;
  - a queued job, a job with a stop asked, and an ended job cannot be bound;
  - an unknown job is a logged failure;
  - a binding stops holding when a stop is asked.
- **The client:**
  - a request with no binding, with a binding for another job, or with the other role's binding sends nothing, and
    the refusal is logged as `not_bound`;
  - a request after the reading ended sends nothing;
  - every request reads through its binding first.
- **What reaches the model** (through the reading process, `child.do_job`, since round 1):
  - no planted value reaches any request;
  - every request's input is accounted for;
  - every field of every request and token count equals its expected value, images byte for byte (round 1);
  - a reading twice, with everything rule 2 keeps from the reader different, sends byte-identical requests and
    counts (round 1).
- **Round 1, also:**
  - a job whose profile or reader fingerprint is not the runner's is refused before any request;
  - an example's file that resolves outside `data/papers/` (a climbing path, a link) is refused before it is opened;
  - a reading context refuses any other identifier.

**Also:**
- `tests/test_access_layer.py`: the owner's table gains the two roles at `reading`, and its existing test that the
  access layer reads no file still holds.
- `tests/test_reading_runner.py`: the reading runs with exactly the locked profile and the formula pass's own.
- The spending, job and screen tests run with both roles bound, as the reading process binds them.
- Round 1: `tests/test_reading_spending.py`, a stop asked during the token count sends nothing;
  `tests/test_reading_jobs.py`, the reading process dies with the worker that started it;
  `tests/test_reading_screens.py`, a signed-out visitor gets the same page whatever `job` holds (3 steps).

**Mutation checks:**
- **Each caught:**
  - the client sends without checking its binding (5 tests fail);
  - a binding still holds after a stop (2);
  - any role may bind (4);
  - the site's client puts the requester's name into the system prompt (2).
- **First equivalent, then caught:** the runner reading with profile v2 instead of v2.1 sends the same requests,
  because the two share their reading instructions and fields. A runner test now fails on it.
- **Round 1, each caught:**
  - an unrelated valid PNG in place of each image (1; the v1 accounting test passed it);
  - a changed schema (5);
  - the project's plan key added to each system prompt (8, including the twice-read test; the marker test does not
    catch it);
  - a reservation that ignores a stop (1);
  - the reading process started without the worker's id (1).
- **Round 1, failing before the fix:** the profile check (2), the `data/papers/` check (1), the context (6), the
  signed-out `job` page (3).

**Register:**
- `access_allow_lists` updated, with its earlier wording in the history;
- new entry `reading_access`, updated in round 1 with its earlier wording in the history;
- `open_pages_without_sign_in` updated in round 1 (the `job` parameter), with its earlier wording in the history.

## 4. The rewording of CLAUDE.md rule 2 (decided by the owner on 2026-12-01, to go in with this merge's packet)

Rule 2's Figure Reader paragraph today begins: "sees one figure crop that trusted code cut from the paper, with its
caption." The wording for that sentence:

> The Figure Reader sees one figure crop that trusted code cut from the paper. For the specified figure tasks
> (identifying a plot's markers, describing a trace's curves, reading a figure by eye) it also receives up to 500
> characters of whitespace-normalized text from the paper's first page. The locator receives whole pages. The
> application does not add the project claim, its direction, the plan or values from stored readings of other papers.

(Approved by the owner on 2026-12-01, after the second model's first round, in place of the earlier draft.)

And one sentence added to the access contract (CLAUDE.md, rule 2's first paragraph): "In Stage B a live reading's
roles, the reader and the Figure Reader, are bound by the trusted dispatcher to one reading job (no run) and read only
the job's paper and the locked profile; readings run in their own process, outside the file guard, which analysis runs
keep."

## 5. Round 1: the reviewer's findings, and what changed (owner's items A to M, 2026-12-01)

The reviewer found no disclosure and accepted readings running outside the file guard. Nothing below changes what
the model receives: the new tests compare the requests with what the frozen code builds, and every one matched before
any code changed.

| Item | Finding | What changed |
|---|---|---|
| A (point 1) | The accounting test accepted any PNG | Every image is compared, byte for byte, with the same trusted code's render of the fixture PDF: each locator image with its page at 100 dpi, each Figure Reader image with the crop at the located box. Mutation: an unrelated valid PNG in place of each image fails the new test (the old test passed it) |
| B (point 1) | The schema and the token count's other fields were not checked | Every field of every request is compared with its expected value: model, system prompt, messages, tools, output settings with their schema, output limit, no thinking. Each token count's model, system prompt, messages and tools equal its request's. Mutation: a changed schema fails 5 tests |
| C (point 2) | A marker cannot show the direction alone | The same reading twice, with the PDF, the profile and the simulated replies fixed and everything rule 2 keeps from the reader different (the claim's words, its direction reversed, the plan, the other paper's stored values, this paper's earlier stored values, the requester): every request and every token count is byte-identical. The marker test is kept. Mutation: the project's plan key added to each system prompt fails this test; the marker test does not catch it, because the plan key is also in the profile |
| D (point 5) | "Never sends a caption" was shown only for the fixture | The production callers are checked and listed (section 1, item 4): none on the site's path passes a caption. The rule 2 wording is the owner's (section 4) |
| E (other finding 1) | Nothing tied the job's profile to the runner's | Before any request the reading process refuses a job whose profile or reader fingerprint is not the runner's, ending it failed with the reason. The test failed before the fix |
| F (other finding 2) | The captures bypassed the reading process | The accounting, planted-marker, twice-read and cache-mark captures all run through `child.do_job` (bindings, the paper through the access object with its hash check, the Stopping wrapper). Only the work folder is kept for the test to read |
| G (point 4) | Confinement under `data/papers/` was not shown | The path is resolved and refused unless it lies inside `data/papers/`, before the file is opened; the database's own pattern already refused a climbing path, and the resolve check also catches a link. The test (a climbing path, and a link pointing outside) failed before the fix |
| H (point 7) | The context did not forbid mixed identifiers | A reading context refuses any other identifier. The test failed before the fix; the existing access-layer and dispatch tests pass unchanged |
| I (point 6) | The route's handling of malformed values was not shown | A malformed `job` used to be answered 422 even signed out. `job` is now taken as text and read only signed in (a non-number is a 404 there). The test (omitted, a real private job, an unknown job, malformed) failed before the fix, on the 422. The route, `open_kinds` and the open-pages tests are in the code section |
| J (point 3) | The stop's boundary after the access check | The rule is stated as in safeguard 1 (section 1, item 3), with the lines of `_reserve` that recheck the stop. Test: a stop asked during the token count sends nothing. Mutation: a reservation that ignores the stop fails it |
| K, L | Wording | "The worker can select only a reading job through this entry point"; the coverage is real rendering and cropping with a simulated locator reply |
| M | The reading process dying with the worker | A new test starts the reading process as the worker does, kills the worker, and the reading process is gone within two seconds. Mutation: starting it without the worker's id fails the test |

## 6. Round 2: the reviewer's remaining findings, and what changed (owner's items 1 to 5, 2026-12-01)

The reviewer accepted the reservation behavior and requested a correction to item J's wording; the other items were
confirmed. Nothing below changes what the model receives.

| Item | Finding | What changed |
|---|---|---|
| 1 (additional finding 1) | A stop committed after both roles were bound and before the paper was read through the reader's access object raised `AccessDenied`, which ended the reading "failed" | The paper's read has the same stop-aware handling as the binding (`child._stopped_or_raise`): a stop asked meanwhile ends the reading stopped by the visitor. The other access reads outside a request were checked: the binding (already handled) and the client's check before each request (`RecordedClient._check_access`, already raises `StopAsked`). There are no others. Test: `test_a_stop_asked_after_both_bindings_and_before_the_paper_is_read_ends_the_reading_stopped` (stopped / visitor, no token count, no request, no call row). Mutation check: without the handling, the test fails |
| 2 (item J) | "Before anything is sent" is not exact: the token count may already have gone | Section 2's stop boundary, the test's docstring and name, and the register (`reading_access`) now say: "before generation is reserved or streamed; the authorized token-count request may already have reached the provider" (the token count is not billed). The test is now `test_a_stop_asked_between_the_token_count_and_the_reservation_reserves_and_streams_nothing`; its assertions are unchanged. The client's "Otherwise nothing is sent" stays: that access check comes before the token count |
| 3 (additional finding 2) | The paper's id goes into file names in the work folder | No rule made it one safe component: the database only requires an example's label to be trimmed and 1 to 200 characters long. The reading process now checks the id (`child.safe_paper_id`: ASCII letters, digits, dash and underscore only) after the paper is read and before any path is built from it; otherwise the reading ends "failed" with the reason, before any token count or request. An upload's id (`Upload` and the project's number) is safe by construction and goes through the same check. Tests: `test_a_paper_whose_name_is_not_a_single_safe_file_name_is_refused_before_any_request` (five labels, among them `Paper/3` and `../Paper 3`) and `test_the_paper_id_check_allows_only_letters_digits_dash_and_underscore`. Mutation check: a check that allows anything fails 10 cases |
| 4 (additional finding 3) | The request-accounting test allowed a run with no crop request and did not require every locator page | `_check_every_request` now also asserts that the locator saw every captioned page of the fixture and that at least one Figure Reader request other than the locator's carried the crop, compared byte for byte. Mutation check: a runner that skips the figure pass (the locator still runs) fails the test; the round-1 assertions let it pass |
| 5, D | The callers' bodies were not in the paste | Every production call that can carry a caption, as it stands: see below. None passes one |
| 5, F | The cache-mark capture was not identifiable | It is `tests/test_reading_spending.py::test_no_request_on_the_site_s_path_carries_a_cache_mark_other_than_the_5_minute_kind` (safeguard 1, round 2), which reads a real paper through `child.do_job` and checks every request's cache marks |

**Item D: every production call that can carry a caption.** Three frozen functions take an optional `caption`
(default `""`): `reader_model.describe_traces`, `by_eye.read_traces` and `by_eye.read_plot`. `reader_model.identify_markers`
takes none. Every call, verbatim:

- `hypocurate/reader/figures/traces.py` 364 and 371, the only caller of `describe_traces`; its own `caption` defaults to `""`:
  ```python
  def read_traces(crop: L.Crop, client: ReaderClient, paper: str, profile: str, caption: str = "",
                  inspect: bool = True) -> TraceReading:
      desc, r = M.describe_traces(client, png, paper, profile, caption=caption, note=crop.name,
                                  paper_head=L.paper_head(crop.pdf))
  ```
- the callers of `traces.read_traces`, neither passing a caption:
  - `hypocurate/reader/v2/figure_pass.py` 392 (the site's path): `r = TR.read_traces(crop, client, paper_id, profile["profile"])`
  - `hypocurate/reader/figure_pass.py` 276 (Stage A): `reading = TR.read_traces(crop, client, paper_id, profile["profile"])`
- `hypocurate/reader/v2/figure_pass.py` 401 and 405 (the site's path), the only callers of `by_eye`:
  ```python
  ans, rep = BE.read_traces(client, png, paper_id, profile["profile"], note=fig["name"],
                            paper_head=head)
  ans, rep = BE.read_plot(client, png, paper_id, profile["profile"], note=fig["name"],
                          paper_head=head)
  ```
- the data plots, which reach `identify_markers` (no caption parameter):
  - `hypocurate/reader/v2/figure_pass.py` 395 (the site's path): `r = FV2.read_plot(crop, client, paper_id, profile["profile"])`; `v2/figures.read_plot` has no caption parameter, and its line 84 is `ident, r = M.identify_markers(client, pp, paper, profile, note=crop.name, paper_head=L.paper_head(crop.pdf))`
  - `hypocurate/reader/figure_pass.py` 273 (Stage A): `reading = L.read_plot(crop, client, paper_id, profile["profile"])`; `plots.read_plot` has no caption parameter, and its line 150 is the same `identify_markers` call

A search of `hypocurate/` for `caption=` finds only `caption=caption` in `traces.py` line 371.

## 7. Round 3: approved (owner, 2026-12-01)

The second model approved safeguard 2 at round 3, on commit 3586f05, confirming items 1 to 5 of section 6. It asked for
one editorial correction, made here with no further review round: section 6 opened by saying the reviewer had confirmed
items A to M; it now says the reviewer accepted the reservation behavior and requested a correction to item J's wording,
and confirmed the other items. No code or test changed.
