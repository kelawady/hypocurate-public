# HypoCurate — instructions for Claude Code

Version: 2026-10-04 v1. Owner: Khalid El-Awady.

## What this is

HypoCurate takes a scientific hypothesis in words (first domain: grain-size strengthening in metal alloys), searches registered data sources, and ends in one of three outcomes stated for the sources searched: **sufficient** (a test and a verdict), **partly sufficient** (no verdict on the original question; a narrower question is a separate linked record), or **insufficient** (a gap report, never a forced verdict).

The full specification is `docs/PRD_sprint1.md`. Read the relevant section before you write code. If this file and the PRD disagree, stop and ask.

## How we work

1. **One build step at a time.** The build order is PRD Section 15. Do not start a step until the owner says so. Do not build ahead.
2. **Plan first.** For each step, propose a plan and wait for approval before changing files.
3. **Tests are the gate.** Every step adds tests to the regression suite. A step is finished only when the whole suite passes. Never weaken, skip or delete a test to make it pass; never widen a tolerance. If a test seems wrong, stop and ask.
4. **End of each step:** write a short summary in `docs/reviews/` (what was built, which tests were added, what is open) so a second model (ChatGPT) can review it. Its review is advice; the tests decide.
5. **Any change to a safeguard** (access layer, checkpoints, validity checks, eligibility rules) needs the owner's approval and a second-model review, even if small.
6. **Ask one question at a time**, in plain English, with options and a recommendation.
7. **Deferred ideas go in the backlog** (PRD Section 18). Do not build them.
8. Small commits with clear messages. Never commit to `main` anything that fails the suite.
9. **Any change to `.github/workflows/` needs the owner's explicit review**, even if the workflow tests pass. A workflow test cannot stop its own job from being skipped (for example by a job-level condition), and Render counts a skipped check as passed.
10. **A change to `render.yaml` takes effect at push, before the checks pass**, and redeploys the code already running (Render's Blueprint sync; seen on the step 3 merge, 2026-10-05). So any setting that depends on new code goes in a later merge than that code, and every `render.yaml` change needs the owner's explicit review, like workflow changes.

11. **Assumptions register.** Any new assumption or changed default is entered in `hypocurate/assumptions.json` in the same merge, with its reason, who decided it and when, and its earlier value in the history. The page /assumptions is generated from that file only.
12. **One named place per default.** Code reads a default from one named setting (a module constant, a source definition, a plan default or a database constraint), never from a literal scattered through the code. A register entry applied in code ("yes" or "partly") names that setting; `tests/test_assumptions.py` fails if it does not exist or holds a different value. That is a reference and value check only: it does not show that the entry's wording matches what the code does. Behaviour is covered by the regression tests the entry names, and the register test checks only that they exist.

13. **Run the whole suite locally before every push**, not only the files a change touched, and push only when it passes (owner, 2026-10-07, after a push that failed on GitHub with a test the changed files did not include). The GitHub run is a second check, not the first.

## Rules the code must never break

1. **Code decides; agents advise.** Inclusion of records, flags, the choice of test, data sufficiency and the verdict are computed by code. No language model output may set them.
2. **Access contract (PRD Section 4).** Every agent reads data only through the access layer, which holds an allow-list of fields per role and stage. Anything else raises `AccessDenied` and is written to the audit log. Tests check a role's *complete* input, including a planted-value test.
   - Planner: fills template parameters; sees counts only, never outcome values.
   - Curator: extraction only; is not told the direction of the claim; has no say over inclusion.
   - Critic: classifies flags from sources and metadata; is told the kind of flag, not the numbers; never sees outcomes.
   - Analyst: explains results that code has already computed.
   - Commentator: outside the decision path; a different model; optional. Its numbers are checked against the run record; label: "numbers checked against the run record".
   - Reader (final phase, Stage A, offline; `hypocurate/reader/`; owner, 2026-11-27): extraction from one paper only. Receives the paper and the profile's field definitions and reading instructions; never the claim, its direction, the plan or other papers' values. Reports every candidate value with its source tag (stated, calculated, figure or figure by eye) and its location. A quote is required for every stated value and for every formula input; a figure value carries its figure identifier and the measurement record instead of a quote. No say over inclusion or over which candidate is used: code applies the profile's source priority.
   - Figure Reader (final phase, Stage A, offline): sees one figure crop that trusted code cut from the paper, with its caption. Reads what code is bad at: axis labels, tick values, exponents and multipliers, the legend, which curves exist and a starting point on each. Code's measurement of the pixels is the primary method; when the Figure Reader inspects an overlay of it, its verdict can only veto that reading. It may also give its own reading of a value in two labelled roles: as a cross-check (a large disagreement with code's measurement flags the value) and as a fallback (when measurement fails or the overlay is vetoed, its reading is kept under the separate tag "figure, by eye", ranked below measured figure values and reported separately in scoring). A reading by eye is never merged with measured values.
3. **Two checkpoints (PRD 5.6).** *Rules lock* before curation: the model, scope, exclusion rules and data-sufficiency option are fixed. *Dataset freeze* before analysis: the record set is fixed and fingerprinted. Nothing changes after its checkpoint, by agent or by person. Later removals are sensitivity analyses only and never change the verdict.
4. **Stored is not analysed (PRD 5.3).** Every record found is kept. Eligibility for the test is a separate decision by code under the locked rules. Conflicting records are preserved, not automatically pooled.
5. **Two validity checks that can never be waived (PRD 5.7).** (1) Can a coefficient be fitted? (2) Is inference valid (at least 1 residual degree of freedom and at least 2 independent groups)? If 1 passes and 2 fails: report the coefficient only, with no uncertainty, no p-value and no verdict.
6. **One model form, set per property by its profile** (owner, 2026-11-27). Outcome = baseline per material + k × predictor, each variable after its profile's transformation, chosen from the fixed list: identity, log10, inverse square root. Ordinary least squares with material intercepts; cluster-robust standard errors grouped by paper with the small-sample correction, counting informative papers only (papers whose records help estimate the slope); one-sided test in the profile's direction at its alpha against a t distribution with (informative papers − 1) degrees of freedom; only materials with at least the profile's minimum number of distinct predictor values. Two profiles are approved:
   - (a) grain size: yield strength against (grain size in µm)^-1/2, one baseline per alloy, k > 0 at 0.05, at least 2 distinct grain sizes;
   - (b) spall strength: log10 spall strength against log10 strain rate, one baseline per material, k > 0 at 0.05, at least 2 distinct strain rates.
   A new profile of this form needs the owner's approval. Do not add other model forms.
7. **Data sufficiency is a query parameter fixed at rules lock (PRD 5.8).** Default: fixed minimum (30 records, 5 alloys with at least 2 grain sizes, 10 independent papers, 10 residual degrees of freedom). "Use what is available" waives the threshold only, never the validity checks, and labels the result exploratory.
8. **A narrower question is a separate record**, linked to the original. The original gets no verdict.
9. **Three kinds of "nothing found" stay distinct:** a reported negative result, missing evidence, and a failed search.
10. **Model-recalled data are never pooled** and never count toward a verdict.
11. **Per-run calibration (PRD 5.10) is a flag, not a gate.** When inference cannot run, show "calibration unavailable" with the reason. Software correctness (pass/fail against an independent reference) is separate from calibration (a reported finding).
12. **Every model call is recorded** with tokens and actual cost (`model_call`). Spending caps: $2 per run, $50 per month. **Stage A reader (offline; owner, 2026-11-27):** the model calls made by `hypocurate/reader/` are recorded in their own append-only ledger (`~/hc-work/spall/ledger.jsonl`, outside the repository): one line per request with the model, the purpose, the paper, the profile, the tokens and the cost from `prices.py`, each line carrying the hash of the line before it. Before every request the ledger reserves the request's maximum cost against a hard budget of $150 for the whole of Stage A (`hypocurate.reader.ledger.BUDGET_USD`); a request whose reservation would take the total (finished costs plus open reservations) past the budget is not sent. These calls are not in `model_call` and not counted by the site's $50 monthly cap until Stage B joins the two. The site's caps and spending code are unchanged.
13. **Wording:** outcomes are always stated "in the sources searched". Never write that data "do not exist".
14. **Nothing a model controls ever receives SQL, a database connection or a file path.** Agents get data only as text built from an access object that the trusted dispatcher (`hypocurate.access.dispatch.bind`) bound to a run, role, stage and source. No code gives an agent a tool that runs SQL, opens files or executes code. In the final phase the reader may call two fixed tools that trusted code runs (owner, 2026-11-27): a calculator of named formulas (a fixed library in code; no expression a model writes is ever evaluated) and the figure tool. The model's arguments are field names, numbers with their quoted locations, and figure or page identifiers, never a path, SQL or code. Each request in a tool conversation is recorded as its own ledger line in Stage A, and as its own `model_call` row in Stage B.

## Threat model (owner, 2026-10-05)

The access layer and its tests guard against **our own code** leaking data to a model. In sprint 1 agents are language models that return text only: they never execute code and never receive SQL or file tools. Only trusted, reviewed code runs, and a trusted dispatcher binds each agent call to a run, role, stage and source. The access layer is not a boundary against hostile code running in the same process, and the file guard is a tripwire against accidental file access, not a sandbox. The only construction-level guarantee about answer material is that the deployed image contains no `tests/` or `docs/`. Agents that execute code are in the backlog, with operating-system isolation as a precondition. From the final phase the reader may call two fixed tools (rule 14); they are trusted code run on the model's behalf, the model passes only names, numbers and identifiers, and this threat model is otherwise unchanged (owner, 2026-11-27). Do not claim more than this anywhere.

## Environment

- Development happens in a GitHub Codespace. Nothing lives on the owner's laptop. The site runs on Render: pushing to `main` on GitHub deploys it.
- Stack: Python, FastAPI + Jinja + HTMX, one background worker (same code as the command line), PostgreSQL + Alembic, DSPy + litellm, statsmodels/scipy, Docker from day one (`Dockerfile`, `docker-compose.yml`, `render.yaml`).
- Repository layout: PRD Section 6.1.
- **Secrets** (API keys, database URL, login password) live in `.env` locally and in Render environment variables. Never commit them, print them, or put them in tests. Keep `.env.example` with names only.
- Do not create Render services or anything else that costs money without asking first.

## Reference material in `docs/`

- `PRD_sprint1.md` — the specification (PDF copy alongside).
- `HypoCurate_Combined_Overview_2026-10-04_v3.13.pdf` — background and research questions.
- The glossary is no longer here: since step 10a it is `hypocurate/web/glossary.json` (the deployed image holds no `docs/`; owner, 2026-10-11). It holds the explanation texts for popups and the Help page. One source; do not duplicate the texts in templates.
- `mockup_screens/` — the nine target screens.
- `reference/worked_example.py`, `reference/calibration_example.py` — the scripts that produced the reference numbers. They contain file paths from another machine; treat them as a statement of method, not as code to import.

## Reference numbers (fixed-plan test, PRD 14.1a)

Under the owner's decisions of 2026-10-05 (tension only; Texas A&M room temperature and single-phase FCC assigned by decision); recomputed test-side in step 6 and approved by the owner on 2026-10-06 (register entry `reference_numbers`, which keeps the earlier values in its history). Pooled: 97 records, 22 alloys, 20 groups, 74 residual degrees of freedom, k = 424.9 ± 64.4, p ≈ 1.3e-6. First source alone (MPEA): 76 records, 13 alloys, 19 papers, k = 424.1 ± 62.2, p ≈ 1.1e-6. Each "±" is one standard error (cluster-robust, by group), not a confidence interval. Second source alone (Texas A&M): 21 records, 9 alloys, coefficient ≈ 1173, one group, no uncertainty, no verdict. The statistics module (step 7) must reproduce these independently; the step 6 values come from a test-side script, not from package code.
