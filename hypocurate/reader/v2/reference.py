"""Version 2 reference values (owner, decision 4 and the mapping rule of 2026-11-28): Marsh (1980), density and c0 only,
used only for a field the paper leaves empty. Which Marsh entry a record's material takes is decided here, by code,
from the record's own text, the same way on every paper (the rule was fixed before the held-out papers are read):

1. **Exact name, alloy:** the material's name holds an alloy designation that names a Marsh entry (`names` in the
   table: "1100", "6061", "AZ31B", "304"), as a whole token. Alloys match by exact name only; no alloy borrows from
   another alloy's entry.
2. **Exact name, element:** the material's name, without words that describe form or purity ("pure", "annealed",
   "polycrystalline", a crystal orientation ...), is the element's name or symbol, and Marsh has an entry for it.
3. **Mapped, commercially pure grade:** the record states a purity of 99% or more of one element (in its material,
   synthesis or treatment text: "Al: 99.3", "99.38% purity", "99.95 wt% Mg"), and the material's name names no other
   element. It takes Marsh's entry for the element, or for its commercially pure grade (aluminium: ALUMINUM, 1100).

Anything else gets no reference value. A value used through rule 3 carries a note naming the Marsh entry; the report
counts mapped and exact-name values apart.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Mapping

from hypocurate import profiles as P

EXACT, MAPPED = "exact name", "commercially pure grade"
PURITY_MIN = 99.0
# every element symbol (for the "names no other element" check)
SYMBOLS = frozenset("""H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br
Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re
Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl
Mc Lv Ts Og""".split())
# words that describe a metal's form or purity, not a different material
_FILLER = re.compile(r"\b(?:ultra[- ]?pure|high[- ]purity|commercially|commercial|pure|purity|annealed|cast|rolled|"
                     r"wrought|polycrystalline|polycrystal|single[- ]crystal|single|crystal|grade|metal|sample[s]?)\b"
                     r"|\[\s*\d{3}\s*\]|[(),;]", re.IGNORECASE)
_TOKEN = re.compile(r"[\s\-–/,;:()\[\]]+")


@dataclass(frozen=True)
class Match:
    marsh_name: str
    kind: str                  # EXACT or MAPPED
    element: str | None = None
    purity: float | None = None
    purity_text: str | None = None


@lru_cache(maxsize=4)
def _table(path: str) -> dict:
    return json.loads(open(path, encoding="utf-8").read())


def table(profile: Mapping) -> dict:
    return _table(str(P.HERE / profile["reference_table"]))


def _element_words(t: dict) -> dict:
    """symbol -> its lower-case names, for the elements the table knows."""
    return {sym: [n.lower() for n in names] for sym, names in t["element_names"].items()}


def purities(texts, t: dict) -> list:
    """[(symbol, purity, the text)] for every purity of at least 99% the texts state for one named element."""
    words = _element_words(t)
    name_rx = "|".join(sorted({re.escape(n) for ns in words.values() for n in ns} | {re.escape(s) for s in words},
                              key=len, reverse=True))
    num = r"(\d{2,3}(?:[.,]\d+)?)"
    pats = [re.compile(rf"(?<![A-Za-z])({name_rx})(?![a-z])[^%\d]{{0,30}}?{num}\s*(?:wt\.?|at\.?)?\s*%?", re.IGNORECASE),
            re.compile(rf"{num}\s*(?:wt\.?|at\.?)?\s*%\s*(?:pure\s+)?({name_rx})(?![a-z])", re.IGNORECASE)]
    out = []
    for text in texts:
        if not text:
            continue
        for k, rx in enumerate(pats):
            for m in rx.finditer(text):
                name, n = (m.group(1), m.group(2)) if k == 0 else (m.group(2), m.group(1))
                sym = next((s for s, ns in words.items() if name == s or name.lower() in ns), None)
                val = float(n.replace(",", "."))
                if sym and PURITY_MIN <= val <= 100:
                    out.append((sym, val, text))
    return out


_FORMULA = re.compile(r"(?:[A-Z][a-z]?(?:\d+(?:\.\d+)?)?)+")


def _named_symbols(material: str) -> set:
    """The elements a material's name names: each token that reads entirely as element symbols (with amounts), as in
    "Cu", "Mg95", "CuAg", "Ni3Al", "Al0.1CoCrFeNi". An all-capital acronym of two or more symbols (OFHC, HY100) is a
    name, not a formula, and words ("Pure") are not symbols."""
    found = set()
    for tok in _TOKEN.split(material):
        tok = re.sub(r"[^A-Za-z0-9.]", "", tok)
        if not tok or not _FORMULA.fullmatch(tok):
            continue
        syms = re.findall(r"[A-Z][a-z]?", tok)
        if not all(x in SYMBOLS for x in syms):
            continue
        if len(syms) > 1 and not any(len(x) == 2 for x in syms):
            continue
        found |= set(syms)
    return found


def match(material: str | None, other_texts, profile: Mapping) -> Match | None:
    """The Marsh entry a record's material takes under the rule, or None."""
    if not material:
        return None
    t = table(profile)
    tokens = {x.lower() for x in _TOKEN.split(material) if x}
    for m in t["materials"]:                                        # rule 1: an alloy designation, exact
        if any(n.lower() in tokens for n in m.get("names", [])):
            return Match(m["marsh_name"], EXACT)
    words = _element_words(t)
    bare = re.sub(r"\s+", " ", _FILLER.sub(" ", material)).strip()
    by_element = {m["element"]: m for m in t["materials"] if m.get("element")}
    for sym, names in words.items():                                # rule 2: the element itself, exact
        if (bare == sym or bare.lower() in names) and sym in by_element:
            return Match(by_element[sym]["marsh_name"], EXACT, sym)
    stated = purities([material, *other_texts], t)                  # rule 3: a commercially pure grade, mapped
    elements = {s for s, _, _ in stated}
    if len(elements) != 1:
        return None
    sym = elements.pop()
    if _named_symbols(material) - {sym}:
        return None
    entry = by_element.get(sym) or next((m for m in t["materials"] if m.get("commercially_pure_grade_of") == sym), None)
    if entry is None:
        return None
    best = max((p for p in stated if p[0] == sym), key=lambda p: p[1])
    return Match(entry["marsh_name"], MAPPED, sym, best[1], best[2])


def values_for(m: Match, profile: Mapping) -> dict:
    """{field: (value text, unit, page)} Marsh prints for the matched entry."""
    entry = next(e for e in table(profile)["materials"] if e["marsh_name"] == m.marsh_name)
    return {v["field"]: (v["text"], v["unit"], v["page"]) for v in entry["values"]}
