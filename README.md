# HypoCurate

HypoCurate tests a scientific hypothesis against evidence collected from papers and databases. A scientist states a
hypothesis in words. A language-model agent drafts an evidence plan: which records count, under which test
conditions, and which statistical test decides the answer. The plan is fixed before any data are gathered. Agents
extract candidate records from papers. Code then applies the plan to every record, keeps or excludes each one with a
reason, and runs the fixed test. Every number in a result can be traced to its source.

There are two finished examples:

- **Grain-size strengthening in high-entropy alloys** (run 11): yield strength against grain size, from the MPEA
  database (Borg et al. 2020) and records an agent extracted from 10 papers.
- **Spall strength and strain rate in metals**: 30 papers read by the paper reader (reader version 2), tested under a
  plan locked before the papers were read.

## Quick-start: reproduce the results on your own computer (no API key)

About 15 minutes, most of it building the image. You need **git** and **Docker with Compose v2** (Docker Desktop on
macOS or Windows; Docker Engine on Linux) and about 6 GB of free disk: our images and the database take about 4 GB.
We tested these steps on an Apple-chip Mac with Docker Desktop allotting about 8 GB of memory, and in a Linux
container. Nothing else is installed and no API key is needed: none of these steps calls a language model.

1. Get the code and make your local settings:

   ```sh
   git clone https://github.com/kelawady/hypocurate-public.git
   cd hypocurate-public
   ./demo/make_env.sh
   ```

   `make_env.sh` writes `.env` with new random secrets and prints your **local sign-in password**. Keep it for step 5.

2. Build and start the database, the website and the worker (the database is set up on the way):

   ```sh
   docker compose up -d --build
   ```

   If this stops with "ports are not available ... 127.0.0.1:5432 ... address already in use", something else on your
   computer is using port 5432: another PostgreSQL, or VS Code forwarding a Codespace's port 5432 (in VS Code's Ports
   panel, right-click it and choose "Stop Forwarding Port"). Stop it and run the command again, or, to keep it, change
   the line `"127.0.0.1:5432:5432"` in `docker-compose.yml` to `"127.0.0.1:5433:5432"` (the services inside Docker
   still reach the database on 5432).

3. Load the spall example. The bundle `demo/spall_example_v1.zip` is the spall example exactly as loaded on the live
   site; the command checks its SHA-256, shows what it is about to write, and asks you to type `yes`:

   ```sh
   docker compose run --rm -v "$PWD/demo:/demo:ro" web python -m hypocurate.cli examples load-bundle \
     /demo/spall_example_v1.zip --sha256 075de6261a19fbbc3342ee14ec2899a7f1a4ef1baf72583975fb59ff25f3433e --by "your name"
   ```

4. Open http://localhost:8000. Home lists the spall example. Its eight steps (Claim, Plan, Papers, Reading, Records,
   Dataset, Result, Export) open without signing in.

5. Sign in (any name, and the password from step 1), open the example's **Result** and press **Re-run the test**. The
   test runs again from the stored records under the locked plan. The page says the re-run gave **the same numbers
   as stored**, and shows both sets of numbers side by side: k = −0.037 ± 0.122 (one cluster-robust standard
   error), p ≈ 0.62, 178 records from 17 papers on 21 materials; not supported under the stated model, sufficient in
   the sources searched.

6. Reproduce the grain-size reference numbers (about 1 minute after the test image is built):

   ```sh
   docker compose run --rm test pytest -q tests/test_reference_numbers.py
   ```

   The first time, Compose may print "pull access denied for hypocurate, repository does not exist" for the test
   image. That is expected: the image is built here, not downloaded, and the tests then run.

   These tests run the fixed reference plan on the two sealed sources through the real pipeline and check the pooled
   result (97 records, 22 alloys, k = 424.9 ± 64.4, p ≈ 1.3e-6), each source alone (MPEA 424.1 ± 62.2; Texas A&M
   about 1173, one group, no uncertainty and no verdict) and the sensitivity sets, against the approved numbers and
   against an independent implementation (statsmodels). The whole suite (`docker compose run --rm test`) takes about
   an hour.

To stop: `docker compose down` (add `-v` to delete the local database as well).

**Why the grain-size example is not loaded locally.** It is run 11 itself, not a set of readings. Its stored result
belongs to that run, and "Re-run the test" recomputes it from the run's stored records. A fresh database has no run,
and making one needs the pilot's extracted evidence (kept as a database export, not in this repository) and a run of
the query whose Critic and Analyst call a language model. So run 11 is shown on the live site (below), and the
fixed-plan reference numbers are reproduced locally by step 6. The two grain-size results use different records and
are not expected to match.

## Run the agent on one paper (your own Anthropic key)

The quick-start calls no language model. This step does: you configure your own Anthropic API key and run the agent,
the paper reader, on a single task, re-reading one paper. It sends Paper 8 of the spall example's 30 papers through the
paper reader again (reader version 2, exactly as frozen) and compares the new values with the stored ones; it never
changes the stored records or the result. It spends about $0.50 of your key's money. It needs $2.00 of headroom under
the caps, because before each request the site reserves that request's largest possible cost (for Paper 8 the
reservations reached $1.48 on top of what was already spent).

Do the quick-start first (steps 1 to 5): this step uses its database, the loaded spall example and your sign-in.

1. Add your key and three caps to `.env` (recommended values shown):

   ```sh
   cat >> .env <<'END'
   ANTHROPIC_API_KEY=your-key-here
   HYPOCURATE_CAP_PER_PAPER_USD=2.00
   HYPOCURATE_CAP_PER_VISIT=1
   HYPOCURATE_CAP_TOTAL_USD=2.00
   END
   ```

   Then replace `your-key-here` in `.env` with your key (keep `.env` private; it is never committed).

2. Restart the website and the worker with the key and the caps:

   ```sh
   docker compose -f docker-compose.yml -f demo/compose.key.yml up -d web worker
   ```

3. Signed in, open the spall example's **Papers** step. The **Live readings** card shows the three caps. Press
   **Re-read** on Paper 8. The **Reading** screen shows the five stages as they run (about 3 to 5 minutes), then how
   many values agree with the stored reading within 2% and the values that differ, side by side. Other papers cost up
   to about $3 and need more headroom; under these caps they may stop by themselves before they finish, having spent
   only what their finished requests cost.

**What protects your money.** Before each request to the API, the site reserves the request's largest possible cost
and refuses the request if that would take the reading past its per-paper cap (here $2.00), or all readings together
past the total (here $2.00); each sign-in may start at most the per-visit number of readings (here 1); and a fixed cap
of $50 a month applies to everything. A refused request is not sent, and the reading ends. Every request is recorded
with its tokens and cost. Only a token count, which is not billed, may reach the API before a refusal. If you leave
the three caps out, the code's own defaults apply: $3.00 per paper, 3 readings per sign-in and $15.00 in total.

## What reproduces what

| Result | Reproduced by |
|---|---|
| Spall: k = −0.037 ± 0.122, p ≈ 0.62, 178 records, 17 papers, 21 materials; not supported; sufficient in the sources searched | Quick-start steps 3 to 5: Result, **Re-run the test** ("the same numbers as stored") |
| Spall: which records entered the test, and why each of the others did not | Quick-start: the spall example's **Dataset** step |
| Grain size, result 1 of 2, the fixed-plan reference test: 97 records, 22 alloys, k = 424.9 ± 64.4, p ≈ 1.3e-6; MPEA alone 424.1 ± 62.2; Texas A&M alone about 1173, no verdict | Quick-start step 6 (`tests/test_reference_numbers.py`) |
| Grain size, result 2 of 2, run 11 (the augmented pool): 77 records, 13 alloys, 20 groups, k = 419.7 ± 62.3, p ≈ 9.7e-7, supported. A different record set from result 1 | The live site, signed out: the grain-size example's **Result** (its stored result and its re-runs). Not recomputed locally (see above) |
| Where each value came from (quote, figure, formula) | Locally or on the live site: **Records**, select a value; **Export** for the CSV (see Known issues) |
| A live re-read agrees with the stored reading | Run the agent on one paper (above), with your own key |
| The paper reader's accuracy against the JHU reference table | Not reproducible from this repository: the JHU reference table is not ours to publish. The method is described in the final report |

## The live site

https://hypocurate-web.onrender.com shows both examples. Without signing in you can open Home, Projects, all eight
steps of each example, Records with where each value came from, each example's CSV, Help and Assumptions. The
grain-size example's Result shows run 11's stored result and its re-runs. The site's sign-in is for the project team;
nothing in this README needs it. The site runs on a free service and may take a minute to wake.

## Known issues

**Unit labels in the spall example's records CSV.** The reader stores each number converted to its field's unit
(strain rate in s⁻¹, temperature in K, spall strength in GPa) and keeps the paper's own unit beside it. The CSV's
"unit" columns show that printed unit next to the converted number. For example, a strain rate printed as
0.0075 µs⁻¹ is exported as 7500.0 with the unit "µs^-1"; it is 7500 s⁻¹. 125 of the CSV's 1,107 numbers are
affected: 88 strain rates (printed in 10⁵ s⁻¹, 10⁴ s⁻¹, 10³ s⁻¹ or µs⁻¹), 36 temperatures (printed in °C) and
1 spall strength (printed in MPa). On the Records screen, the line "Stated once for a group of shots", and the list
folded under it, can show the same mismatch. **The numbers themselves, the test and every result are unaffected**:
they use the converted values, and the Records table's columns are labelled with the right units. A fix is built and
under review, but not yet shipped. Shipping it also needs the example reloaded.

## What a run page shows (the grain-size pilot's runs)

Run pages (Queries and Runs) need the live site's sign-in, which is for the project team. From top to bottom, a
completed run's page shows:

- **Results statement (written by code)**: the outcome, the verdict, the estimate with its standard error and
  p-value, and the counts, with the evidence level dial beside it.
- **Plan (fixed at the rules lock)**: the evidence plan as stored before any record was gathered, in the same parts
  as Table 1 of the midway report. The hypothesis row shows the stored claim with the question as code tested it. The
  rules lock is the first of two checkpoints: after it, nobody can change the plan for this run.
- **Explanation by the Analyst**: written by a language model and labelled as such. It may misdescribe details. The
  numbers in the Results statement above it are the authoritative result.
- **Plot of the data and the fitted relationship.**
- **Each source alone, and all together**: the pooled result, which gives the verdict, and each source's result on
  its own. In run 11 the extracted source appears as `extracted_pilot` here and in the plot legend, and as "Extracted
  records (Sprint 2 pilot)" in the Sources list. Both names are the same source. It shows 0 records alone because a
  fit uses only alloys measured at two or more grain sizes, and the alloy of its one usable record has its other grain
  sizes only in MPEA. In the pooled test that record counts, so 77 = 76 MPEA records + 1 extracted record.
- **Sensitivity sets**: the test repeated with one rule of the plan changed at a time. They are shown beside the
  verdict and never change it.
- **Cautions** and any **Flags raised by code** (for example possible duplicates between sources).
- **Checkpoints**: the rules lock and the dataset freeze (the second checkpoint, after which the record set is fixed
  and fingerprinted), each with its time and fingerprint.
- **Sources**, and **Tokens and cost** for every model call.
- **Download data (workbook)** and **Records as CSV** at the top give every record used and not used, with its reason.

## Extraction results

The agent read the 10 papers we had access to among the 28 behind the database's FCC grain-size records. It found 48
candidate records. On four papers it matched 23 of 25 records (92%) in a reference extraction, which was prepared with
AI assistance (Codex) and reviewed by the author, not a blind human key. Only 5 candidate records were usable, mostly
because the other strengths appeared only in graphs. Details are in
[docs/sprint2/final_report_2026-10-23.md](docs/sprint2/final_report_2026-10-23.md) and
[docs/sprint2/p6_tables_2026-10-23.md](docs/sprint2/p6_tables_2026-10-23.md).

## Code map

| What | Where |
|---|---|
| Agents (Planner, Critic, Analyst, Curator) and the spending caps | [hypocurate/pipeline/agents/](hypocurate/pipeline/agents/) |
| Paper extraction (Extractor) and reconciliation | [hypocurate/pipeline/extraction/](hypocurate/pipeline/extraction/), [hypocurate/pipeline/reconcile.py](hypocurate/pipeline/reconcile.py), [hypocurate/documents/](hypocurate/documents/) |
| The plan, its defaults and the two checkpoints | [hypocurate/pipeline/plan.py](hypocurate/pipeline/plan.py), [profile.py](hypocurate/pipeline/profile.py), [checkpoints.py](hypocurate/pipeline/checkpoints.py) |
| Curation rules (flags, keep or exclude each record) | [flags.py](hypocurate/pipeline/flags.py), [checks.py](hypocurate/pipeline/checks.py), [eligibility.py](hypocurate/pipeline/eligibility.py) |
| Statistics and calibration | [statistics.py](hypocurate/pipeline/statistics.py), [calibration.py](hypocurate/pipeline/calibration.py) |
| A run from start to end, and the worker | [orchestrator.py](hypocurate/pipeline/orchestrator.py), [hypocurate/worker.py](hypocurate/worker.py) |
| What each agent may see | [hypocurate/access/](hypocurate/access/) |
| Sources and their adapters | [hypocurate/sources/](hypocurate/sources/) |
| Scoring the extraction | [hypocurate/scoring/](hypocurate/scoring/) |
| The website | [hypocurate/web/](hypocurate/web/) |
| Every assumption and default, with who decided it | [hypocurate/assumptions.json](hypocurate/assumptions.json) (shown on the site's Assumptions page) |
| Tests | [tests/](tests/) |

## Limits of this version

- One model only: yield strength against grain size.
- Live paper reading covers one property (spall strength) with one frozen reader, and a paper read live is not used by
  any claim's test. New runs reuse the sources already loaded.
- No literature search.
- Strengths shown only in graphs are flagged but not read.

## For developers

Running the system and the tests locally, deployment, migrations and the internals are described in
[docs/DEVELOPING.md](docs/DEVELOPING.md). The specification is [docs/PRD_sprint1.md](docs/PRD_sprint1.md).

The MPEA dataset is Apache-2.0 and its paper (Borg et al. 2020, in `data/sources/mpea/documentation/`) is CC BY 4.0.
The Texas A&M dataset and its paper are MIT-licensed. Origins, licences and fingerprints are in
[data/manifest.json](data/manifest.json).
