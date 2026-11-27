# Stage A: the text-only reader, frozen before the test papers (2026-11-27)

For the owner and a second-model review (ChatGPT). The review is advice; the tests decide.

The text-only reader was developed on the 8 development papers only (3, 7, 15, 16, 18, 22, 27 and 28). It was frozen
before any of the 22 test papers was read, and the fingerprints below are pinned by `tests/test_reader_freeze.py`.
After the freeze, no change to text-only reading may be motivated by a test paper (owner, 2026-11-27). A test paper
that breaks the code is recorded as a failure and reported; it is not fixed and re-read.

| Part | SHA-256 |
|---|---|
| Reading instructions (`profiles/spall_strength.reading.md`) | `2888018fa9fdc9da49beef56e54663f8c5395fe529bec3afbc3b18e58ef0410d` |
| Prompt (system prompt, request text, output schema; claude-sonnet-5-5, effort high, 64,000 output tokens) | `7b07d27f57c9c4c20f43d044404e126acc2cd980bf43688d0d1fd86137f1be48` |
| Checking code (`reader/values.py`, `records.py`, `read.py`, `client.py`) | `9aed7ad06e22e64d0ebf17d68741263b93db40d8a703810a64c1101e787149c9` |
| Scoring code (`scoring/profile_score.py`, `reference_table.py`, `reader/compare.py`) | `9585b1293fdf3fd69f726a7bb3061be6f845cef8ebc6fde50f94daa4a7b4c775` |
| Profile (`profiles/spall_strength.json`, as the locked plan names it) | `1dd3cdb5a65bc3cf5c1bb425af9050373d1b3f285200da0ec331a50759d7618a` |
| **Text-only reader, all of the above** | **`e4ad125261694b7b611ba436be1d570576fe4ee09e4cefdae8c60b7ddb6402b5`** |

## The development set at the freeze (latest reading per paper, scored by the frozen code)
- **Core fields:** precision 0.96, recall 0.74 (583 correct, 10 wrong, 200 missing, 14 extra).
- **External-reference fields:** 0.97 / 0.53. **All fields:** 0.79 / 0.48.
- **Records:** 109 reference records; 108 matched (79 by label, 29 by anchors), 1 reference record unmatched, 3
  reader records extra.

These figures were measured on the papers the reader was adjusted on, so they are not a measure of it. The test
papers are.

## What the development papers exposed and what changed
**Reading instructions:**
- Read every row of every table, and never sample. The request repeats this, and the effort is high.
- Repeat a value stated once on every record it applies to.
- The experiment says how the load was applied and what struck the sample (Paper 22).
- The material is the paper's own short name or designation (papers 7, 16, 18 and 28).

**Code:**
- Quotes and numbers are also found by letters and digits, for damaged text layers (Paper 22).
- Ranges like "8–9×10⁴" are read.
- A power of ten in a unit is applied.
- "approximately", "∼" and "≈" before a number are read as the value.
- Mg/m³ is the same as g/cm³ (Paper 16; it had been read as milligrams).

**Scoring:** material names compare an element's name and its symbol as the same word, and ignore word order.

## Later steps
The formula and figure tools (A8, A9) add new modules. If a shared file in this list must change, the change has to
leave text-only reading exactly as frozen, shown by re-checking the saved readings with identical results, and the
owner decides before the fingerprint is updated.
