# Stage A: amendments to CLAUDE.md (drafts of 2026-11-27; approved by the owner the same day with three edits)

For the owner and a second-model review (ChatGPT); the review is advice. Each draft gives the current text, the new
text and the reason. The approved wording, with the owner's edits, is now in CLAUDE.md.

**The owner's three edits (2026-11-27):**
1. Rule 6: after "each variable after its profile's transformation", add "chosen from the fixed list: identity,
   log10, inverse square root".
2. Rule 2, Reader: a quote is required for stated values and for every formula input. A figure value carries its
   figure identifier and the measurement record instead of a quote. The code follows the same rule, so figure values
   are not rejected for lacking a quote.
3. Rule 2, Figure Reader: code's measurement stays the primary method, but the Figure Reader may also give its own
   reading in two labelled roles. As a cross-check, a large disagreement with code's measurement flags the value. As a
   fallback, when measurement fails or the overlay is vetoed, its reading is kept under the separate tag "figure, by
   eye", ranked below measured figure values and reported separately in scoring. It is never merged with measured
   values. A11 reports what the fallback adds.

Rules 12 and 14 were approved as drafted.

## Rule 6: the supported models

**Current.** "One supported model in sprint 1. Yield strength = baseline per alloy + k × (grain size in µm)^-1/2;
ordinary least squares with alloy intercepts; cluster-robust standard errors grouped by paper with the small-sample
correction, counting informative papers only (papers whose records help estimate the slope); one-sided test of k > 0
at 0.05 against a t distribution with (informative papers − 1) degrees of freedom; only alloys with at least 2
distinct grain sizes. Do not add models."

**Draft.** "**One model form, set per property by its profile.** Outcome = baseline per material + k × predictor,
each variable after its profile's transformation. The fit is ordinary least squares with material intercepts. The
standard errors are cluster-robust, grouped by paper, with the small-sample correction, counting informative papers
only (papers whose records help estimate the slope). The test is one-sided in the profile's direction, at its alpha,
against a t distribution with (informative papers − 1) degrees of freedom. Only materials with at least the profile's
minimum number of distinct predictor values are used. Two profiles are approved:

- (a) grain size: yield strength against (grain size in µm)^-1/2, one baseline per alloy, k > 0 at 0.05, at least 2
  distinct grain sizes;
- (b) spall strength: log₁₀ spall strength against log₁₀ strain rate, one baseline per material, k > 0 at 0.05, at
  least 2 distinct strain rates.

A new profile of this form needs the owner's approval. Do not add other model forms."

**Reason.** The final phase tests a second property with the same model form (brief v3 §3), and properties are now
defined by profiles (owner, 2026-11-27). Using log₁₀ for both variables gives the same k as natural logarithms.

## Rule 2: two new roles (Stage A, offline)

**Add to the role list.**

- "**Reader** (Stage A, offline; `hypocurate/reader/`): extraction from one paper only. It receives the paper and the
  profile's field definitions and reading instructions. It is never told the claim, its direction, the plan or any
  other paper's values. It reports every candidate value with its source tag (stated, calculated or figure), its
  location and an exact quote. It has no say over inclusion or over which candidate is used: code applies the
  profile's source priority."
- "**Figure Reader** (Stage A, offline): sees one figure crop that trusted code cut from the paper, with its caption.
  It reads what code is bad at: axis labels, tick values, exponents and multipliers, the legend, which curves exist
  and a starting point on each. It never supplies a data value: code measures the pixels. When it inspects an
  overlay of code's measurement, its verdict can only veto a reading, never add or change one."

**Reason.** The final phase replaces the four-role design for extraction with one reader and its tools (brief v3
package 4; owner, 2026-11-27: the agent reports every candidate, code applies the priority, the overlay check can only
veto). In Stage A these roles run outside the app, and the access layer is not changed (owner: Stage B).

## Rule 12: the Stage A ledger

**Current.** "Every model call is recorded with tokens and actual cost (`model_call`). Spending caps: $2 per run, $50
per month."

**Add.** "**Stage A reader (offline).** The model calls made by `hypocurate/reader/` are recorded in their own
append-only ledger (`~/hc-work/spall/ledger.jsonl`, outside the repository). There is one line per request with the
model, the purpose, the paper, the profile, the tokens and the cost from `prices.py`, and each line carries the hash
of the line before it. Before every request the ledger reserves the request's maximum cost against a hard budget of
**$150 for the whole of Stage A** (`hypocurate.reader.ledger.BUDGET_USD`). A request whose reservation would take the
total past the budget is not sent. The total counts the cost of finished requests and the reservations of unfinished
ones. These calls are not in `model_call` and are not counted by the site's $50 monthly cap until Stage B joins the
two (owner, 2026-11-27). The site's caps and spending code are unchanged."

**Reason.** Stage A is self-contained and does not change the live app's spending code (owner, 2026-11-27).

## Rule 14 and the threat model: the reader's tools (a clarification, for the same approval)

**Add to rule 14.** "In the final phase the reader may call two fixed tools that trusted code runs: a calculator of
**named formulas** (a fixed library in code; no expression the model writes is ever evaluated) and the figure tool.
The model's arguments are field names, numbers with their quoted locations, and figure or page identifiers. They are
never a path, SQL or code. Each request in a tool conversation is recorded as its own ledger line in Stage A, and as
its own `model_call` row in Stage B."

**Reason.** The tool loop is approved in principle (owner, 2026-11-27). The current wording forbids tools that run
SQL, open files or execute code. These two tools do none of that on the model's behalf, but the threat model says
agents "return text only", so the change should be stated, not inferred.
