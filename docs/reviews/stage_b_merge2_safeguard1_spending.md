# Stage B merge 2, safeguard 1: the spending path of a live reading (stop 3)

Version 2026-12-01 v3, for the second round of the second model's review.
- **Version 2:** the owner's failed-request rule.
- **Version 3:** the reviewer's first-round findings, each answered (section 5), with the changes they led to.

Branch `stage-b-merge2`. For the owner, and for the second model's review. The code goes to the reviewer as text pasted
into the message, not as attached files: `~/hc-work/stage-b/review_safeguard1_paste.md` holds this description
followed by the code. No model was called; nothing was spent.

## 1. What it does, in plain words

A live reading (a re-read of an example's paper, or an upload's reading) sends its model requests through the site's
own client (`hypocurate/reading/client.py`). The steps, for each request:

1. **Count the input.** The provider counts the request's input tokens (not billed); the site adds the output schema's
   bytes, as the frozen Stage A client does.
   - **It is an estimate:** the provider calls the count an estimate.
   - **The framing allowance:** the reservation adds 1,000 tokens to it (`prices.FRAMING_ALLOWANCE_TOKENS`), for the
     provider's own tokens around a request.
   - **What the record shows:** across the 2,407 requests in the Stage A ledger, the provider never billed more input
     than it had counted. It billed between 60 and 969 tokens fewer, so the allowance was never needed.
2. **Reserve the request's largest possible cost.** In one transaction, under PostgreSQL's read-committed isolation
   (the engine sets no other level):
   - **The locks, in order:** the reading job's row is locked, then the site's month-wide lock
     (`spend.MONTH_LOCK_KEY`, which every spender takes before it reads the month's total; the analysis runs'
     `spend.reserve` is in the code section), and only then are the totals read.
   - **The cost:** the counted input plus the framing allowance, at the highest input rate the request can be billed,
     plus the request's whole output limit at the output rate.
     - **Without a cache mark,** the highest input rate is the base rate, exactly as Stage A reserved
       (`reader/ledger.reservation_cost`).
     - **With a cache mark** (the frozen formula pass marks the paper `{"type": "ephemeral"}`, the 5-minute cache),
       the rate is a cache write's, 1.25 times base. A 1-hour mark would be reserved at 2 times base, and an unknown
       lifetime at the highest. A test bills a request with every input token written to the cache and the whole
       output limit used, and the cost stays within the reservation.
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
4. **Finish the call exactly once.** The update trigger (migration 0005's `hc_model_call_update`, which 0012 extends)
   refuses any change to a call that is no longer "started". There are three ways to finish:
   - **succeeded:** with its usage and cost, priced as Stage A priced it (`reader/ledger.request_cost`);
   - **a confirmed error status from the provider before the stream opened** (a bad key, a rate limit, an overload,
     a malformed request): not billed, counted at zero. Its row holds zero tokens, zero cost and the code
     `refused_not_billed`. Stage A's ledger settled such a request the same way, as "unsent".
   - **failed after the stream opened, or with an unknown outcome** (a dropped connection): no usage, counted at its
     largest possible cost (`cost_unknown`). A worker restart leaves the call interrupted, counted the same way.

   **What a failed request leaves behind:**
   - **The error detail:** for an error status, the row also keeps three things (Stage B item 4): the HTTP status,
     the provider's error type, and at most 200 characters of its message, with any quoted text removed.
   - **What the rest of the reading sees:** the site's own error (`ProviderError`), whose words come only from those
     three fields, or for a failure with no status, from the kind of failure. The SDK's exception, whose text could
     echo the request, goes no further.
   - **Two error statuses in a row** end the reading "failed", with the provider's status and error type as the
     reason. The token count counts too, with no call row and nothing counted as spent. A success in between starts
     the count again; a failure with no status neither adds to it nor resets it.

**What is outside this path:**
- **Before a reading is queued,** the web service also refuses a new reading when:
  - the visit has used its re-reads (per visit, by default 3);
  - the total is reached;
  - the month is reached.
- **What does not change:** the Stage A ledger and its $150, and the analysis runs' caps ($2 per run, $50 per month)
  and their counting.
- **A reading's cost** is summed from its `model_call` rows each time it is shown. It is never stored a second time
  (the `reading` table refuses a cost on a live reading, migration 0011).

## 2. Points for the reviewer to answer, one by one

1. **Order and races.** The job's row is locked first, then the month lock, then the totals are read, then the row
   is inserted. The isolation level is read committed.
   - **Every spender:** every one takes the month lock before reading the month's total (the analysis runs'
     `spend.reserve` is in the code section).
   - **The web's queue check:** it takes the month lock too, before it counts the visit's readings and the total.
   - **Queueing reserves no money,** so two readings can queue with little left. Their requests then compete at the
     reservation.
   - **The question:** can two requests both pass a cap on a stale total?
2. **The per-paper limit.**
   - **The rule:** each request is checked against the limit with the calls so far, each counted at its cost or,
     while unfinished, at its largest possible cost. A request that fits exactly is sent; one cent more is refused.
   - **The reservation is an upper bound** for every request the frozen reader sends (section 1, step 2). The record
     agrees: no request of 2,407 cost more than its reservation (largest actual/reserved 0.9947).
   - **The consequence:** a text request reserves about $1.33 and usually costs $0.25 to $0.75, so a limit just above
     a paper's real cost can stop a reading on a reservation.
   - **The rehearsal:** the cost rehearsal (step 9) reports, for each paper, the peak of settled cost plus open
     reservations, including the request being admitted, so the limit can be set from it.
3. **The total.** Every live reading's calls, ever, count toward it, whatever the job's status. It never resets, and
   raising the setting makes more available. "Ever" depends on keeping the accounting rows, which are never deleted.
4. **Unfinished and failed calls.**
   - **Counted at zero:** a confirmed error status from the provider before the stream opened. In this SDK (anthropic
     2.14.0), entering the stream sends the request (`MessageStreamManager.__enter__`), so an HTTP error status is
     raised there and `opened` stays false. An error event after the stream opened is raised from inside it, so
     `opened` is true and the call counts in full.
   - **Counted at its largest possible cost:** anything after the stream opened, and any failure with no status. A
     stranded "started" row counts in full until it is closed, and after.
   - **How the analysis runs differ:** they count every failed call at its largest possible cost (register
     `request_failure_policy`). The month therefore counts a refused request two ways: a run's at its largest cost,
     a reading's at zero.
   - **Why that is acceptable:**
     - it only overstates the month;
     - the readings' total never resets;
     - aligning the runs is Stage B list item 30, a later safeguard change.
5. **A refusal swallowed by frozen code.**
   - **The problem:** version 2's figure pass records any error inside a figure as a failed figure and goes on, except
     one whose class is named BudgetExceeded.
   - **The fix, in two places:** the site's client keeps a refusal that ends a reading (a cap, a stop, repeated
     provider errors), and refuses every later request at once. The runner raises it again after each figure. The
     reading process raises it again after the reading returns, before anything is stored, which catches a refusal
     swallowed anywhere, the figure locator included.
   - **The code to check:** the frozen figure pass's catch and the locator are in the code section.
6. **Stop.**
   - **How it acts:** "Stop this reading" records the request on the job. The client checks it before each request,
     the reservation checks it under the job's row lock, and the database refuses a new call once it is asked.
   - **The boundary is the reservation's commit:** a request already reserved may still be sent, and is counted.
7. **The same request.**
   - **What the parity test compares:** the token-count call and the stream call that the frozen client and the
     site's client make for the same request, argument by argument.
   - **The arguments it covers:** model, system, messages, output limit and output schema, with tools present or
     absent, thinking present or absent, and the output schema absent.
   - **The code to check:** the frozen client's `send` is in the code section.
8. **The error detail, provider text, and repeated errors.**
   - **What is stored:** the HTTP status (a number) and the error type (text), as the database now requires, and the
     message with quoted text removed, at most 200 characters.
   - **Nowhere else:**
     - the job's error is built from those fields only;
     - any other error is stored with quoted text and numbers replaced;
     - events carry fixed fields;
     - neither the frozen reader nor the site's reading code prints or logs an exception's text.
   - **A stated limit:** I cannot show a case where this provider echoes request content without quotes, and I have no
     sample of its error texts that does. If it did, the unquoted part would be kept, within 200 characters.
   - **Repeated errors:** two error statuses in a row end the reading, the token count included, in the text stage
     and in the figure stage.
9. **The caps' settings.**
   - **Where they live:** Render settings, read at each service's start. These defaults are used until they are set.
   - **A bad setting stops the service:** in the web service, `create_app` checks the settings before anything else,
     so loading the entry point `hypocurate.web.main` (as uvicorn does) fails with the setting's name, and a test does
     exactly that. The record of values no longer catches a bad setting.
   - **The record:** each service records a value when it changed, once at its start, never when a page is built.
     Two instances starting at once could record the same change twice. That affects the history only, not spending.
   - **The per-visit cap:** a courtesy limit tied to a sign-in; the total is the real bound.
10. **What stays outside the database's own rules.**
    - **In code:** the caps (as for the analysis runs).
    - **In the database:**
      - a reading's call needs a running job with no stop asked, and a reader role;
      - a call is finished exactly once;
      - a finish may not change what was recorded before the request, now including its reading job;
      - the error detail's exact shape and types.
    - **The code to check:** the update trigger is in the code section.

## 3. Tests (all passing)

`tests/test_reading_spending.py`, 50 tests:
- **Recording:**
  - each request is recorded before it is sent, and finished once with its cost;
  - each purpose under its role;
  - the parity with the frozen client, for the count and the stream, with each optional argument present or absent.
- **The limits:**
  - the per-paper limit's exact boundary;
  - unfinished calls at their largest cost;
  - the total across readings;
  - the month counting readings;
  - a stop before the reservation.
- **The reservation as an upper bound:**
  - a cache-marked request reserved at 1.25 times base (no lifetime, or "5m") and 2 times base ("1h");
  - an unmarked one as before;
  - the worst case (every input token written to the cache, the whole output used) within its reservation.
- **Failures:**
  - a refusal before any answer leaves the per-paper, total and month figures unchanged (401, 429, 529, 400);
  - anything possibly billed counted in full;
  - the error detail's fields, a planted prompt string kept out, the 200-character cut;
  - two in a row end the reading, and a success resets the count;
  - a connection failure neither adds nor resets.
- **Through the reading process:**
  - a planted prompt string in a provider's message reaches neither `model_call`, `reading_job.error` nor any event;
  - a failure with no status keeps only its kind;
  - another error is stored scrubbed;
  - a refused token count ends the text stage with no call row;
  - refused counts in the figure stage end the reading after the second;
  - a cap refusal the locator swallows still stops the reading, with nothing stored.
- **Jobs and calls:**
  - a heartbeat refreshed between the stale selection and the ending keeps the job running;
  - a late finish on a call already closed is refused, and the call stays at its largest cost.
- **The caps:**
  - defaults, bad settings, the record and its timing, the per-visit cap, the total at queueing;
  - the real web entry point refusing to start on a bad setting;
  - the record never swallowing a bad setting.

`tests/test_migrations_step0012.py` adds:
- the error detail's status must be a number and its type text;
- a finish never moves a call to another reading job;
- the copy of 0005's update trigger equals 0005's own.

**Mutation checks, each caught.** Earlier rounds:
- the per-paper check (3);
- unfinished calls at nothing (1);
- the total check (1);
- the month check (1);
- the scrubbing (1);
- refused requests at full cost (8);
- no reset after a success (1);
- no ending after two refusals (2).

Round 1:
- the SDK's error raised again (1);
- an error stored without scrubbing (1);
- the token count outside the handling (3);
- no staleness check under the lock (1);
- no refusal raised after the reading (1);
- no type checks on the error detail (3);
- the cache rate ignored (4).

**Register:** `reading_spending_path`, `reading_jobs`, `call_error_detail` and `reading_caps` updated, with their
earlier wording in their history.

## 4. The amendment to CLAUDE.md rule 12 (approved by the owner on 2026-12-01)

Rule 12 today ends with the Stage A ledger, "not in `model_call` and not counted by the site's $50 monthly cap until
Stage B joins the two. The site's caps and spending code are unchanged." The addition, as approved, with its failed
request sentence in the wording settled in round 1:

> **Stage B, live readings (owner, 2026-11-30):** a live reading's requests (re-reads and uploads, made by the site's
> client in `hypocurate/reading/`) are recorded in `model_call`, one row per request, written before it is sent with
> its largest possible cost, with the role reader or figure_reader and its reading job. Before each request code
> refuses it if it would pass the reading's per-paper limit, the total for all live readings, or the site's $50 monthly
> cap; a refusal sends nothing and ends the reading. The three caps on readings (per paper, per visit, total; $3, 3,
> $15 to start) are Render settings, recorded by the site when they change. A request the provider refused with a
> confirmed error status before the stream opened counts at zero; one that failed after the stream opened, or whose
> outcome is unknown, counts at its largest possible cost. The per-visit cap is a courtesy limit tied to a sign-in; the
> total is the real bound. The Stage A ledger is not used by the site.

## 5. Round 1: the reviewer's findings, and what changed (owner's sorting, 2026-12-01)

| Item | Finding | What changed |
|---|---|---|
| A (point 8) | Provider text could reach `reading_job.error` through `str(e)` | The client raises the site's own error, built from the scrubbed fields; any other error is stored scrubbed; the sweep found no other place |
| B (point 8) | A status error from the token count bypassed the two-in-a-row rule | The count is handled like the request: it counts toward the rule, with no call row; a failure with no status neither adds nor resets |
| C (finding 1) | A stale reclaim could end a job whose heartbeat was refreshed meanwhile | Staleness is checked again under the job's row lock |
| D (point 10) | Finish exactly once unproven | The existing trigger already refuses a second terminal change (test added). It did not forbid moving a call to another reading job; 0012 now does |
| E (point 2) | The reservation might not bound a cache write | A cache-marked request is reserved at the cache-write rate; the ledger's numbers are stated |
| F (point 5) | A refusal swallowed outside the figure loop | The reading process raises a kept refusal before storing |
| G (finding 2) | The database accepted a non-numeric status or a non-text type | The check requires both |
| H to N | Wording and evidence | Sections 1 and 2 above |
