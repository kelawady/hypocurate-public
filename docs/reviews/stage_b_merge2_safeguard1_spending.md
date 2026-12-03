# Stage B merge 2, safeguard 1: the spending path of a live reading (stop 3)

Version 2026-12-02 v6. Version 4 went to the third round of the second model's review.
- **Version 2:** the owner's failed-request rule.
- **Version 3:** the reviewer's first-round findings, each answered (section 5), with the changes they led to.
- **Version 4:** the reviewer's second-round findings (section 6): the zero-cost test narrowed, the promise about the
  provider's message removed, and two wording changes.
- **Version 5:** approved by the second model at round 3 on commit 2deb9f1, with two follow-ups (section 7), folded
  into the next commit with no further review round.
- **Version 6 (2026-12-02):** the owner's cap-refusal wording (option A, section 7): a refusal reserves and streams
  nothing, the token count for it having possibly reached the provider, unbilled. Wording only.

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
     - **Only 5-minute cache marks are supported** (round 2). Settlement prices every cache write at the 5-minute
       rate, because the provider's usage reaches the price table as one total of cache-written tokens. The frozen
       reader uses only 5-minute marks, and a test checks every request of a real reading on the site's path for any
       other kind. 1-hour settlement is not built.
   - **The refusal:** the request is refused if the job's calls so far plus this one would pass:
     - the job's per-paper limit, stored on the job when it was queued;
     - the total for all live readings, ever;
     - the site's monthly cap ($50), which now counts readings too.

     Each call counts at its cost, or at its reserved amount while unfinished.
   - **A refused request:** a refusal reserves and streams nothing; the authorized token-count request may already
     have reached the provider (the token count is not billed). The refusal is written to `audit_log` in the same
     transaction, and the reading ends "stopped" with the cap's name.
   - **An accepted request:** the call is recorded in `model_call` as started, with its role (`reader` or
     `figure_reader`) and its job. Migration 0012 refuses that row unless the job is running and no stop was asked.
3. **Send it**, streamed, outside any transaction, with the SDK's own retries off.
4. **Finish the call exactly once.** The update trigger (migration 0005's `hc_model_call_update`, which 0012 extends)
   refuses any change to a call that is no longer "started". There are three ways to finish:
   - **succeeded:** with its usage and cost, priced as Stage A priced it (`reader/ledger.request_cost`);
   - **a refusal from the provider before the stream opened** (a bad key, a rate limit, an overload, a malformed
     request): not billed, counted at zero. A refusal is only the SDK's own HTTP status error
     (`anthropic.APIStatusError`) with a status of 400 or above (`provider_refused`, round 2). Any other exception
     keeps its reservation, whatever status it carries. Its row holds zero tokens, zero cost and the code
     `refused_not_billed`. Stage A's ledger settled such a request the same way, as "unsent".
   - **failed after the stream opened, or with an unknown outcome** (a dropped connection): no usage, counted at its
     reserved amount (`cost_unknown`). A worker restart leaves the call interrupted, counted the same way.

   **What a failed request leaves behind:**
   - **The error detail:** for a refusal, the row also keeps three things (Stage B item 4): the HTTP status, the
     error type as the provider gave it (at most 80 characters), and the provider's message, at most 200 characters,
     with quoted text removed. The message is kept because it says why a request failed (owner, round 2). An unquoted
     echo of request content could remain in it.
   - **What the rest of the reading sees:** the site's own error (`ProviderError`), whose words come only from those
     three fields, or for any other failure, from the kind of failure. The SDK's exception and its own text go no
     further.
   - **Two refusals in a row** end the reading "failed", with the provider's status and error type as the reason.
     The token count counts too, under the same test, with no call row and nothing counted as spent. A success in
     between starts the count again; any other failure neither adds to it nor resets it.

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
     while unfinished, at its reserved amount. A request that fits exactly is sent; one cent more is refused.
   - **What the record shows** (round 2): no request exceeded its reservation in the 2,407-request Stage A ledger;
     live reservations include a 1,000-token allowance and the applicable cache-write premium. The largest
     actual/reserved ratio was 0.9947. The input count is the provider's estimate, so this is an observation, not a
     guarantee.
   - **If a request ever cost more than its reservation** (wording settled in round 3): when final usage is
     available, the site records actual cost and subsequent reservations include it. When usage is unavailable, the
     site continues to count the reservation. Any actual charge above that amount remains unobserved. The overshoot can only come from input billed beyond the count plus
     1,000 tokens, priced at the input rate: at most $0.005 for each 1,000 such tokens at today's prices for the
     reader's models (Opus 5.5 at $4 per million input tokens, times 1.25 for a cache write). Output cannot overshoot,
     because the reservation holds the whole output limit. A reading sends one request at a time, so for overruns that
     settle with usage a cap can be passed by at most one such overshoot for each reading running at that moment. In the ledger the provider billed
     between 60 and 969 tokens fewer than it counted; an overshoot of even $0.01 would need the count to fall short
     by 3,000 tokens.
   - **The consequence:** a text request reserves about $1.33 and usually costs $0.25 to $0.75, so a limit just above
     a paper's real cost can stop a reading on a reservation.
   - **The rehearsal:** the cost rehearsal (step 9) reports, for each paper, the peak of settled cost plus open
     reservations, including the request being admitted, so the limit can be set from it.
3. **The total.** Every live reading's calls, ever, count toward it, whatever the job's status. It never resets, and
   raising the setting makes more available. "Ever" depends on keeping the accounting rows, which are never deleted.
4. **Unfinished and failed calls.**
   - **Counted at zero:** a refusal before the stream opened, which means only the SDK's own HTTP status error
     (`anthropic.APIStatusError`) with a status of 400 or above (round 2). In this SDK (anthropic 2.14.0), entering
     the stream sends the request (`MessageStreamManager.__enter__`), so an HTTP error status is raised there and
     `opened` stays false. An error event after the stream opened is raised from inside it, so `opened` is true and
     the call counts in full.
   - **Counted at its reserved amount:** anything after the stream opened, and any other exception, whatever
     status it carries (an exception that carries status 200, or one of another class that carries 500). A stranded
     "started" row counts in full until it is closed, and after.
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
   - **What is stored:** the HTTP status (a number) and the error type as the provider gave it (text, at most 80
     characters), as the database now requires, and the provider's message, at most 200 characters, with quoted text
     removed.
   - **The owner's decision (round 2):** the message is kept, because it is what says why a request failed. An
     unquoted echo of request content could remain in it. No claim is made that request content is never stored.
   - **Where it goes:**
     - the call's row (`model_call.error_detail`);
     - the job's error, which is built from those three fields only;
     - nowhere else: any other error is stored with quoted text and numbers replaced; events carry fixed fields; and
       neither the frozen reader nor the site's reading code prints or logs an exception's text.
   - **The tests:** a marker inside quotes is removed; a marker without quotes is kept within the limit, and the test
     asserts only the three fields, the limit and the job's error built from them.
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

`tests/test_reading_spending.py`, 55 tests:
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
- **The reservation:**
  - a cache-marked request reserved at 1.25 times base (no lifetime, or "5m") and 2 times base ("1h");
  - an unmarked one as before;
  - the worst case (every input token written to the cache, the whole output used) within its reservation;
  - no request of a real reading on the site's path carries a cache mark other than the 5-minute kind (round 2).
- **Failures:**
  - a refusal before any answer leaves the per-paper, total and month figures unchanged (401, 429, 529, 400);
  - anything possibly billed counted in full;
  - the error detail's fields, a planted prompt string in quotes kept out, the 200-character cut;
  - an unquoted planted string kept within the limit, in the three fields only (round 2);
  - only the SDK's own status error of 400 or above, before the stream opened, counted at zero; a status 200 and
    another class carrying 500 counted in full, and neither counts toward two in a row at the token count (round 2);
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

Round 2:
- any exception counted at zero if it carries a status, not only the SDK's own (2);
- a status below 400 counted at zero (2);
- a 1-hour cache mark added to the site's requests (2);
- the message not cut to 200 characters (2).

**Register:** `reading_spending_path`, `reading_jobs`, `call_error_detail` and `reading_caps` updated, with their
earlier wording in their history.

## 4. The amendment to CLAUDE.md rule 12 (approved by the owner on 2026-12-01)

Rule 12 today ends with the Stage A ledger, "not in `model_call` and not counted by the site's $50 monthly cap until
Stage B joins the two. The site's caps and spending code are unchanged." The addition, as approved. Its failed-request
sentence was settled in round 1 and reworded by the owner on 2026-12-01 after round 3 (option A): it now names the
one kind of refusal that counts at zero, and says "reserved amount". The earlier sentence read: "A request the
provider refused with a confirmed error status before the stream opened counts at zero; one that failed after the
stream opened, or whose outcome is unknown, counts at its largest possible cost." Its refusal sentence was reworded by
the owner on 2026-12-02 (option A), because the token count for a refused request has already been made; the earlier
words were: "a refusal sends nothing and ends the reading."

> **Stage B, live readings (owner, 2026-11-30):** a live reading's requests (re-reads and uploads, made by the site's
> client in `hypocurate/reading/`) are recorded in `model_call`, one row per request, written before it is sent with
> its largest possible cost, with the role reader or figure_reader and its reading job. Before each request code
> refuses it if it would pass the reading's per-paper limit, the total for all live readings, or the site's $50 monthly
> cap; a refusal reserves and streams nothing; the authorized token-count request may already have reached the
> provider (the token count is not billed). A refusal ends the reading. The three caps on readings (per paper, per visit, total; $3, 3,
> $15 to start) are Render settings, recorded by the site when they change. A request the provider refused
> before the stream opened, which means only the Anthropic SDK's own HTTP status error with a status of 400 or above,
> counts at zero; any other failed request, including one whose outcome is unknown, counts at its reserved amount. The
> per-visit cap is a courtesy limit tied to a sign-in; the total is the real bound. The Stage A ledger is not used by the site.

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

## 6. Round 2: the reviewer's remaining findings, and what changed (owner, 2026-12-01)

| Item | Finding | What changed |
|---|---|---|
| 1 (point 4) | The zero-cost branch accepted any exception carrying a status code | Zero only for the SDK's own HTTP status error (`anthropic.APIStatusError`) with a status of 400 or above, before the stream opened (`provider_refused`). Anything else keeps its reservation, counted at its reserved amount. The token count's two-in-a-row counting uses the same test. The old finish codes for that branch could no longer occur and were removed: every other failure is `cost_unknown` |
| 2 (item A, point 8) | The description promised that no request content is stored, but the message keeps unquoted text | The owner keeps the message as stored (at most 200 characters, quoted text removed) in the call's row and the job's error, because it says why a request failed. The promise is removed from the code's comments, this description and the register: an unquoted echo of request content could remain |
| 3a (point 2) | "Upper bound for every request" is an observation, not a guarantee | Point 2 restates the record as observed, and says what happens if a request ever costs more than its reservation and how large that could be |
| 3b (additional finding) | Settlement prices every cache write at the 5-minute rate | Only 5-minute cache marks are supported; the frozen reader uses only those, now tested on a real reading's requests. 1-hour settlement is not built |

## 7. Round 3: approved, with two follow-ups (owner, 2026-12-01)

The second model approved safeguard 1 for the frozen reader at round 3, on commit 2deb9f1, confirming items 1, 2 and
3b. Its two follow-ups change no spending logic and were folded into the next commit, with no separate review round:

| Follow-up | What changed |
|---|---|
| 1. Test | The unquoted-marker test pinned the kept message only by a prefix check, which an empty message also passes. It now asserts that the kept message equals the first 200 characters of the provider's message. Mutation check: a client that keeps an empty message now fails it (the old check passed it) |
| 2. Wording | Point 2 now says: "When final usage is available, the site records actual cost and subsequent reservations include it. When usage is unavailable, the site continues to count the reservation. Any actual charge above that amount remains unobserved." The "at most one overshoot per running reading" sentence is limited to overruns that settle with usage. Where "largest possible cost" described a call whose outcome is unknown, it now says "reserved amount", here, in the register (`reading_spending_path`, `reading_caps`) and in the code's comments. The rule 12 amendment's failed-request sentence in section 4 was reworded by the owner (option A, 2026-12-01) |
| Owner, after round 3 | Item 4 of `docs/sprint2/post_pilot_list.md` (2026-10-23) promised a test that a planted prompt string never appears in a failed call's row. The October sentence is kept, with a dated note: the test covers a string inside quotes; an unquoted echo can remain, kept within 200 characters with only the three fields stored (option A, 2026-12-01) |
| Owner, 2026-12-02 | A cap refusal was said to send nothing, but the request's token count has already been made by then (the same point the reviewer raised for a stop in safeguard 2, item J). Section 2, the rule 12 amendment in section 4 (the earlier words kept beside it), the register (`reading_spending_path`, with its history) and the client's comment now say: "a refusal reserves and streams nothing; the authorized token-count request may already have reached the provider (the token count is not billed)" (option A). Wording only |
