"""Values as written, parsed and converted by code (Stage A reader).

`parse(text)` reads a value as a paper writes it: a number, an uncertainty ("3.2 ± 0.1"; the bracket form "3.2(1)" is
not read and gives 3.2 alone), a range ("0.8–1.1"), a bound ("< 0.05", "≥ 2"), and powers of ten ("1.2 × 10^5",
"1.2×10⁵", "10^6", "1.2e5", "(1.2 ± 0.1) × 10^5"). It
returns None when the text holds no single readable value; nothing is guessed.

`convert(value, unit_as_written, target_unit)` converts to the profile's unit with the factors in `CONVERSIONS`, or
returns None when the unit is not known (the value is then kept with the status `unit_not_convertible`).

`normalize(text)` is the text both a quote and the paper are reduced to before a quote is looked up.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

SUPERSCRIPT = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
DASHES = re.compile(r"[‐‑‒–—―−﹘﹣－]")


@dataclass(frozen=True)
class Parsed:
    value: float           # the central value (the midpoint of a range; the bound itself for a bound)
    uncertainty: float | None = None
    low: float | None = None   # a range's ends
    high: float | None = None
    bound: str | None = None   # "<", "<=", ">", ">=" for a bound

    def scaled(self, factor: float, offset: float = 0.0) -> "Parsed":
        f = lambda x: None if x is None else x * factor + offset  # noqa: E731
        return Parsed(f(self.value), None if self.uncertainty is None else self.uncertainty * abs(factor),
                      f(self.low), f(self.high), self.bound)


_NUM = r"[-+]?(?:\d+(?:[.,]\d+)?|\.\d+)"
_POW = r"(?:\s*[x×*·]\s*10\s*\^\s*\{?\s*([-+]?\d+)\s*\}?|[eE]([-+]?\d+))?"
NUMBER = re.compile(rf"({_NUM}){_POW}")
BARE_POWER = re.compile(r"^10\s*\^\s*\{?\s*([-+]?\d+)\s*\}?$")
SUPERSCRIPT_RUN = re.compile(r"[⁻⁺]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+")


def _clean(text: str) -> str:
    # A power of ten needs an explicit caret: superscripts become "^digits" first (NFKC would turn them into plain
    # digits, and "10⁶" would read as 106, "2×10⁰" as 2×100).
    t = SUPERSCRIPT_RUN.sub(lambda m: "^" + m.group().translate(SUPERSCRIPT), text)
    t = unicodedata.normalize("NFKC", t)
    t = DASHES.sub("-", t).replace(" ", " ").replace(" ", " ")
    return re.sub(r"\s+", " ", t).strip()


def _number(m: re.Match) -> float:
    base = float(m.group(1).replace(",", "."))
    exp = m.group(2) or m.group(3)
    return base * 10 ** int(exp) if exp else base


APPROXIMATELY = re.compile(r"^(?:approximately|approx\.?|about|around|ca\.?|circa|nearly|~|∼|≈|≃)\s*", re.IGNORECASE)


def strip_approximation(text: str) -> str:
    """"approximately 391", "∼200", "≈ 2.1": the value as written without the approximation (it is read as the value;
    the text as written keeps the word)."""
    return APPROXIMATELY.sub("", _clean(str(text or "")))


def parse(text: str | None) -> Parsed | None:
    if text is None:
        return None
    t = strip_approximation(str(text))
    if not t:
        return None
    grouped = re.match(r"^\((.+)\)\s*[x×*·]\s*10\s*\^?\s*\{?\s*([-+]?\d+)\s*\}?$", t)
    if grouped:  # "(1.2 ± 0.1) × 10^5": the power applies to everything inside the brackets
        inner = parse(grouped.group(1))
        return None if inner is None else inner.scaled(10.0 ** int(grouped.group(2)))
    if BARE_POWER.match(t):
        return Parsed(10.0 ** int(BARE_POWER.match(t).group(1)))
    bound = None
    m = re.match(r"^(<=|>=|≤|≥|<|>)\s*", t)
    if m:
        sym = {"≤": "<=", "≥": ">="}.get(m.group(1), m.group(1))
        bound = sym
        t = t[m.end():]
    nums = list(NUMBER.finditer(t))
    if not nums or nums[0].start() != 0:  # a value starts with its number (a unit or a word alone is not a value)
        return None
    first = _number(nums[0])
    rest = t[nums[0].end():].strip()
    if re.match(r"^[x×*·]\s*10(?!\s*\^)", rest):  # "1.2 x 10-3": a power whose caret was lost; not guessed
        return None
    if rest.startswith("±") or rest.startswith("+/-") or rest.startswith("+-"):
        if len(nums) >= 2 and bound is None:
            unc = abs(_number(nums[1]))
            return Parsed(first, unc)
        return None
    if len(nums) >= 2 and bound is None and re.match(r"^\s*(-|to)\s*", rest) and nums[1].start() - nums[0].end() <= 5:
        second = abs(_number(nums[1])) if rest.startswith("-") else _number(nums[1])
        exp2 = nums[1].group(2) or nums[1].group(3)
        if exp2 and not (nums[0].group(2) or nums[0].group(3)):
            first *= 10 ** int(exp2)  # "8–9×10^4": the power written after the range applies to both ends
        lo, hi = sorted((first, second))
        return Parsed((lo + hi) / 2, None, lo, hi)
    if len(nums) == 1 or not re.search(r"\d", rest):
        return Parsed(first, None, None, None, bound)
    return Parsed(first, None, None, None, bound) if re.fullmatch(r"[A-Za-zµ°/·\-\s%³⁻¹^0-9().]*", rest) else None


# Units as papers write them -> (profile unit, factor, offset): profile value = written × factor + offset.
CONVERSIONS = {
    "GPa": {"gpa": 1.0, "mpa": 1e-3, "kbar": 0.1, "pa": 1e-9, "kpa": 1e-6},
    "MPa": {"mpa": 1.0, "gpa": 1e3, "pa": 1e-6, "kpa": 1e-3, "kbar": 100.0, "n/mm2": 1.0, "n/mm^2": 1.0},
    "m/s": {"m/s": 1.0, "ms-1": 1.0, "m s-1": 1.0, "km/s": 1e3, "kms-1": 1e3, "km s-1": 1e3, "mm/us": 1e3,
            "mm/µs": 1e3, "mm µs-1": 1e3, "um/ns": 1e3, "µm/ns": 1e3, "m·s-1": 1.0},
    "mm": {"mm": 1.0, "cm": 10.0, "m": 1e3, "um": 1e-3, "µm": 1e-3, "in": 25.4, "inch": 25.4},
    "µm": {"µm": 1.0, "um": 1.0, "micron": 1.0, "microns": 1.0, "nm": 1e-3, "mm": 1e3},
    "K": {"k": 1.0},
    "°C": {"°c": 1.0, "c": 1.0},
    "g/cm³": {"g/cm3": 1.0, "g/cm^3": 1.0, "g cm-3": 1.0, "gcm-3": 1.0, "g/cc": 1.0, "kg/m3": 1e-3,
              "kg/m^3": 1e-3, "kg m-3": 1e-3, "mg/m3": 1.0, "mg/m^3": 1.0, "mg m-3": 1.0},  # Mg/m³ = g/cm³ (lowercased)
    "s⁻¹": {"s-1": 1.0, "/s": 1.0, "1/s": 1.0, "s^-1": 1.0, "s^{-1}": 1.0},
    "µs": {"µs": 1.0, "us": 1.0, "ns": 1e-3, "ms": 1e3, "s": 1e6},
    "mrad": {"mrad": 1.0},
    "HV": {"hv": 1.0, "vhn": 1.0},
    "1": {"": 1.0, "1": 1.0},
}
CELSIUS_TO_K = 273.15


def unit_key(unit: str | None) -> str:
    u = _clean(unit or "").lower().replace("−", "-")
    u = u.replace("μ", "µ").replace("·", " ").replace("⋅", " ")
    return re.sub(r"\s+", " ", u).strip()


MULTIPLIER = re.compile(r"^(?:[x×*·]\s*)?10\s*\^\s*\{?\s*([-+]?\d+)\s*\}?\s*(.*)$")


def convert(p: Parsed, unit_as_written: str | None, target: str) -> Parsed | None:
    """A unit may carry a power of ten as a table header writes it ("10^5 s^-1", "×10^4 s⁻¹"): the value is multiplied
    by it. A power without its caret ("10 5 s-1", lost in the PDF text) is not read."""
    m = MULTIPLIER.match(_clean(unit_as_written or ""))
    if m:
        base = convert(p, m.group(2), target)
        return None if base is None else base.scaled(10.0 ** int(m.group(1)))
    key = unit_key(unit_as_written)
    if target == "K" and key in ("°c", "c", "deg c", "degc"):
        return p.scaled(1.0, CELSIUS_TO_K)
    if target == "°C" and key == "k":
        return p.scaled(1.0, -CELSIUS_TO_K)
    table = CONVERSIONS.get(target, {})
    if key in table:
        return p.scaled(table[key])
    compact = key.replace(" ", "")
    for k, factor in table.items():
        if k.replace(" ", "") == compact:
            return p.scaled(factor)
    return None


def normalize(text: str) -> str:
    """For quote lookup: compatibility forms, one kind of dash, ligatures undone, hyphenated line breaks joined,
    whitespace collapsed, case folded."""
    t = unicodedata.normalize("NFKC", text or "").translate(SUPERSCRIPT)
    t = DASHES.sub("-", t).replace("­", "")
    t = re.sub(r"-\s*\n\s*", "", t)
    return re.sub(r"\s+", " ", t).strip().casefold()


def numbers_in(text: str) -> list[float]:
    return [_number(m) for m in NUMBER.finditer(_clean(text or ""))]
