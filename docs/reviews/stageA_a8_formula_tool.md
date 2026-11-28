# Stage A, A8: the formula tool and configuration B (2026-11-27)

For the owner and a second-model review (ChatGPT). The review is advice; the tests decide. Aggregate numbers only.

## What was built
- **The library** (`hypocurate/reader/formulas.py`): the nine named formulas the spall profile lists.
  - spall strength: the acoustic form; the acoustic form with a correction δ stated by the paper or estimated as
    Paper 22 writes it; and the two-sound-speed form;
  - stress and shear stress at the Hugoniot elastic limit;
  - bulk sound speed and the elastic moduli from the sound speeds;
  - strain rate from the unloading rate before spall.

  Code does all the arithmetic, and nothing the model writes is evaluated (a test checks the source for `eval`,
  `exec` and `compile`).
- **Rules code enforces:**
  - every input's quote is found in the paper and holds its number;
  - units are converted by code;
  - an input that is the formula's own output is refused;
  - a pullback formula needs the trace's recovery shown, by a quote or (A9) a figure measurement.
- **The tool loop** (`hypocurate/reader/agent.py`): each turn is one request through the Stage A ledger, with the
  paper cached, and at most 12 turns. Calculated values are code's: the model cites a calculation by its id, and
  code puts in the value it computed itself.
- **Configuration B as an additive pass** (owner, 2026-11-27): the frozen text-only reading plus a formula pass over
  the same paper and records. The pass may only add calculated values. Stated values stay exactly as read.
- **Freeze:** the formula pass was frozen before the test papers (`889de34b…`, pinned by
  `tests/test_reader_freeze.py`), and each test paper's pass ran once.
- **Tests:** 15 on the formulas and 9 on the tool loop and pass, mutation-checked.

## Result: what the formula tool adds

| | Development papers (8) | Test papers (22) |
|---|---|---|
| Calculated values added | 237 correct, 0 wrong | 185 correct, 3 wrong (Young's modulus) |
| Core fields, precision / recall, A → B | 0.96 / 0.74 → 0.96 / 0.76 | 0.88 / 0.53 → 0.88 / 0.54 |
| All fields, recall, A → B | 0.48 → 0.56 | 0.38 → 0.40 |
| Cost of the pass | $1.79 | $2.81 |

**What it calculated:** bulk sound speed (the one core field it reaches), the bulk, shear and Young's moduli,
Poisson's ratio, and shear and longitudinal stress at the elastic limit.

**What it did not calculate:** no strain rate, and no spall strength that a record lacked. The inputs those need, the
unloading rate of the free-surface velocity and a pullback with its recovery, are in the papers' figures, not their
text.

## The spall test with configuration B
Unchanged from A7. The reader's records under the plan give 59 eligible records from 6 papers: below the minimums,
**insufficient in the sources searched**. Without the plan, k = 0.065 ± 0.079 on 72 records.

The gap that matters for the hypothesis, the strain rate, needs the figure tool (A9).
