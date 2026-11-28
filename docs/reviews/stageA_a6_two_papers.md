# Stage A, A6: the 2-paper measurement, PDF given directly against the Docling parse (2026-11-27)

For the owner and a second-model review (ChatGPT). The review is advice; the tests decide. Aggregate numbers only;
the per-record results stay in `~/hc-work/spall/reads/`.

## Setup
- **Papers:** 22 and 3, both from the development set: 48 human-curated records between them.
- **Reading:** text-only (stated values only, no tools), under the locked plan v1. Model `claude-sonnet-5-5`,
  effort high, output limit 64,000 tokens, structured JSON output.
- **The two modes:**
  - `pdf`: the PDF itself as a document block. Its pymupdf text is used only to check quotes.
  - `parsed`: the Sprint 2 Docling parse rendered as text. Quotes are checked against pymupdf's text and the parse.
- **Scoring:** before scoring, every saved answer is re-checked by the current code. The tolerance is 2%, with
  0.5% and 5% beside it.

## Result

| | PDF given directly | Docling parse |
|---|---|---|
| Records read (reference 48) | 50 | 50 |
| Core fields: precision / recall | **0.90 / 0.62** | **0.93 / 0.57** |
| Core: correct / wrong / missing / extra | 231 / 16 / 127 / 9 | 215 / 1 / 158 / 15 |
| External-reference fields: precision / recall | 0.82 / 0.63 | 0.81 / 0.76 |
| All fields: precision / recall | 0.76 / 0.39 | 0.73 / 0.37 |
| Values refused by code's checks | 41 | 53, of them 12 units whose power of ten the parse lost |
| Model cost, 2 papers | $0.90 | $0.92 |
| Model time, 2 papers | 376 s | 381 s, plus about 90 s of Docling per paper |

**At 0.5% and 5%:** the core figures barely move: PDF 0.90 / 0.62 at 0.5%, 0.91 / 0.63 at 5%.

**Reading the result:** the two modes are about as accurate. The direct PDF gives slightly more core values and
slightly lower precision, and the parse loses superscripts (powers of ten) that the PDF keeps.

**Recommendation:** read the PDF directly, so the reader does not depend on Docling. That removes the Render parser
question in Stage B.

## What the development round changed (on these two development papers only)
1. **The reader had sampled Paper 22's tables** ("Only a sample of the ~50 experiments is recorded here"), even
   when told not to. It read them all once the instruction was repeated in the request itself and the effort raised
   from medium to high. That is 3 records before, 39 after.
2. **Values stated once for the material** are now repeated on every record. Before this, Paper 3 had its material
   on 1 record of 11.
3. **Code fixes, each with a test:**
   - Quotes are also found by letters and digits only (at least 12 of them), because Paper 22's font turns "(",
     ")", "±" and "<" into control characters in the text layer.
   - Ranges written like "8–9×10^4".
   - A power of ten inside a unit, such as "10^5 s⁻¹".
   - Material names compare an element's name and its symbol as the same word, and ignore word order ("1100-O
     aluminum" = "Al-1100-O"). Known false match: "Cu-10Ta" equals "Ta-10Cu".

## Limits
- **Two papers, and the reader was adjusted on them.** These numbers are not a measure of the reader. The 22 test
  papers are, and they have not been read.
- **What text-only reading leaves out:** most of the core values still missing are sound speeds and pullback
  velocity. Neither paper states them for its records; the formula tool and figure tool are meant to supply them
  (A8, A9).
- **Free-text fields score low by construction.** Synthesis method, treatment and experiment type are compared as
  exact text, as JHU does. They are in the "other" group, not the core.
- **One reference simplification:** the human table gives Paper 22's magnesium strain rates as 8×10⁴. The paper
  writes "8–9×10⁴", so the reader's range midpoint (8.5×10⁴) counts as wrong at 2%.

## Cost of the full baseline (UNVERIFIED)
At high effort a text-only reading cost $0.35 (Paper 3, 11 records) to $0.57 (Paper 22, 39 records). For all 30
papers (411 records, up to 60 in one paper) I expect **$12–18**. The Stage A ledger stands at **$2.66 of $150**.
That covers the Planner's draft and 11 readings, the development rounds included.
