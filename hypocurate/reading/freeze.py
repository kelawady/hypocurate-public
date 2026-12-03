"""The site reads only with reader version 2 as frozen (owner, 2026-11-28; merge 2 plan, section 0, finding 1).

The pin is also in `tests/test_reader_v2_freeze.py`; the deployed image holds no tests/, so the site keeps its own
copy here, and a test checks the two are equal. The fingerprint is computed from the deployed files at the start of
every reading; a reading whose fingerprint differs is refused before any request.
"""
from __future__ import annotations

from hypocurate import profiles as P

V2_FROZEN = "d0bbac372ec54ca8130d88636c4b5cdb561fbd3c7d4147b22bcb40cd669274e1"
PROFILE = "spall_strength_v2_1"          # the locked profile of the held-out read (the stored readings)
FORMULA_PROFILE = "spall_strength"       # Stage A's formula pass runs with profile v1, as frozen (register v2_formula_pass_profile_v1)


class NotFrozen(Exception):
    """The deployed reader is not version 2 as frozen."""


def fingerprint() -> str:
    from hypocurate.offline import plan as PL
    from hypocurate.reader.v2 import freeze as FZ
    p = P.load(PROFILE)
    return FZ.fingerprints(p, PL.fingerprint(PL.load(PROFILE, p)))["version_2"]


def check() -> str:
    """The frozen fingerprint, or NotFrozen with both values."""
    now = fingerprint()
    if now != V2_FROZEN:
        raise NotFrozen(f"reader version 2's fingerprint is {now}, not the frozen {V2_FROZEN}")
    return now
