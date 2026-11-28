"""Version 2 records (owner, 2026-11-28): label, don't discard. Built from the reader's saved answer, never changing the
frozen Stage A checks (`reader/records.py`).

- `check`: every value the reader gave, checked by version 2's quote search (`v2/quotes.py`), unit reading and plausible
  range (`v2/units.py`), and kept with its labels. Only values that cannot be data are unusable: an unknown field, a
  source tag outside the profile's, or a number that cannot be parsed.
- `choose`: per field, the value used: a per-shot value over a series value first (decision 2b, ahead of the source
  priority; owner, 2026-11-28), then the profile's source priority, then its other conflict preferences
  (decision 2); every other candidate stays, labelled `alternate`. Two same-kind candidates that no preference settles:
  the first is used and both are labelled `conflict`.
- `derive`: values computed by a named formula (`reader.formulas.LIBRARY`): the plain acoustic spall strength from a
  pullback, a density and a bulk sound speed, and the pullback back-calculated from a stated spall strength. Each is
  tagged "calculated", labelled `derived`, carries the labels of every input (owner: inherited labels), and its formula
  and inputs. Code does the arithmetic.
"""
from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass, field
from typing import Mapping

from hypocurate import profiles as P
from hypocurate.reader import formulas as F
from hypocurate.reader import values as V
from hypocurate.reader.v2 import quotes as Q
from hypocurate.reader.v2 import reference as RF
from hypocurate.reader.v2 import units as U

ALTERNATE, CONFLICT, DERIVED = "alternate", "conflict", "derived"
RANGE_MIDPOINT, SERIES = "range midpoint", "series value"
REFERENCE_VALUE = "reference value"
REFERENCE_TAG = "reference"          # not a paper's value: ranked below every source tag, used only for an empty field
REFERENCE_FIELDS = ("initial_density", "bulk_sound_speed")
METHOD_CORRECTED, METHOD_TWO_SPEEDS = "method: corrected", "method: two sound speeds"
# words in a spall strength's quote or location that say its method was not the plain acoustic form
_CORRECTED = re.compile(r"correct|romanchenko|r\s*&\s*s\b|\bdelta\b|δ", re.IGNORECASE)
_TWO_SPEEDS = re.compile(r"two[- ]sound|1\s*\+\s*c[_ ]?l\s*/\s*c[_ ]?b|c_?l\s*/\s*c_?[b0]", re.IGNORECASE)


@dataclass
class Value2:
    field: str
    text: str
    unit: str
    tag: str
    page: int | None
    location: str
    quote: str | None
    figure: str | None
    status: str = "usable"            # usable | unknown_field | tag_not_allowed | not_readable | not_carried
    value: float | None = None        # in the profile's unit (a range's midpoint)
    low: float | None = None
    high: float | None = None
    labels: list = field(default_factory=list)
    reason: str = ""
    printed: tuple | None = None      # (text, unit) as printed, when the unit was reinterpreted
    measurement: dict | None = None
    formula: str | None = None
    inputs: dict | None = None
    reference: dict | None = None     # Marsh entry, page and how the material matched (exact name or mapped)

    @property
    def candidate(self) -> bool:
        """It can be the value used: data, and not outside its plausible range (decision 3)."""
        return self.status == "usable" and U.OUTSIDE_RANGE not in self.labels

    def as_dict(self) -> dict:
        return asdict(self)


def _method_labels(v: Value2) -> list:
    if v.field != "spall_strength":
        return []
    words = f"{v.quote or ''} {v.location or ''}"
    if _TWO_SPEEDS.search(words):
        return [METHOD_TWO_SPEEDS]
    if _CORRECTED.search(words):
        return [METHOD_CORRECTED]
    return []


def check(raw: Mapping, profile: Mapping, located: Q.Located) -> Value2:
    fields = {f["name"]: f for f in profile["fields"]}
    v = Value2(raw.get("field", ""), str(raw.get("text", "")), str(raw.get("unit", "") or ""), raw.get("tag", ""),
               raw.get("page"), str(raw.get("location", "")), raw.get("quote"), raw.get("figure"),
               measurement=raw.get("measurement"))
    f = fields.get(v.field)
    if f is None:
        v.status = "unknown_field"
        return v
    if raw.get("v2_status"):                    # set apart by the version 2 answers (a series value not carried)
        v.status, v.labels = raw["v2_status"], sorted(set(raw.get("labels", [])))
        return v
    if v.tag not in P.SOURCE_TAGS:
        v.status = "tag_not_allowed"
        return v
    labels = set(raw.get("labels", []))
    number = f["kind"] == "number"
    if v.tag in ("stated", "calculated") and not raw.get("measurement"):
        qc = Q.check(located, v.quote, v.text, number)
        labels |= set(qc.labels)
        v.reason = qc.reason
    elif v.tag in ("figure", "figure_by_eye") and not (v.figure and v.measurement):
        labels.add(Q.UNVERIFIED)
        v.reason = "a figure value without its figure and measurement record"
    if number:
        parsed = V.parse(v.text)
        if parsed is None:
            v.status = "not_readable"
            v.labels = sorted(labels)
            return v
        c = U.read_unit(parsed, v.unit or None, f["unit"], v.unit or None)
        c = U.check_range(c, v.field, v.unit, f["unit"], v.text, profile)
        labels |= set(c.labels)
        v.value, v.low, v.high, v.printed = c.value.value, c.value.low, c.value.high, c.printed
        if c.value.low is not None and c.value.high is not None and c.value.low != c.value.high:
            labels.add(RANGE_MIDPOINT)
    labels |= set(_method_labels(v))
    v.labels = sorted(labels)
    return v


def _agree(a: Value2, b: Value2, tol: float) -> bool:
    if a.value is None or b.value is None:
        return V.normalize(a.text) == V.normalize(b.text)
    if a.value == b.value:
        return True
    return abs(a.value - b.value) <= tol * min(abs(a.value), abs(b.value))   # as Stage A


def _prefer(cands: list, tol: float) -> tuple:
    """(the value used, the others) among candidates of the best tag that disagree (decision 2, in order a, b, c, f;
    d and e are settled by the source priority before this)."""
    def split(keep):
        top = [c for c in cands if keep(c)]
        return top if top and len(top) < len(cands) else None
    for keep in (lambda c: not any(l.startswith("method: ") for l in c.labels),     # (a) acoustic over other methods
                 lambda c: SERIES not in c.labels,                                    # (b) per shot over a series value
                 lambda c: "table" in (c.location or "").lower()):                    # (c) a table over the text
        top = split(keep)
        if top is not None and all(_agree(top[0], c, tol) for c in top[1:]):
            return top[0], [c for c in cands if c is not top[0]], False
    return cands[0], cands[1:], True                                                   # (f) the first; both "conflict"


def _per_shot_first(cands: list, tol: float) -> list:
    """Decision 2b ahead of 2d (owner, 2026-11-28, as the locked profile lists them): when a value stated once for a
    series disagrees with a per-shot value, of any tag (a derived one included), the per-shot values are the pool the
    source priority chooses from; the series value stays, labelled `alternate`."""
    shot = [c for c in cands if SERIES not in c.labels]
    series = [c for c in cands if SERIES in c.labels]
    if shot and series and any(not _agree(s, c, tol) for s in series for c in shot):
        return shot
    return cands


def choose(values: list, profile: Mapping) -> dict:
    """{field: value used}; every other candidate of the field is labelled `alternate` (and `conflict` for case f)."""
    order = list(profile["source_priority"]) + [REFERENCE_TAG]
    tol = profile["scoring"]["tolerance_relative"]
    by_field: dict[str, list] = {}
    for v in values:
        if v.candidate:
            by_field.setdefault(v.field, []).append(v)
    used = {}
    for name, cands in by_field.items():
        pool = _per_shot_first(cands, tol)
        best = min(order.index(c.tag) for c in pool)
        top = [c for c in pool if order.index(c.tag) == best]
        if all(_agree(top[0], c, tol) for c in top[1:]):
            chosen, others, conflict = top[0], [], False
        else:
            chosen, others, conflict = _prefer(top, tol)
        used[name] = chosen
        for c in cands:
            if c is chosen:
                if conflict:
                    c.labels = sorted(set(c.labels) | {CONFLICT})
                continue
            if not _agree(chosen, c, tol):
                in_conflict = conflict and any(c is o for o in others)
                c.labels = sorted(set(c.labels) | {ALTERNATE} | ({CONFLICT} if in_conflict else set()))
    return used


def _inherit(*inputs: Value2) -> list:
    out = {DERIVED}
    for i in inputs:
        out |= {l for l in i.labels if l not in (ALTERNATE, CONFLICT)}
    return sorted(out)


def _derived(field_name: str, value: float, unit: str, formula: str, inputs: dict, labels: list, location: str) -> Value2:
    return Value2(field_name, f"{value:.10g}", unit, "calculated", None, location, None, None, "usable", value,
                  labels=labels, formula=formula, inputs={k: v.value for k, v in inputs.items()})


def derive(used: Mapping, profile: Mapping) -> list:
    """Derived candidates for one record from its used values (owner, fix 4): never replacing a value; the profile's
    source priority and preferences then decide between a derived value and any other."""
    units = {f["name"]: f["unit"] for f in profile["fields"]}
    allowed = set(profile["reading"]["formulas"])
    out = []
    rho, cb = used.get("initial_density"), used.get("bulk_sound_speed")
    du, sp = used.get("spall_pullback_velocity"), used.get("spall_strength")
    if "spall_acoustic" in allowed and rho and cb and du and None not in (rho.value, cb.value, du.value):
        val = F.LIBRARY["spall_acoustic"].compute({"initial_density": rho.value, "bulk_sound_speed": cb.value,
                                                    "spall_pullback_velocity": du.value})["spall_strength"]
        out.append(_derived("spall_strength", val, units["spall_strength"], "spall_acoustic",
                            {"initial_density": rho, "bulk_sound_speed": cb, "spall_pullback_velocity": du},
                            _inherit(rho, cb, du), "derived: plain acoustic form"))
    if rho and cb and sp and not du and None not in (rho.value, cb.value, sp.value) and \
            not any(l.startswith("method: ") for l in sp.labels):
        # the back-calculation of the acoustic form: Δu = 2σ / (ρ c_B)
        val = 2 * sp.value / (rho.value * F.G_CM3_TO_KG_M3 * cb.value * F.PA_TO_GPA)
        out.append(_derived("spall_pullback_velocity", val, units["spall_pullback_velocity"],
                            "spall_acoustic (back-calculated)",
                            {"initial_density": rho, "bulk_sound_speed": cb, "spall_strength": sp},
                            _inherit(rho, cb, sp), "derived: acoustic form back-calculated"))
    return [d for d in out if math.isfinite(d.value)]


def references(used: Mapping, values: list, profile: Mapping) -> list:
    """Marsh values for the reference fields the paper leaves empty (decision 4 and the owner's mapping rule)."""
    empty = [f for f in REFERENCE_FIELDS if f not in used and not any(v.field == f and v.candidate for v in values)]
    material = used.get("material")
    if not empty or material is None:
        return []
    others = [v.text for v in values if v.field in ("material", "synthesis_method", "treatment") and v.status == "usable"]
    m = RF.match(material.text, others, profile)
    if m is None:
        return []
    units = {f["name"]: f["unit"] for f in profile["fields"]}
    out = []
    for f, (text, unit, page) in RF.values_for(m, profile).items():
        if f not in empty:
            continue
        conv = V.convert(V.parse(text), unit, units[f])
        note = (f"Marsh (1980), {m.marsh_name}, p. {page}" + ("" if m.kind == RF.EXACT else
                f"; mapped: a commercially pure grade ({m.element} {m.purity:g}%) to {m.marsh_name}"))
        out.append(Value2(f, text, unit, REFERENCE_TAG, page, note, None, None, "usable", conv.value,
                          labels=[REFERENCE_VALUE], reason=note,
                          reference={"marsh_name": m.marsh_name, "page": page, "match": m.kind,
                                     "element": m.element, "purity": m.purity, "purity_text": m.purity_text}))
    return out


@dataclass
class Record2:
    index: int
    label: str
    values: list = field(default_factory=list)       # every value, checked and labelled, derived ones included
    used: dict = field(default_factory=dict)         # field -> the Value2 used
    seen_only_in_figures: list = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"index": self.index, "label": self.label, "seen_only_in_figures": list(self.seen_only_in_figures),
                "values": [v.as_dict() for v in self.values],
                "used": {k: self.values.index(v) for k, v in self.used.items()}}


def assemble(index: int, label: str, raw_values: list, profile: Mapping, located: Q.Located,
             seen_only_in_figures=()) -> Record2:
    """One record: every value checked; the value used per field; derived values added, then the choice made again
    so that the source priority and preferences decide between a derived value and the others. One pass of
    derivation only (a derived value is never an input to another)."""
    values = [check(r, profile, located) for r in raw_values]
    first = choose(values, profile)
    refs = references(first, values, profile)
    if refs:
        values += refs
        first = choose(values, profile)
    derived = derive(first, profile)
    if derived:
        for v in values:   # the first choice's labels are recomputed with the derived values among the candidates
            v.labels = sorted(set(v.labels) - {ALTERNATE, CONFLICT})
        values += derived
    used = choose(values, profile) if derived else first
    return Record2(index, label, values, used, list(seen_only_in_figures))


def assemble_saved(records: list, extras: list, profile: Mapping, located: Q.Located) -> list:
    """Version 2 records from a saved reading (Stage A's shape: the text reading, plus any values the formula and
    figure passes appended) and the version 2 text reading's answers (`v2/read.extras`), which line up with the text
    reading's records and values by position. Appended values have no version 2 answers."""
    from hypocurate.reader.v2 import read as RD2
    out = []
    for i, r in enumerate(records):
        rx = extras[i] if i < len(extras) else {}
        raws = []
        for j, v in enumerate(r.values):
            raw = dict(vars(v)) if not isinstance(v, Mapping) else dict(v)
            vx = rx.get("values", [])[j] if j < len(rx.get("values", [])) else None
            if vx is not None:
                labels, status = RD2.labels_for(raw, vx, rx)
                raw["labels"] = labels
                if status:
                    raw["v2_status"] = status
            raws.append(raw)
        out.append(assemble(r.index, r.label, raws, profile, located, r.seen_only_in_figures))
    return out
