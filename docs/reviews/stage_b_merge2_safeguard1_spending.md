# Stage B merge 2, safeguard 1: the spending path of a live reading (stop 3)

Version 2026-12-01 v1. Branch `stage-b-merge2`. For the owner, and for the second model's review. The code goes to the
reviewer as text pasted into the message, not as attached files (`~/hc-work/stage-b/review_safeguard1_paste.md`
holds this description followed by the code). No model was called; nothing was spent.

## 1. What it does, in plain words

A live reading (a re-read of an example's paper, or an upload's reading) sends its model requests through the site's
own client (`hypocurate/reading/client.py`). The steps, for each request:

1. **Count the input.** The request's input tokens are counted exactly by the provider (not billed), plus the output
   schema's bytes, as the frozen Stage A client does.
2. **Reserve the request's largest possible cost.** In one transaction:
   - **The locks, in order:** the reading job's row is locked, then the site's month-wide lock
     (`spend.MONTH_LOCK_KEY`, the same lock the analysis runs use), and only then are the totals read.
   - **The cost:** the counted input plus the request's output limit, priced as Stage A reserved them
     (`reader/ledger.reservation_cost`).
   - **The refusal:** the request is refused if the job's calls so far plus this one would pass:
     - the job's per-paper limit, stored on the job when it was queued;
     - the total for all live readings, ever;
     - the site's monthly cap ($50), which now counts readings too.

     Each call counts at its cost, or at its largest possible cost while unfinished.
   - **A refused request:** nothing is sent. The refusal is written to `audit_log` in the same transaction, and the
     reading ends "stopped" with the cap's name.
   - **An accepted request:** the call is recorded in `model_call` as started, with its role (`reader` or
     `figure_reader`) and its job. Migration 0012 refuses that row unless the job is running and no stop was asked.
3. **Send it**, streamed, outside any transaction, with the SDK's own retries off.
4. **Finish the call exactly once:**
   - **succeeded:** with its usage and cost, priced as Stage A priced it (`reader/ledger.request_cost`);
   - **failed:** with no usage, counted at its largest possible cost. When the provider answered with an error
     status, the row keeps three things (Stage B item 4): the HTTP status, the provider's error type, and at most 200
     characters of its message, with any quoted text removed.

**What is outside this path:**
- **Before a reading is queued,** the web service also refuses a new reading when:
  - the visit has used its re-reads (per visit, by default 3);
  - the total is reached;
  - the month is reached.
- **What does not change:** the Stage A ledger and its $150, and the analysis runs' caps ($2 per run, $50 per month).
- **A reading's cost** is summed from its `model_call` rows each time it is shown. It is never stored a second time
  (the `reading` table refuses a cost on a live reading, migration 0011).

## 2. Points for the reviewer to answer, one by one

1. **Order and races.**
   - **The order:** the job's row is locked first, then the month lock, then the totals are read, then the row is
     inserted. Can two requests of one reading, or of two readings at once, both pass a cap on a stale total?
   - **The web's queue check:** it takes the month lock too, before it counts the visit's readings and the total.
2. **The per-paper limit.**
   - **The rule:** each request is checked against the limit with the calls so far, each counted at its cost or, while
     unfinished, at its largest possible cost.
   - **The exact boundary:** a request that fits exactly is sent; one cent more is refused.
   - **The consequence:** a text request reserves about $1.33 (128,000 output tokens at the Sonnet price) and usually
     costs $0.25 to $0.75, so a limit just above a paper's real cost can stop a reading on a reservation. The cost
     rehearsal (step 9) reports, for each paper, the highest amount reserved at any moment, so the limit can be set
     from it.
3. **The total.** Every live reading's calls, ever, count toward it. It never resets; raising the setting makes more
   available. Is "ever" the right reading of the owner's "total ($15)"? The owner confirmed it on 2026-11-30.
4. **Unfinished calls.**
   - **On a restart:** when the worker restarts mid-request, the next worker ends the reading "failed: the worker
     restarted" and closes its open call as interrupted, counted at its largest possible cost (`jobs.reclaim_stale`).
   - **The question:** can a call stay "started" in a way that undercounts?
5. **A refusal swallowed by frozen code.**
   - **The problem:** version 2's figure pass (frozen, not changed) records any error inside a figure as a failed
     figure and goes on, except one whose class is named BudgetExceeded. A cap refusal or a stop raised there would be
     swallowed, and the reading would go on to "finished".
   - **The fix:** the site's client keeps its refusal (`refusal`), and the site's runner raises it again after each
     figure (`reading/runner.py`). Later requests would also be refused at once, since the kept refusal is raised
     before any new reservation.
   - **The question:** is there any other place in the frozen path that could swallow it? The search found one other
     broad catch on the site's path, none in the text reading or the formula pass.
6. **Stop.**
   - **How it acts:** "Stop this reading" records the request on the job. The client checks it before each request,
     the reservation checks it under the job's row lock, and the database refuses a new call once it is asked.
   - **A request already sent:** it finishes and is counted.
7. **The same request.** The site's client sends exactly what the frozen client sends: the same SDK arguments, the
   same token counting. A test compares the two on the same request.
8. **The error detail.**
   - **What is stored:** the HTTP status and the error type as given, and the message with quoted text removed, at
     most 200 characters.
   - **The question:** is quoted-text removal enough to keep request content out, if a provider echoes part of the
     request in its message?
   - **The test:** a planted prompt string in a provider's message never reaches the database.
9. **The caps' settings.**
   - **Where they live:** Render settings, read at each service's start. These defaults are used until the owner sets
     them.
   - **A bad setting:** one that is not a number above zero (a whole number for per visit) stops the service starting,
     rather than running uncapped.
   - **The record:** each service records a value when it changed (`cap_value_seen`), once at its start: the worker
     when it starts, the web service in `web/main.py`. Never when a page is built or read, because merge 1's rule is
     that an open page writes nothing. The first version recorded it while building the app, and the suite caught it.
   - **The per-visit cap:** it is tied to a sign-in, so signing in again starts a new visit. It is a courtesy limit;
     the total is the real bound.
10. **What stays outside the database's own rules.** The caps are enforced in code (as the analysis runs' caps are).
    The database enforces that a reading's call needs a running job with no stop asked, the reader roles, and the
    error detail's shape. Is that division sound?

## 3. Tests (all passing)

`tests/test_reading_spending.py`, 20 tests:
- **Recording:**
  - each request is recorded before it is sent (seen from inside the request), and finished once with its cost;
  - each purpose is recorded under its role;
  - the site sends the frozen client's exact request.
- **The per-paper limit:**
  - it lets a request that fits exactly through, and refuses one cent more (nothing sent, an audit row, a refusal
    event);
  - an unfinished call counts at its largest possible cost.
- **The total and the month:**
  - the total refuses across readings, and lets an exact fit through;
  - the month counts readings.
- **Stop:** a stop asked before the reservation sends nothing.
- **Failures:**
  - an error status keeps its three fields, with a planted prompt string kept out;
  - the message is cut at 200 characters;
  - an error after the answer began counts in full, with no detail.
- **A reading at its limit:** it stops "per paper limit", with nothing sent after the refusal and nothing stored.
- **The caps:**
  - their defaults, and an unusable setting refused;
  - each service records a value once, and again when it changes;
  - the web service records its values at its start, not when a page is built;
  - an unusable setting stops the web service starting;
  - a visit's re-reads are capped when queued, and a restart doesn't count;
  - nothing is queued once the total is reached.

**Also, from earlier steps:**
- `tests/test_reading_jobs.py`: a stop asked during the figures ends the reading "stopped"; a stale job's open call
  becomes interrupted.
- `tests/test_reading_runner.py`: a refusal swallowed inside the figure pass still ends the reading.
- `tests/test_migrations_step0012.py`: the database's rules for a reading's call.

**Mutation checks, each caught:**
- the per-paper check removed (3 tests fail);
- unfinished calls counted at nothing (1);
- the total check removed (1);
- the month check removed (1);
- the message's scrubbing removed (1).

**Register:**
- new entries `reading_caps` and `reading_spending_path`;
- `reading_call_rule` and `call_error_detail` now fully applied.

## 4. Draft amendment to CLAUDE.md rule 12 (for the owner's approval)

Rule 12 today ends with the Stage A ledger, "not in `model_call` and not counted by the site's $50 monthly cap until
Stage B joins the two. The site's caps and spending code are unchanged." Proposed addition:

> **Stage B, live readings (owner, 2026-11-30):** a live reading's requests (re-reads and uploads, made by the site's
> client in `hypocurate/reading/`) are recorded in `model_call`, one row per request, written before it is sent with
> its largest possible cost, with the role reader or figure_reader and its reading job. Before each request code
> refuses it if it would pass the reading's per-paper limit, the total for all live readings, or the site's $50 monthly
> cap; a refusal sends nothing and ends the reading. The three caps on readings (per paper, per visit, total; $3, 3,
> $15 to start) are Render settings, recorded by the site when they change. The Stage A ledger is not used by the site.
