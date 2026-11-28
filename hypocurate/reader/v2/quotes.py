"""The quote check in version 2 (owner, 2026-11-28, fix 3): search around the quote, not only the exact string, and
keep what the check cannot confirm, labelled "unverified" (never dropped).

1. The quote is located in the paper's normalized text as Stage A finds it (exactly, with spaces removed, or by its
   letters and digits), now with its position; failing that, by a **near match**: the stretch of the paper's letters and
   digits most like the quote's (`difflib`), accepted at `NEAR_RATIO` or more for a quote of at least `NEAR_MIN`
   letters and digits.
2. The value's number is looked for in the quote (Stage A's rule), then **around it**: in the `AFTER` characters after
   the located quote and the `BEFORE` characters before it (a quote that stops before its number, Paper 22).
3. Confirmed when both are found; otherwise the value is kept with the label "unverified" and the reason.
"""
from __future__ import annotations

import bisect
import difflib
import math
import re
from dataclasses import dataclass

from hypocurate.reader import records as R
from hypocurate.reader import values as V

UNVERIFIED = "unverified"
NEAR_MIN = 20       # letters and digits a quote needs before a near match is tried
NEAR_RATIO = 0.9    # the near match's similarity, 0 to 1
AFTER, BEFORE = 120, 60   # characters searched around a located quote for its number
DIGITS_MIN = 3      # digits a value needs before its digits alone are compared around a quote
SEED = 8            # length of the quote pieces used to find candidate places for a near match


@dataclass
class QuoteCheck:
    found: str | None          # "exact", "spaces_removed", "letters_and_digits", "near" or None
    number: str | None         # "in_quote", "near_quote" or None
    span: tuple | None = None  # where the quote lies in the paper's normalized text
    ratio: float | None = None

    @property
    def confirmed(self) -> bool:
        return self.found is not None and self.number is not None

    @property
    def labels(self) -> list:
        return [] if self.confirmed else [UNVERIFIED]

    @property
    def reason(self) -> str:
        if self.found is None:
            return "quote not found in the paper's text"
        if self.number is None:
            return "the value's number is not in or around the quote"
        return ""


class Located:
    """The paper's text with maps from its compact and letters-and-digits forms back to positions in it."""

    def __init__(self, text: R.PaperText):
        self.all = text.all
        self.compact, self.compact_pos = self._strip(lambda c: c != " ")
        self.alnum, self.alnum_pos = self._strip(lambda c: c.isalnum() and c.isascii())

    def _strip(self, keep):
        chars, pos = [], []
        for i, c in enumerate(self.all):
            if keep(c):
                chars.append(c)
                pos.append(i)
        return "".join(chars), pos

    def spans(self, quote: str) -> list:
        """Every place the quote occurs exactly (a short quote can occur more than once); else `locate`'s one."""
        q = V.normalize(quote)
        if q:
            out, i = [], self.all.find(q)
            while i >= 0:
                out.append((i, i + len(q)))
                i = self.all.find(q, i + 1)
            if out:
                return out
        found, span, _ = self.locate(quote)
        return [span] if span else []

    def locate(self, quote: str) -> tuple:
        q = V.normalize(quote)
        if not q:
            return None, None, None
        i = self.all.find(q)
        if i >= 0:
            return "exact", (i, i + len(q)), 1.0
        qc = q.replace(" ", "")
        i = self.compact.find(qc)
        if i >= 0:
            return "spaces_removed", (self.compact_pos[i], self.compact_pos[i + len(qc) - 1] + 1), 1.0
        qa = re.sub(r"[^0-9a-z]+", "", q)
        if len(qa) >= R.ALNUM_MIN:
            i = self.alnum.find(qa)
            if i >= 0:
                return "letters_and_digits", (self.alnum_pos[i], self.alnum_pos[i + len(qa) - 1] + 1), 1.0
        if len(qa) >= NEAR_MIN:
            best = self._near(qa)
            if best is not None:
                start, end, ratio = best
                return "near", (self.alnum_pos[start], self.alnum_pos[end - 1] + 1), ratio
        return None, None, None

    def _near(self, qa: str):
        starts = set()
        for k in range(0, max(1, len(qa) - SEED + 1), SEED):
            piece = qa[k:k + SEED]
            j = self.alnum.find(piece)
            while j >= 0:
                starts.add(max(0, j - k))
                j = self.alnum.find(piece, j + 1)
        best = None
        for s0 in sorted(starts):
            for s in (s0 - 3, s0, s0 + 3):
                if s < 0:
                    continue
                window = self.alnum[s:s + len(qa) + max(4, len(qa) // 10)]
                m = difflib.SequenceMatcher(None, qa, window, autojunk=False)
                ratio = m.ratio() * (len(qa) + len(window)) / (2 * len(qa))   # share of the quote matched
                if ratio >= NEAR_RATIO and (best is None or ratio > best[2]):
                    blocks = [b for b in m.get_matching_blocks() if b.size]
                    end = s + blocks[-1].b + blocks[-1].size if blocks else s + len(qa)
                    best = (s, min(end, len(self.alnum)), min(ratio, 1.0))
        return best


def _number_near(all_text: str, span: tuple, written: str) -> bool:
    lo, hi = max(0, span[0] - BEFORE), min(len(all_text), span[1] + AFTER)
    around = all_text[lo:hi]
    # numbers compared as numbers here: Stage A's substring rule is fine inside a short quote, but in a window of
    # BEFORE + AFTER characters a short number would turn up inside a longer one ("10" in "4104")
    wanted = V.numbers_in(V.strip_approximation(written))
    if wanted and any(math.isclose(wanted[0], h, rel_tol=1e-9) for h in V.numbers_in(around)):
        return True
    # a text layer that drops "×" and the caret ("8–9×10^4" printed as "8–9104"): the value's digits, in order, among
    # the digits around the quote; only for at least DIGITS_MIN digits, so a short number cannot match by chance
    digits = re.sub(r"\D", "", V.normalize(V.strip_approximation(written)))
    return len(digits) >= DIGITS_MIN and digits in re.sub(r"\D", "", around)


def check(located: Located, quote: str | None, written: str, is_number: bool = True) -> QuoteCheck:
    if not quote or not quote.strip():
        return QuoteCheck(None, None)
    found, span, ratio = located.locate(quote)
    if found is None:
        return QuoteCheck(None, None)
    if not is_number:
        return QuoteCheck(found, "in_quote", span, ratio)
    if R._number_in(quote, written):
        return QuoteCheck(found, "in_quote", span, ratio)
    for sp in located.spans(quote):              # every place the quote occurs
        if _number_near(located.all, sp, written):
            return QuoteCheck(found, "near_quote", sp, ratio)
    return QuoteCheck(found, None, span, ratio)
