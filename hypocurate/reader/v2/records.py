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
# owner, 2026-11-28 (decision 4 after round 1): a strain rate from a trace's average slope (peak to pullback minimum)
# is recorded with this label and left out of plan v2.1's primary set; the steepest measured slope carries none
AVERAGE_SLOPE = "average slope"
ADDED_AFTER_READING = "added_after_reading"   # a raw value's mark: not one of the reading's own values
REFERENCE_TAG = "reference"          # not a paper's value: ranked below every source tag, used only for an empty field
REFERENCE_FIELDS = ("initial_density", "bulk_sound_speed")
# profile v2.1 record rule (owner, 2026-11-28, at the plan v2.1 lock): a shot the paper gives no temperature for, in a
# paper that states initial temperatures only for specific named shots, is assumed at room temperature
ASSUMED_TAG = "assumed"
ASSUMED_ROOM = "assumed room temperature"
METHOD_CORRECTED, METHOD_TWO_SPEEDS = "method: corrected", "method: two sound speeds"
FORMULA_METHOD = {"spall_acoustic_corrected": (METHOD_CORRECTED,), "spall_two_sound_speed": (METHOD_TWO_SPEEDS,)}
# A bare power of ten followed by a unit ("10^4 s^-1", "10^{6} s^{-1}", "10^5/s"): Stage A's parser (frozen) reads it
# as 10 (owner, 2026-11-28, decision 6 after round 1: fixed in version 2 only)
_BARE_POWER_UNIT = re.compile(r"^\s*(?:~|≈|about\s+)?10\s*\^\s*\{?\s*([-+−]?\d+)\s*\}?\s*(\S.*)$")
# A range in brackets sharing one power of ten ("(0.13–1.5)×10^6 s^-1"): neither parser reads it; version 2 removes
# the brackets and reads "0.13–1.5 ×10^6 s^-1" (a bug found in development round 2, 2026-11-28: Paper 13)
_BRACKETED_RANGE = re.compile(r"^\s*\(\s*(\d[\d.]*\s*[–\-−]\s*\d[\d.]*)\s*\)\s*([×xX*]\s*10\b.*)$")


def parse_value(text: str) -> tuple:
    """(Parsed or None, the unit written after a bare power of ten or None)."""
    m = _BARE_POWER_UNIT.match(text or "")
    if m:
        return V.Parsed(10.0 ** int(m.group(1).replace("−", "-"))), m.group(2).strip()
    m = _BRACKETED_RANGE.match(text or "")
    if m:
        return V.parse(f"{m.group(1)} {m.group(2)}"), None
    return V.parse(text), None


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
    group_size: int | None = None     # a series value: how many of the paper's records carry the same statement
    # a derived value: False when an input is a value the paper prints for this shot (the value is the shot's own),
    # True otherwise (every input a series value or a figure reading); it inherits its inputs' labels either way
    # (owner, 2026-11-28, before the freeze: a value derived from a figure reading does not outrank a printed series
    # value)
    series_inputs_only: bool | None = None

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
    if v.tag not in P.SOURCE_TAGS and not (v.tag == ASSUMED_TAG and ASSUMED_ROOM in raw.get("labels", [])
                                           and raw.get("quote") is None):
        v.status = "tag_not_allowed"
        return v
    labels = set(raw.get("labels", []))
    v.group_size = raw.get("series_group_size")
    number = f["kind"] == "number"
    if v.tag in ("stated", "calculated") and not raw.get("measurement"):
        qc = Q.check(located, v.quote, v.text, number)
        labels |= set(qc.labels)
        v.reason = qc.reason
    elif v.tag in ("figure", "figure_by_eye") and not (v.figure and v.measurement):
        labels.add(Q.UNVERIFIED)
        v.reason = "a figure value without its figure and measurement record"
    if number:
        parsed, unit_in_text = parse_value(v.text)
        if parsed is None:
            v.status = "not_readable"
            v.labels = sorted(labels)
            return v
        if unit_in_text and not v.unit:
            v.unit = unit_in_text
        c = U.read_unit(parsed, v.unit or None, f["unit"], v.unit or None)
        c = U.check_range(c, v.field, v.unit, f["unit"], f"{parsed.value:.12g}" if unit_in_text else v.text, profile)
        labels |= set(c.labels)
        v.value, v.low, v.high, v.printed = c.value.value, c.value.low, c.value.high, c.printed
        if c.value.low is not None and c.value.high is not None and c.value.low != c.value.high:
            labels.add(RANGE_MIDPOINT)
    formula = (raw.get("measurement") or {}).get("formula") if v.tag == "calculated" else None
    if formula:                                  # computed by a named formula (Stage A's formula pass): derived
        v.formula = formula
        labels.add(DERIVED)
        labels |= set(FORMULA_METHOD.get(formula, ()))
    else:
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
                 lambda c: not is_series(c),                                          # (b) per shot over a series value
                 lambda c: "table" in (c.location or "").lower()):                    # (c) a table over the text
        top = split(keep)
        if top is not None and all(_agree(top[0], c, tol) for c in top[1:]):
            return top[0], [c for c in cands if c is not top[0]], False
    return cands[0], cands[1:], True                                                   # (f) the first; both "conflict"


def _per_shot_first(cands: list, tol: float) -> list:
    """Decision 2b ahead of 2d (owner, 2026-11-28, as the locked profile lists them): when a value stated once for a
    series disagrees with a per-shot value, of any tag (a derived one included), the per-shot values are the pool the
    source priority chooses from; the series value stays, labelled `alternate`."""
    shot = [c for c in cands if not is_series(c)]
    series = [c for c in cands if is_series(c)]
    if shot and series and any(not _agree(s, c, tol) for s in series for c in shot):
        return shot
    return cands


def _reported_first(top: list, tol: float) -> list:
    """Decision 2d within one tag: a value the paper reports (stated, or read from its own plot) over a value code
    derives, when they disagree."""
    rep = [c for c in top if DERIVED not in c.labels]
    der = [c for c in top if DERIVED in c.labels]
    if rep and der and any(not _agree(a, b, tol) for a in rep for b in der):
        return rep
    return top


def _narrower_series_first(pool: list, tol: float) -> list:
    """Profile v2.1 (owner, 2026-11-28): when series values of one field disagree, the one stated for the narrower
    group (carried by fewer of the paper's records) wins; the others stay, labelled `alternate`."""
    series = [c for c in pool if SERIES in c.labels and c.group_size]
    if len(series) < 2 or all(_agree(series[0], c, tol) for c in series[1:]):
        return pool
    m = min(c.group_size for c in series)
    if all(c.group_size == m for c in series):
        return pool
    return [c for c in pool if not (SERIES in c.labels and c.group_size and c.group_size > m)]


def narrower_series_enabled(profile: Mapping) -> bool:
    return any(x.get("kind") == "narrower_series" for x in profile.get("conflict_preferences", []))


NOT_STRICTLY = "not strictly the field"


def not_strictly_last_enabled(profile: Mapping) -> bool:
    return any(x.get("kind") == "not_strictly_last" for x in profile.get("conflict_preferences", []))


def _not_strictly_last(cands: list) -> list:
    """Profile v2.1 (owner, 2026-11-28, decision 6 after round 1): a value labelled `not strictly the field` (carried
    or inherited) is used only when the field has no other candidate; otherwise the others are the pool and it stays,
    labelled `alternate` when it disagrees with the one used."""
    others = [c for c in cands if NOT_STRICTLY not in c.labels]
    return others if others else cands


def choose(values: list, profile: Mapping, admit_outside_range: bool = False) -> dict:
    """{field: value used}; every other candidate of the field is labelled `alternate` (and `conflict` for case f).
    A value outside its plausible range is a candidate only when the caller admits it (plan v2's sensitivity set)."""
    order = list(profile["source_priority"]) + [REFERENCE_TAG, ASSUMED_TAG]
    tol = profile["scoring"]["tolerance_relative"]
    narrower = narrower_series_enabled(profile)
    strict_last = not_strictly_last_enabled(profile)
    by_field: dict[str, list] = {}
    for v in values:
        if v.candidate or (admit_outside_range and v.status == "usable" and v.value is not None):
            by_field.setdefault(v.field, []).append(v)
    used = {}
    for name, cands in by_field.items():
        pool = _not_strictly_last(cands) if strict_last else cands
        pool = _per_shot_first(pool, tol)
        if narrower:
            pool = _narrower_series_first(pool, tol)
        best = min(order.index(c.tag) for c in pool)
        top = _reported_first([c for c in pool if order.index(c.tag) == best], tol)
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


RANKS = ("stated", "calculated", "figure", "figure_by_eye", REFERENCE_TAG, ASSUMED_TAG)


def derived_tag(inputs) -> str:
    """A derived value ranks with its weakest input, and never above "calculated": from stated inputs "calculated",
    from a figure reading "figure" (or "figure_by_eye"), from a reference value "reference" (owner's rule that a
    reference value is used only when the paper gives none)."""
    return RANKS[max([1] + [RANKS.index(i.tag) for i in inputs if i.tag in RANKS])]


def _derived(field_name: str, value: float, unit: str, formula: str, inputs: dict, labels: list, location: str) -> Value2:
    return Value2(field_name, f"{value:.10g}", unit, derived_tag(inputs.values()), None, location, None, None,
                  "usable", value, labels=labels, formula=formula, inputs={k: v.value for k, v in inputs.items()},
                  series_inputs_only=all(SERIES in i.labels or i.tag not in PRINTED_TAGS for i in inputs.values()))


PRINTED_TAGS = ("stated", "calculated")   # a value the paper prints (or code calculates from printed values)


def is_series(v: Value2) -> bool:
    """A series value for the conflict preferences (per shot over series; owner, decision 2b: "of any tag, a derived
    one included"): labelled `series value`, unless it is derived from a value the paper prints for this shot."""
    return SERIES in v.labels and v.series_inputs_only is not False


def derive(used: Mapping, profile: Mapping, candidates: list | None = None) -> list:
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
    trace = next((v for v in ([du] if du else []) + list(candidates or [])
                  if v is not None and v.field == "spall_pullback_velocity" and v.candidate
                  and (v.measurement or {}).get("unloading_from")), None)
    m = (trace.measurement or {}) if trace else {}
    if "strain_rate_from_unloading" in allowed and cb and cb.value and m.get("unloading_from"):
        # a strain rate from a trace's unloading, by the library's named formula (either of its two input sets)
        args = ({"unloading_slope": m["unloading_slope"]} if m.get("unloading_slope") else
                {"unloading_velocity_drop": m["unloading_velocity_drop"], "unloading_duration": m["unloading_duration"]})
        val = F.LIBRARY["strain_rate_from_unloading"].compute({"bulk_sound_speed": cb.value, **args})["strain_rate"]
        labels = _inherit(cb, trace) + ([] if m.get("unloading_slope") else [AVERAGE_SLOPE])
        d = _derived("strain_rate", val, units["strain_rate"], "strain_rate_from_unloading",
                     {"bulk_sound_speed": cb, "spall_pullback_velocity": trace}, sorted(set(labels)),
                     f"derived: unloading of the trace ({m['unloading_from']})")
        d.inputs.update(args)
        out.append(d)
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
    possible_duplicate: bool = False                 # a new record made from a figure point (fix 5)

    def as_dict(self) -> dict:
        return {"index": self.index, "label": self.label, "seen_only_in_figures": list(self.seen_only_in_figures),
                "possible_duplicate": self.possible_duplicate, "values": [v.as_dict() for v in self.values],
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
    derived = derive(first, profile, values)
    if derived:
        for v in values:   # the first choice's labels are recomputed with the derived values among the candidates
            v.labels = sorted(set(v.labels) - {ALTERNATE, CONFLICT})
        values += derived
    used = choose(values, profile) if derived else first
    # a possible duplicate is decided by how the record was made: every value it came in with carries the label
    # (values code adds later, such as a reference value, do not; owner, 2026-11-28, round 1 finding 3)
    # (after round 2, 2026-11-28, a bug: values added after the reading, such as the formula pass's calculated values
    # and a figure point completing the record, marked `added_after_reading`, do not count either)
    given = [r for r in raw_values if not r.get(ADDED_AFTER_READING)]
    dup = bool(given) and all("possible duplicate" in r.get("labels", []) for r in given)
    return Record2(index, label, values, used, list(seen_only_in_figures), dup)


def base_raws(records: list, extras: list) -> list:
    """[(index, label, raw values with their version 2 labels, seen only in figures)] from a saved reading and the
    version 2 text reading's answers, which line up by position (appended values have none)."""
    from hypocurate.reader.v2 import read as RD2
    out = []
    for i, r in enumerate(records):
        rx = extras[i] if i < len(extras) else {}
        xs = rx.get("values", [])
        raws = []
        for j, v in enumerate(r.values):
            raw = dict(vars(v)) if not isinstance(v, Mapping) else dict(v)
            if j < len(xs):
                labels, status = RD2.labels_for(raw, xs[j], rx)
                raw["labels"] = sorted(set(raw.get("labels", [])) | set(labels))
                if status:
                    raw["v2_status"] = status
            else:                                # appended to the reading's values (Stage A's formula pass)
                raw[ADDED_AFTER_READING] = True
            raws.append(raw)
        out.append((r.index, r.label, raws, list(r.seen_only_in_figures)))
    _series_by_repetition(out)
    _series_group_sizes(out)
    return out


def _series_by_repetition(rows: list) -> None:
    """Scope decided by the quote (owner, 2026-11-28, before the freeze; a bug): when the same quote supports the same
    value of a field on two or more of the paper's records, that value is a series value, whatever scope the reading
    gave it. A value quoted for one record keeps the reading's scope. Only the reading's own values count."""
    key = lambda raw: (raw.get("field"), V.normalize(str(raw.get("text", ""))), V.normalize(str(raw.get("quote") or "")))  # noqa: E731
    seen: dict = {}
    for i, (_, _, raws, _) in enumerate(rows):
        for x in raws:
            if x.get("quote") and not x.get(ADDED_AFTER_READING):
                seen.setdefault(key(x), set()).add(i)
    for _, _, raws, _ in rows:
        for x in raws:
            if x.get("quote") and not x.get(ADDED_AFTER_READING) and len(seen[key(x)]) >= 2:
                x["labels"] = sorted(set(x.get("labels", [])) | {SERIES})


def _series_group_sizes(rows: list) -> None:
    """Each series value's group: how many of the paper's records carry the same statement (field, text, quote)."""
    key = lambda raw: (raw.get("field"), V.normalize(str(raw.get("text", ""))), V.normalize(str(raw.get("quote") or "")))  # noqa: E731
    count: dict = {}
    for _, _, raws, _ in rows:
        for k in {key(x) for x in raws if SERIES in x.get("labels", [])}:
            count[k] = count.get(k, 0) + 1
    for _, _, raws, _ in rows:
        for x in raws:
            if SERIES in x.get("labels", []):
                x["series_group_size"] = count[key(x)]


def with_figures(base: list, items: list) -> list:
    """The base records with each figure item added (owner, fix 5): an item matched to exactly one record completes
    it; any other becomes a new record labelled `possible duplicate`, carrying the values its material's series states
    once (`series value`) from a record of that material; nothing else is copied from another record."""
    from hypocurate.scoring.profile_score import material_key
    out = [(i, lab, list(raws), seen) for i, lab, raws, seen in base]
    by_index = {i: k for k, (i, _, _, _) in enumerate(out)}
    nxt = max([i for i, *_ in out], default=-1) + 1
    mats = [(i, next((r["text"] for r in raws if r.get("field") == "material"), "")) for i, _, raws, _ in base]
    one_material = len({material_key(m) for _, m in mats if m}) == 1
    for it in items:
        if it.record is not None and it.record in by_index:
            out[by_index[it.record]][2].extend({**v, ADDED_AFTER_READING: True} for v in it.values)
            continue
        words = set(material_key(it.series).split())
        same = [i for i, m in mats if m and words & set(material_key(m).split())] or \
            ([i for i, m in mats if m] if one_material else [])
        carried = []
        if same:
            src = out[by_index[same[0]]][2]
            carried = [{**r, "labels": sorted(set(r.get("labels", [])) | {"possible duplicate"})}
                       for r in src if "series value" in r.get("labels", []) and not r.get("v2_status")]
            if not any(r.get("field") == "material" for r in carried):
                carried += [{**r, "labels": sorted(set(r.get("labels", [])) | {"possible duplicate"})}
                            for r in src if r.get("field") == "material"][:1]
        elif it.series:
            carried = [{"field": "material", "text": it.series, "unit": "", "tag": "figure", "page": None,
                        "location": f"figure {it.figure}, legend", "quote": None, "figure": it.figure,
                        "measurement": {"kind": "legend", "series": it.series}, "labels": ["possible duplicate"]}]
        out.append((nxt, f"{it.figure}: {it.source}", carried + list(it.values), []))
        nxt += 1
    return out


def assume_room_temperature(rows: list, paper_info: Mapping, profile: Mapping) -> int:
    """Profile v2.1's record rule (owner, 2026-11-28): when a paper states an initial temperature only for specific
    named shots, each record it gives no temperature for gets the rule's value (295 K), tag "assumed", label
    `assumed room temperature`. The paper ties its non-ambient tests to named shots when it reports none, or when a
    record carries a stated temperature outside the room-temperature band. It does not apply when the paper reports a
    non-ambient test but no record carries such a temperature (a heated or cooled series not assigned to shots).
    Returns how many records got the value. A no-op without the rule in the profile."""
    rule = profile.get("record_rules", {}).get("assumed_room_temperature")
    if not rule:
        return 0
    lo, hi = rule["band"]
    temps = {}
    for i, _, raws, _ in rows:
        for x in raws:
            if x.get("field") == "initial_temperature" and not x.get("v2_status"):
                parsed, unit_in_text = parse_value(str(x.get("text", "")))
                conv = V.convert(parsed, x.get("unit") or unit_in_text or "K", "K") if parsed else None
                if conv is not None:
                    temps.setdefault(i, []).append(conv.value)
    if not temps:
        return 0
    off_band = any(not lo <= t <= hi for ts in temps.values() for t in ts)
    if (paper_info or {}).get("non_ambient_tests") == "yes" and not off_band:
        return 0
    n = 0
    for i, _, raws, _ in rows:
        if i in temps:
            continue
        raws.append({"field": "initial_temperature", "text": f"{rule['value']:g}", "unit": rule["unit"],
                     "tag": ASSUMED_TAG, "page": None, "location": "assumed: the paper states initial temperatures "
                     "only for specific named shots", "quote": None, "figure": None, "labels": [ASSUMED_ROOM]})
        n += 1
    return n


def assemble_all(rows: list, profile: Mapping, located: Q.Located) -> list:
    return [assemble(i, label, raws, profile, located, seen) for i, label, raws, seen in rows]


def assemble_saved(records: list, extras: list, profile: Mapping, located: Q.Located) -> list:
    """Version 2 records from a saved reading and the version 2 text reading's answers (`base_raws`)."""
    return assemble_all(base_raws(records, extras), profile, located)
