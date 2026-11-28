"""Scoring a reader's records against the human-curated reference, by paper, record and field (final phase, Stage A).

Re-written after the scoring method of the JHU DataExtractor_LLM project (Jinny Jing Luo and co-authors,
`src/heldout_pipeline/`: `record_matching.py`, `evaluator.py`, `metrics.py`), reused with the authors' permission
(owner, 2026-11-27). The method, not the code: outer join on paper, record and field; wrong, missing and extra values
counted separately; records matched first by label, then by agreement on anchor fields, one to one. What differs from
theirs is stated where it happens.

**Record matching, per paper** (`match`):
1. Labels that are equal after `label_key` (case folded; runs of spaces, hyphens and underscores made one "_") match.
2. The rest are paired by anchor agreement: for each anchor field both sides report, a similarity (JHU's steps: 1.0
   within 0.5%, 0.95 within 2%, 0.80 within 5%, 0.60 within 10%, 0.30 within 20%, else 0; text 1.0 or 0); a pair's
   score is the mean over its comparable anchors. Pairs with a score of at least `MIN_SCORE` (0.55) on at least
   `MIN_ANCHORS` (2) anchors are candidates; the best are taken greedily, one to one. The anchors are the profile's
   `scoring.anchor_fields` (JHU's list).
3. Reference records left over are `reference_only`; reader records left over are `reader_only`.

**Values, per matched pair and field** (`score_pair`): the reader's value is the one code chose under the source
priority (`reader.records.chosen`); a value that is not verified, or a field in conflict, counts as not given (and is
counted apart as `unverified_given`). Then, with the profile's tolerance (relative to the smaller magnitude):
- `correct_value`: both give it and they agree;
- `wrong_value`: both give it and they disagree;
- `missing`: only the reference gives it;
- `extra`: only the reader gives it;
- `both_empty`: neither does.
Numbers agree when their central values are within the tolerance, and, when both are ranges, both ends are. Text agrees
when equal after `text_key` (case folded, everything but letters and digits removed). A material's name agrees when
equal after `material_key`, which also counts an element's name and its symbol as the same word ("aluminum AD1" =
"Al-AD1"); differs from JHU, whose categorical match is exact. Every field of an unmatched
reference record is `missing` where reported; every field of an unmatched reader record is `extra` where given.

**Metrics** (`summarize`): precision = correct / (correct + wrong + extra); recall = correct / (correct + wrong +
missing); F1. Grouped by the profile's field groups, by field, by paper and by the source tag of the reader's value.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Iterable, Mapping

from hypocurate.reader import records as R
from hypocurate.reader import values as V
from hypocurate.scoring.reference_table import ReferenceRecord

MIN_SCORE = 0.55
MIN_ANCHORS = 2
STEPS = ((0.005, 1.0), (0.02, 0.95), (0.05, 0.80), (0.10, 0.60), (0.20, 0.30))
OUTCOMES = ("correct_value", "wrong_value", "missing", "extra", "both_empty")


def label_key(label: str) -> str:
    return re.sub(r"[\s\-_]+", "_", str(label or "").strip().casefold()).strip("_")


def text_key(text: str) -> str:
    return re.sub(r"[^0-9a-z]+", "", V.normalize(str(text or "")))


# Element names and their symbols count as the same word in a material's name ("aluminum AD1" = "Al-AD1").
ELEMENTS = {"aluminum": "al", "aluminium": "al", "copper": "cu", "iron": "fe", "nickel": "ni", "cobalt": "co",
            "titanium": "ti", "tantalum": "ta", "tungsten": "w", "molybdenum": "mo", "niobium": "nb",
            "vanadium": "v", "magnesium": "mg", "silver": "ag", "gold": "au", "zinc": "zn", "chromium": "cr",
            "manganese": "mn", "beryllium": "be", "zirconium": "zr", "lead": "pb", "tin": "sn", "platinum": "pt",
            "hafnium": "hf", "rhenium": "re", "uranium": "u"}
ELEMENT_WORD = re.compile(r"\b(" + "|".join(sorted(ELEMENTS, key=len, reverse=True)) + r")\b")


def material_key(text: str) -> str:
    """Element names as symbols, then the words in sorted order: "1100-O aluminum" = "Al-1100-O". Known false match:
    "Cu-10Ta" and "Ta-10Cu" become equal."""
    words = re.split(r"[^0-9a-z]+", ELEMENT_WORD.sub(lambda m: ELEMENTS[m.group(1)], V.normalize(str(text or ""))))
    return " ".join(sorted(w for w in words if w))


@dataclass(frozen=True)
class Given:
    """One side's value for one field: number (with range ends) or text, and the reader's tag."""
    text: str
    value: float | None = None
    low: float | None = None
    high: float | None = None
    tag: str | None = None


def _relative(a: float, b: float) -> float:
    m = min(abs(a), abs(b))
    if a == b:
        return 0.0
    return float("inf") if m == 0 else abs(a - b) / m


def agree(a: Given, b: Given, kind: str, tolerance: float) -> bool:
    if kind == "material":
        return material_key(a.text) == material_key(b.text)
    if kind == "number":
        if a.value is None or b.value is None:
            return text_key(a.text) == text_key(b.text)
        if a.low is not None and b.low is not None:
            return _relative(a.low, b.low) <= tolerance and _relative(a.high, b.high) <= tolerance
        return _relative(a.value, b.value) <= tolerance
    return text_key(a.text) == text_key(b.text)


def similarity(a: Given, b: Given, kind: str) -> float:
    if kind == "material":
        return 1.0 if material_key(a.text) == material_key(b.text) else 0.0
    if kind == "number" and a.value is not None and b.value is not None:
        err = _relative(a.value, b.value)
        return next((s for limit, s in STEPS if err <= limit), 0.0)
    return 1.0 if text_key(a.text) == text_key(b.text) else 0.0


def reference_given(rec: ReferenceRecord) -> dict:
    return {k: Given(c.text, c.value, c.low, c.high) for k, c in rec.cells.items()}


@dataclass
class ReaderRecord:
    paper: str
    label: str
    given: dict            # field -> Given (used values only)
    unverified: set        # fields the reader gave but code did not use (not verified, or a conflict)


def reader_records(paper: str, checked: Iterable[R.CheckedRecord], profile: Mapping) -> list[ReaderRecord]:
    out = []
    for rec in checked:
        picks = R.chosen(rec, profile)
        given = {k: Given(p["value"].text, p["value"].value, p["value"].low, p["value"].high, p["value"].tag)
                 for k, p in picks.items() if p["status"] == "used"}
        unverified = {v.field for v in rec.values} - set(given)
        out.append(ReaderRecord(paper, rec.label, given, unverified))
    return out


def match(refs: list[ReferenceRecord], reads: list[ReaderRecord], profile: Mapping) -> list[tuple]:
    """[(reference or None, reader record or None, how)] for one paper."""
    kinds = _kinds(profile)
    anchors = list(profile["scoring"]["anchor_fields"])
    pairs, used_ref, used_read = [], set(), set()
    by_label: dict[str, list[int]] = {}
    for j, r in enumerate(reads):
        by_label.setdefault(label_key(r.label), []).append(j)
    for i, ref in enumerate(refs):
        key = label_key(ref.label)
        js = [j for j in by_label.get(key, []) if j not in used_read] if key else []
        if js:
            pairs.append((ref, reads[js[0]], "label"))
            used_ref.add(i)
            used_read.add(js[0])
    candidates = []
    for i, ref in enumerate(refs):
        if i in used_ref:
            continue
        rg = reference_given(ref)
        for j, rd in enumerate(reads):
            if j in used_read:
                continue
            scores = [similarity(rg[a], rd.given[a], kinds[a]) for a in anchors if a in rg and a in rd.given]
            if len(scores) >= MIN_ANCHORS and sum(scores) / len(scores) >= MIN_SCORE:
                candidates.append((-sum(scores) / len(scores), -len(scores), i, j))
    for _, _, i, j in sorted(candidates):
        if i in used_ref or j in used_read:
            continue
        pairs.append((refs[i], reads[j], "anchors"))
        used_ref.add(i)
        used_read.add(j)
    pairs += [(ref, None, "reference_only") for i, ref in enumerate(refs) if i not in used_ref]
    pairs += [(None, rd, "reader_only") for j, rd in enumerate(reads) if j not in used_read]
    return pairs


@dataclass(frozen=True)
class FieldOutcome:
    paper: str
    reference_row: int | None
    reader_label: str | None
    how: str
    field: str
    outcome: str
    tag: str | None
    unverified_given: bool


def _kinds(profile: Mapping) -> dict:
    return {f["name"]: ("material" if f["role"] == "material" else f["kind"]) for f in profile["fields"]}


def score_pair(ref, rd, how: str, profile: Mapping, tolerance: float) -> list[FieldOutcome]:
    kinds = _kinds(profile)
    rg = reference_given(ref) if ref else {}
    dg = rd.given if rd else {}
    paper = (ref or rd).paper
    out = []
    for name in kinds:
        if name == "sample_label":
            continue  # used for matching only
        a, b = rg.get(name), dg.get(name)
        if a and b:
            outcome = "correct_value" if agree(a, b, kinds[name], tolerance) else "wrong_value"
        elif a:
            outcome = "missing"
        elif b:
            outcome = "extra"
        else:
            outcome = "both_empty"
        out.append(FieldOutcome(paper, ref.row if ref else None, rd.label if rd else None, how, name, outcome,
                                b.tag if b else None, bool(rd and name in rd.unverified)))
    return out


def score(reference: list[ReferenceRecord], read_by_paper: Mapping[str, list[ReaderRecord]], profile: Mapping,
          papers: Iterable[str], tolerance: float | None = None) -> list[FieldOutcome]:
    tol = profile["scoring"]["tolerance_relative"] if tolerance is None else tolerance
    outcomes = []
    for paper in papers:
        refs = [r for r in reference if r.paper == paper]
        for ref, rd, how in match(refs, list(read_by_paper.get(paper, [])), profile):
            outcomes += score_pair(ref, rd, how, profile, tol)
    return outcomes


def metrics(outcomes: Iterable[FieldOutcome]) -> dict:
    c = Counter(o.outcome for o in outcomes)
    correct, wrong, missing, extra = (c[k] for k in ("correct_value", "wrong_value", "missing", "extra"))
    precision = correct / (correct + wrong + extra) if correct + wrong + extra else None
    recall = correct / (correct + wrong + missing) if correct + wrong + missing else None
    f1 = (2 * precision * recall / (precision + recall)) if precision and recall else None
    return {**{k: c[k] for k in OUTCOMES}, "precision": precision, "recall": recall, "f1": f1}


def summarize(outcomes: list[FieldOutcome], profile: Mapping) -> dict:
    groups = profile["scoring"]["field_groups"]
    group_of = {f: g for g, fs in groups.items() for f in fs}
    by = lambda key: {k: metrics([o for o in outcomes if key(o) == k])  # noqa: E731
                      for k in sorted({key(o) for o in outcomes}, key=str)}
    records = Counter(o.how for o in outcomes if o.field == outcomes[0].field) if outcomes else Counter()
    return {"all": metrics(outcomes), "by_group": by(lambda o: group_of.get(o.field)),
            "by_field": by(lambda o: o.field), "by_paper": by(lambda o: o.paper),
            "by_tag": by(lambda o: o.tag or "none"),
            "records": dict(records),
            "unverified_given": sum(o.unverified_given for o in outcomes)}
