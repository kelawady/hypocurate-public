# Stage B merge 2, safeguard 2: what the reader and the Figure Reader may see (stop 4)

Version 2026-12-01 v1. Branch `stage-b-merge2`. For the owner, and for the second model's review. The code goes to the
reviewer as text pasted into the message, not as attached files: `~/hc-work/stage-b/review_safeguard2_paste.md` holds
this description followed by the code. No model was called; nothing was spent.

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
4. **What the model receives is what the frozen code builds.** The frozen reader builds its own requests from the
   paper and the locked profiles; merge 2 changes none of it (decision B). What it sends:
   - **Text readings:** the PDF, and the reading instructions and field definitions.
   - **The formula pass:** the PDF, the formula library's names, and the reader's own earlier records as text.
   - **The Figure Reader:** crops that trusted code cut from the paper. For some asks it also gets the first 500
     characters of the paper's first page. The locator sees whole pages at 100 dpi.

   The tests check the requests themselves (section 3), not the code that builds them.

## 2. Points for the reviewer to answer, one by one

1. **The complete input.**
   - **What the test does:** it reads a real paper through the frozen reader, end to end, on the site's path: real page
     text, real figure location, real crops. It then accounts for every block of every request:
     - each system prompt is one the frozen code builds from the locked profiles;
     - each document is the job's PDF;
     - images go to the Figure Reader only;
     - each text block is one of the frozen code's own asks, or the formula pass's wording around the reader's own
       records, or (where the code adds it) the first page's opening text before an ask;
     - the tools are the frozen formula tool, and there is no thinking block.
   - **The question:** is that accounting complete, or is there a way for other content to reach a request?
2. **Planted values.**
   - **Where the markers go:** in the claim, in another paper's stored values and title, in this paper's stored values,
     and in the name of the person who asked.
   - **The plan:** its own wording, the strings that are not also in the profile, is checked as well.
   - **The result:** none reaches any request, nor any token count.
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
   - **How readings run instead:** in their own process, started by the worker and dying with it. That process takes
     exactly one job number on its standard input and can run nothing else. Tests show:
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
   - **What the frozen code does:** it never sends a caption. With some asks it sends the first 500 characters of the
     paper's first page (its own comment: "so that a series credited to the paper's own authors is not taken for
     other work").
   - **The owner's decision (2026-12-01):** reword rule 2 to say exactly this. The wording is in section 4.
   - **The question:** can a paper's opening text carry anything rule 2 keeps from the reader?
6. **An open address's new parameter** (merge 1's open-pages safeguard).
   - **What was added:** step 4 added `job` to the project step pages, which are open without signing in for the
     examples.
   - **Signed out:** it is ignored. Live readings are for signed-in visitors only.
   - **The tests:** merge 1's open-pages test lists and exercises it, including against a database that refuses
     writes.
   - **The question:** does this change what an open page can show or do?
7. **Code roles and the access layer's rules.**
   - **What is unchanged:** the two roles use the layer's existing transaction, policy check (role, stage, list) and
     audit rows.
   - **What was added:** the stage check (`reading_stage`) and three denial codes.
   - **The question:** is anything in the layer's guarantees weakened for the other roles?

## 3. Tests (all passing)

`tests/test_reading_access.py`, 17 tests:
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
- **What reaches the model:**
  - no planted value reaches any request;
  - every request's input is accounted for.

**Also:**
- `tests/test_access_layer.py`: the owner's table gains the two roles at `reading`, and its existing test that the
  access layer reads no file still holds.
- `tests/test_reading_runner.py`: the reading runs with exactly the locked profile and the formula pass's own.
- The spending, job and screen tests run with both roles bound, as the reading process binds them.

**Mutation checks:**
- **Each caught:**
  - the client sends without checking its binding (5 tests fail);
  - a binding still holds after a stop (2);
  - any role may bind (4);
  - the site's client puts the requester's name into the system prompt (2).
- **First equivalent, then caught:** the runner reading with profile v2 instead of v2.1 sends the same requests,
  because the two share their reading instructions and fields. A runner test now fails on it.

**Register:**
- `access_allow_lists` updated, with its earlier wording in the history;
- new entry `reading_access`.

## 4. The rewording of CLAUDE.md rule 2 (decided by the owner on 2026-12-01, to go in with this merge's packet)

Rule 2's Figure Reader paragraph today begins: "sees one figure crop that trusted code cut from the paper, with its
caption." Proposed wording for that sentence:

> The Figure Reader sees one figure crop that trusted code cut from the paper. When it identifies a plot's markers,
> describes a trace's curves or reads a figure by eye, it also sees the first 500 characters of the paper's first
> page (its title and authors), so that a series credited to the paper's own authors is not taken for other work.
> The locator sees whole pages. It is never told the claim, its direction, the plan or other papers' values.

And one sentence added to the access contract (CLAUDE.md, rule 2's first paragraph): "In Stage B a live reading's
roles, the reader and the Figure Reader, are bound by the trusted dispatcher to one reading job (no run) and read only
the job's paper and the locked profile; readings run in their own process, outside the file guard, which analysis runs
keep."
