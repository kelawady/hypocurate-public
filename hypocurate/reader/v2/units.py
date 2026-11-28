"""Units in version 2 (owner, 2026-11-28, fix 1; decision 3). A unit the frozen Stage A converter
(`reader.values.convert`) reads is used as it reads it. Beyond it:

- a prefixed reciprocal time (µs⁻¹, ms⁻¹, ns⁻¹, "/µs") is converted to s⁻¹;
- a multiplier written after the unit ("s-1 × 10^4", "s^-1 (x10^5)") is applied;
- a power of ten whose caret the text layer lost ("105 s−1" for 10⁵ s⁻¹) is read as that power when the reader itself
  wrote it with a caret; otherwise it is still read so, but labelled "unit unverified" (the paper's text cannot show it);
- a unit code still cannot read keeps its value in the field's unit, labelled "unit unverified" (never a refusal).

Then the plausible range (profile v2): a value outside its field's range is reread in the other units of its printed
unit's group (`unit_reread_groups`); when exactly one reread puts it in range (two units giving the same value,
like km/s and mm/µs, count as one), that value is used, labelled
"unit reinterpreted", with the printed value and unit kept; otherwise it is kept, labelled "outside plausible range".
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Mapping

from hypocurate.reader import values as V

UNIT_UNVERIFIED = "unit unverified"
UNIT_REINTERPRETED = "unit reinterpreted"
OUTSIDE_RANGE = "outside plausible range"

RECIPROCAL_TIME = {"µs": 1e6, "us": 1e6, "ms": 1e3, "ns": 1e9, "ps": 1e12, "s": 1.0}
_RECIP = re.compile(r"^(?:1\s*/\s*|/\s*)?(µs|us|ms|ns|ps)(?:\s*\^?\s*\{?\s*-\s*1\s*\}?)?$")
_RECIP_SLASH = re.compile(r"^(?:1\s*/\s*|/\s*)(µs|us|ms|ns|ps|s)$")
_TRAILING = re.compile(r"^(.*?)\s*[\(\[]?\s*[x×*·]\s*10\s*\^\s*\{?\s*([-+]?\d+)\s*\}?\s*[\)\]]?\s*$")
_LOST_CARET = re.compile(r"^10\s?([1-9]|1[0-2])\s+(.+)$")   # "105 s-1", "10 5 s-1": 10 then a small power, then a unit


@dataclass
class Converted:
    value: V.Parsed | None
    labels: list = field(default_factory=list)
    unit_read: str = ""          # how code read the unit
    printed: tuple | None = None  # (text, unit) as printed, kept when the value was reinterpreted


def _stage_a(p: V.Parsed, unit: str, target: str) -> V.Parsed | None:
    return V.convert(p, unit, target)


def _reciprocal(p: V.Parsed, unit: str, target: str) -> V.Parsed | None:
    if target != "s⁻¹":
        return None
    key = V.unit_key(unit).replace(" ", "").replace("⁻¹", "-1").replace("^", "")
    for rx in (_RECIP, _RECIP_SLASH):
        m = rx.match(key)
        if m:
            return p.scaled(RECIPROCAL_TIME[m.group(1)])
    return None


def read_unit(p: V.Parsed, unit: str | None, target: str, reader_unit: str | None = None) -> Converted:
    """The value in the field's unit, with labels when code could not confirm the unit."""
    unit = (unit or "").strip()
    v = _stage_a(p, unit, target)
    if v is not None:
        return Converted(v, [], unit)
    v = _reciprocal(p, unit, target)
    if v is not None:
        return Converted(v, [], unit)
    m = _TRAILING.match(V.unit_key(unit).replace("−", "-"))
    if m and m.group(1).strip():
        base = read_unit(p, m.group(1).strip(), target)
        if base.value is not None:
            return Converted(base.value.scaled(10.0 ** int(m.group(2))), base.labels, unit)
    m = _LOST_CARET.match(V.unit_key(unit).replace("−", "-"))
    if m:
        rest = read_unit(p, m.group(2), target)
        if rest.value is not None:
            caret_by_reader = bool(reader_unit and re.search(r"10\s*\^\s*\{?\s*" + m.group(1) + r"\b", reader_unit))
            labels = list(rest.labels) + ([] if caret_by_reader else [UNIT_UNVERIFIED])
            return Converted(rest.value.scaled(10.0 ** int(m.group(1))), labels, unit)
    return Converted(p, [UNIT_UNVERIFIED], unit)


def _norm(unit: str) -> str:
    """A unit as the Stage A conversion table writes it (plain digits for powers)."""
    u = V.unit_key(unit).replace("³", "3").replace("²", "2").replace("⁻¹", "-1")
    return re.sub(r"\^\s*\{?\s*(-?\d)\s*\}?", r"\1", u)        # "cm^3" -> "cm3", "s^-1" -> "s-1"


def _key(unit: str) -> str:
    return _norm(unit).replace(" ", "")


def _group_of(unit: str, groups: list) -> list:
    k = _key(unit)
    for g in groups:
        if any(_key(u) == k for u in g):
            return list(g)
    return []


def in_range(value: float, rng) -> bool:
    lo, hi = rng
    return lo <= value <= hi


def check_range(c: Converted, field_name: str, unit: str | None, target: str, text: str, profile: Mapping) -> Converted:
    """Decision 3: an out-of-range value reread in the other units of its printed unit's group."""
    rng = profile["plausible_ranges"].get(field_name)
    if c.value is None or rng is None or in_range(c.value.value, rng):
        return c
    p = V.parse(text)
    fits = []
    for other in _group_of(unit or "", [list(g) for g in profile["unit_reread_groups"]]):
        if _key(other) == _key(unit or ""):
            continue
        r = V.convert(p, _norm(other), _norm(target) if target not in V.CONVERSIONS else target) if p is not None else None
        if r is not None and in_range(r.value, rng):
            fits.append((other, r))
    # rereads in two units that give the same value (km/s and mm/µs) are one reading
    distinct = {}
    for other, r in fits:
        distinct.setdefault(round(r.value, 9), (other, r))
    fits = list(distinct.values())
    if len(fits) == 1:
        other, r = fits[0]
        return Converted(r, sorted(set(c.labels) | {UNIT_REINTERPRETED}), other, (text, unit))
    return Converted(c.value, sorted(set(c.labels) | {OUTSIDE_RANGE}), c.unit_read, c.printed)
