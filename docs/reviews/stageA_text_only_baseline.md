# Stage A: the text-only baseline on the 22 test papers (2026-11-27)

For the owner and a second-model review (ChatGPT). The review is advice; the tests decide. Aggregate numbers and
material names only; the per-record results stay in `~/hc-work/spall/reads/test_round/`.

## What was run
- **Who read what:** the frozen text-only reader (fingerprint `e4ad1252…`, [stageA_text_only_freeze.md](stageA_text_only_freeze.md))
  read each of the 22 test papers **once**, by giving the model the PDF directly.
- **The test papers:** 1, 2, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 17, 19, 20, 21, 23, 24, 25, 26, 29 and 30. They hold
  302 of the human table's 411 records.
- **Failures:** none. No reading failed or was retried, and the freeze test passed before and after.
- **Scoring:** by the frozen scoring code, at a 2% tolerance (0.5% and 5% beside it).
- **Cost:** $6.86 for the 22 readings and 2,511 s of model time, 41.9 minutes of model time in all, from 40 s on
  Paper 26 to 265 s on Paper 13. The Stage A ledger stands at $13.43 of $150.

## Result

| Field group | Precision | Recall |
|---|---|---|
| **Core** | **0.88** | **0.53** |
| External reference | 0.80 | 0.25 |
| Other | 0.74 | 0.35 |
| All fields | 0.78 | 0.38 |

At 0.5% and 5% the figures are the same to two decimals: a value is either read as written or not read at all.

**Core fields one by one:**

| Field | Precision | Recall | Correct / wrong / missing / extra |
|---|---|---|---|
| material | 0.52 | 0.40 | 120 / 107 / 75 / 5 |
| spall strength | 0.99 | 0.61 | 145 / 0 / 92 / 2 |
| strain rate | 0.92 | 0.23 | 33 / 1 / 109 / 2 |
| pullback velocity | 0.98 | 0.68 | 103 / 0 / 49 / 2 |
| bulk sound speed | 0.92 | 0.35 | 107 / 4 / 191 / 5 |
| longitudinal sound speed | 0.97 | 0.49 | 145 / 0 / 152 / 5 |
| impact velocity | 0.98 | 0.88 | 215 / 0 / 29 / 5 |
| peak stress | 0.97 | 0.61 | 143 / 2 / 91 / 2 |

**Records:** of 302 reference records, 227 were matched (117 by label, 110 by anchors) and 75 were not. 5 reader
records had no reference record. In all, 232 records were read.

**Value statuses** (code's checks, every value kept): 4,359 verified, 191 not readable, 78 quotes not found, 54
numbers not in their quote, 32 units not convertible.

## What the result says
1. **When the reader gives a numeric core value, it is almost always right.** Precision is 0.92–0.99 for every
   numeric core field. Only 11 numeric core values are wrong out of 902 given.
2. **Recall is limited by what text-only reading can reach,** not by misreading:
   - **Papers 4 and 26 give their per-shot values only in figures.** The reader said so ("Per-shot results … appear
     only in Figs. 2, 5 and 6"; "The paper has no table of individual spall shots") and recorded series-level
     records instead of inventing values. Together they hold 78 reference records, of which 3 were matched.
   - **Strain rate** (recall 0.23) is mostly calculated from the trace or read from figures in these papers.
   - **Sound speeds** are often stated once for the material or taken from handbooks.

   These are what the formula and figure tools are meant to add.
3. **Material is the weakest core field** (precision 0.52). Most disagreements are naming conventions, not wrong
   materials:

   | Table | Reader | Values |
   |---|---|---|
   | "Co" | "cobalt (99.95% pure, polycrystalline)" | 19 |
   | "Fe-C-Mn" | "Q235 mild steel" | 16 |
   | "Fe (Q235)" | "Q235" | 13 |
   | "304 SS" | "304 stainless steel" | 12 |
   | "Al-1060" | "1060" | 10 |

   Real reader slips account for about 37 values:
   - a sample label or orientation taken as the material: "Pure", "[100]", "6061-20";
   - "Cue10Ta" for "Cu-10Ta", probably a damaged text layer;
   - one bimetallic interface named as the composite.

   The scorer and the reader stay as frozen. A fix may only be motivated by development papers.

## Not concluded
- **Model provenance:** the human table was built by comparing Gemini and Claude extractions (brief §4), so
  agreement with a Claude reader may be flattered. Every reader value here comes from `claude-sonnet-5-5`, recorded
  per reading.
- **JHU's prompt:** these 22 papers are not held out from JHU's frozen prompt. They are held out from our own
  development.
