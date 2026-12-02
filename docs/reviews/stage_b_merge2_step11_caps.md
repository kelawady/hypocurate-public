# Stage B merge 2, step 11: the caps on screen, and Home's upload card

Version 2026-12-02 v1. Branch `stage-b-merge2`. For the owner, and for the second model's review with the merge's
packet. No model was called for this step.

## 1. What changed

**Home's card for uploading** (missed in step 10; the Stage B estimate's Home): below the two examples, one card,
"Read a paper of your own: Upload one PDF and get its labelled records, each with where in the paper it came from.
For now that is spall strength, the only property with a reader profile today." Signed in, "Upload a paper" goes to
the upload card on the spall example's Papers screen; signed out, "Sign in to upload a paper." The two "Start your
own" cards of the mock-up wait for merge 3.

**The caps card** on the spall example's Papers screen (signed in only), "Live readings":
- what a reading costs here: "N finished readings here cost $low to $high; the middle one $x.", from the finished
  readings' model calls (or "No reading has finished here yet."), and "Each reading stops by itself at the per-paper
  limit of $3.00.";
- "N of 3 readings left on this visit (re-reads and uploads count together).";
- "$X of $15.00 left for all live readings." (every reading's calls, ever, unfinished ones at their reservation, as
  the cap counts them);
- "$X of the $50 monthly cap left this month.";
- "The caps' history", folded: each value the web service and the worker recorded, when, and whether it was the
  default or set (the history on the Papers screen, not /assumptions: plan finding 8);
- when a cap is reached: "No new reading can start: <the reason>", every Re-read button shown turned off (with the
  reason as its title), and the upload card's button turned off with the reason. The cap checked first is the
  visit's, then the total, then the month, as when a reading is queued (`live.check_caps`).

The values shown are the web service's; the worker's own are in the history (live step L4 compares them).

## 2. Differences from the plan or the mock-up

| What | Mock-up 2 | Built | Why |
|---|---|---|---|
| The card's name | "Re-reads" | "Live readings" | It counts uploads too |
| The cost line | "About $1.50 and a few minutes per paper" | The range and the middle of finished readings' real costs here, and the per-paper limit | The estimate: "cost from measured costs and the per-paper limit"; no fixed figure |
| What is left | "2 of 3 re-reads left on this visit" | Readings left on this visit, the total left and the month's cap left | Re-reads and uploads share the visit's cap; the plan's "what is left" names the total (L9) |
| "Showing 7 of 30. Show all" | In the mock-up | Not built | All 30 papers are listed, as since merge 1 |

## 3. Tests

New, written first (`tests/test_caps_card.py`, 9 cases; one in `tests/test_uploads.py`): the card's values and
signed in only; the visit's and every reading's calls counted, a new sign-in a new visit; the cost line from finished
readings; each of the three caps reached turns every button off with its reason; with none reached, the buttons are
on; the history from both services; the values as set; Home's card signed in and signed out.

Two of the new tests were corrected before they passed: the test database's settled calls needed their cached-token
count (a database rule), and a reading finishes only with its reading stored; and with the fixture's one paper being
read, its row shows "Re-reading now", so the button test first ends that reading.

**Mutation checks** (each reverted): the Re-read buttons ignoring the cap (3 fail); the visit's readings not counted
(2); unfinished calls not counted in the total (1); the upload button not turned off (3).

**Register:** `reading_caps` restated with the card, `live.cap_state` named, the earlier wording in its history.

## 4. What it touches

`live.py` (`cap_state`), `app.py` (Home's card, the card's data), `home.html`, `project_step.html`, the register.
No safeguard: the caps' enforcement (`check_caps`, the client's reservation) is unchanged; the card only reads.

## 5. Suite

Whole suite: 3656 passed in 53:32. Line 9 (the paid upload) was run against step 10's image between steps 10 and 11;
its report is in the owner's message of 2026-12-02.
