"""The development and test split of the final phase's 30 papers (owner's approval, 2026-11-27).

To avoid tuning on the papers that are scored, the reader is developed on 8 papers and reported on the other 22.

- Papers 3, 22 and 27 are in the development set (the owner has already looked at them).
- One more vector paper and four raster papers are drawn. The vector papers (figures stored as drawings in the PDF)
  are those of the owner's scan of 2026-11-26: 4, 14, 18, 19, 24, 25, 27 and 30. Every other paper is raster.
- The draw is limited to the combinations that bring the development set to about a quarter of the records:
  `TARGET_SHARE` ± `SHARE_WINDOW` of the reference records.
- Among those, sorted, the combination at index SHA-256(`SEED`) mod (their number) is taken. The phrase is fixed here
  before any reading, so the draw is repeatable and cannot be chosen after seeing a result.

`draw(counts)` takes the reference table's records per paper and returns the two sets. The result is recorded in the
register; `tests/test_split.py` checks that the draw still gives it.
"""
from __future__ import annotations

import hashlib
from itertools import combinations
from typing import Mapping

SEED = "HypoCurate final phase, development and test split, 2026-11-27"
FIXED_DEVELOPMENT = ("Paper3", "Paper22", "Paper27")
VECTOR_PAPERS = ("Paper4", "Paper14", "Paper18", "Paper19", "Paper24", "Paper25", "Paper27", "Paper30")
DRAW_VECTOR = 1
DRAW_RASTER = 4
TARGET_SHARE = 0.25
SHARE_WINDOW = 0.03


def _order(p: str) -> int:
    return int("".join(ch for ch in p if ch.isdigit()))


def draw(counts: Mapping[str, int]) -> dict:
    papers = sorted(counts, key=_order)
    missing = [p for p in FIXED_DEVELOPMENT + VECTOR_PAPERS if p not in counts]
    if missing:
        raise ValueError(f"papers named by the split are not in the reference table: {missing}")
    total = sum(counts.values())
    fixed = sum(counts[p] for p in FIXED_DEVELOPMENT)
    low, high = (TARGET_SHARE - SHARE_WINDOW) * total, (TARGET_SHARE + SHARE_WINDOW) * total
    vector = [p for p in papers if p in VECTOR_PAPERS and p not in FIXED_DEVELOPMENT]
    raster = [p for p in papers if p not in VECTOR_PAPERS and p not in FIXED_DEVELOPMENT]
    eligible = []
    for v in combinations(vector, DRAW_VECTOR):
        for r in combinations(raster, DRAW_RASTER):
            n = fixed + sum(counts[p] for p in v + r)
            if low <= n <= high:
                eligible.append(v + r)
    eligible.sort(key=lambda c: [_order(p) for p in c])
    index = int(hashlib.sha256(SEED.encode("utf-8")).hexdigest(), 16) % len(eligible)
    development = sorted(FIXED_DEVELOPMENT + eligible[index], key=_order)
    test = [p for p in papers if p not in development]
    return {"development": development, "test": test, "eligible_combinations": len(eligible), "index": index,
            "development_records": sum(counts[p] for p in development), "total_records": total}
