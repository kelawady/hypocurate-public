# Stage B merge 2, step 12: Stage B items 4 and 28, the README and Help wording, the register

Version 2026-12-02 v1. Branch `stage-b-merge2`. For the owner, and for the second model's review with the merge's
packet. No model was called; nothing was spent.

## 1. Item 28: Home on a database that was never migrated

Home and the projects list read the `project` table (migration 0011). On a database without it they failed with 500
(`relation "project" does not exist`). They now answer **503** with one fixed sentence, "The database is not ready: it
has not been brought up to this version of the site.", on a page that reads nothing from the database. Only that
error (PostgreSQL's code 42P01, a missing relation) is turned into the page; any other database error is raised as
before. The 503 is for any missing relation met on that query path; the page does not say which relation or why
(corrected 2026-12-03, the second model's review, paste 3). On Render the normal deploy runs the migration before
serving the new release; it makes local starts honest.

**Not changed:** CI's smoke step, which runs on a database never migrated, still checks `/queries` (`aa1184c`,
owner-approved). Pointing it back at `/` is a workflow change and needs your review; it is not in this step.

Tests (`tests/test_web_not_ready.py`, 6 cases), failing first with the 500 the item describes: Home and the projects
list on a database never migrated and on one at 0010 (signed out, and signed in at 0010); a migrated database is
ready; another database error is not called "not ready". Mutation check: every database error called "not ready"
(1 fails).

## 2. Item 4: the error reason on a failed provider call

Recorded since step 6 (safeguard 1): the call's row keeps the HTTP status, the provider's error type and at most 200
characters of its message, and a reading that ends on the provider's failure keeps those three as its reason
(register `call_error_detail`, applied). Step 12 adds the screen test the plan's live step L6 relies on:
`test_a_reading_the_provider_ended_says_why_on_its_screen` (the Reading screen and its polled state show "The
reading failed." and the provider's reason). It passed at once, as it pins existing behaviour; mutation check: the
screen without the reason (fails).

The analysis runs' agents (the litellm path) do not fill the column; that would be a change to their spending code, a
safeguard, and is not in merge 2's plan.

## 3. The README and Help

**README:**
- Access: live readings have caps of their own, shown on the spall example's Papers screen, and count toward the $50
  a month.
- "Try your own claim": "There is no literature search, and a paper read live (below) is not used by any claim's
  test." (was "no live paper reading").
- A new section, "Live readings: re-read a paper, or read your own": what a re-read and an upload do, where, and that
  in our tests a reading cost $0.59 to $2.87 and took 4 to 17 minutes (step 9's measurements), with the caps in words
  and the worker doing one thing at a time. The cap values are not printed, since you set them at L2.
- Limits: "Live paper reading covers one property (spall strength) with one frozen reader, and a paper read live is
  not used by any claim's test." (was "No live paper reading").

**Help** (`hypocurate/web/glossary.json`, three entries, each with its information button on the Papers screen, as
the Help test requires):
- **Re-read** (the Papers table's Re-read column);
- **Your own paper** (the upload card's heading);
- **Caps on live readings** (the caps card's heading), which also says that a run started during a reading waits for
  it, and that a reading takes from a few minutes to about 20 (the plan: "The Help page says so").

## 4. The register

`reading_caps`: the caps card's history shows the latest 30 values (`live.CAP_HISTORY_SHOWN`, a new display default,
named as a setting). No other entry waits on step 12; the only entry still partly applied is the pilot's
(`pilot_extractor_models`).

## 5. A mistake caught by the suite's register test

Adding the Help entries, I first rewrote `glossary.json` through a JSON library, which changed its layout; a register
entry names a piece of that file's text exactly, and its test failed. The file is back in its own layout, with the
three entries added in the same form (the diff is four lines).

## 6. What it touches

`app.py` (the not-ready answer), `not_ready.html` (new), `project_step.html` (three information buttons),
`glossary.json`, `README.md`, the register; tests `test_web_not_ready.py` (new) and one test in
`test_reading_screens.py`. No safeguard and no workflow.

## 7. Suite

Whole suite: 3663 passed in 54:06.
