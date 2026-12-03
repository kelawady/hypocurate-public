"""The three caps on live readings (owner, 2026-11-29, decisions 4 and 5; merge 2 plan, section 5.2).

Their values are Render settings, read at start-up by both services; these are the defaults used until the owner sets
them. A setting that is not a number above zero (a whole number for the per-visit cap) stops the service with a clear
message, rather than running uncapped. Step 3/4: the per-paper limit is stored on each job when it is queued. Step 6
adds the record of each value seen (`cap_value_seen`) and the enforcement before each request.
"""
from __future__ import annotations

import os
from decimal import Decimal, InvalidOperation

PER_PAPER_USD = Decimal("3")    # the starting value (owner, 2026-11-29, decision 4); set from step 9's measurement
PER_VISIT = 3
TOTAL_USD = Decimal("15")
SETTINGS = {"per_paper_usd": "HYPOCURATE_CAP_PER_PAPER_USD", "per_visit": "HYPOCURATE_CAP_PER_VISIT",
            "total_usd": "HYPOCURATE_CAP_TOTAL_USD"}
DEFAULTS = {"per_paper_usd": PER_PAPER_USD, "per_visit": Decimal(PER_VISIT), "total_usd": TOTAL_USD}
# The pause switch (owner, 2026-12-03, after the second model's review of the merge 2 packet): on the web service only.
# "1" pauses live readings: none can be queued; "0" or unset does not. Any other value stops the service starting.
PAUSED_SETTING = "HYPOCURATE_READINGS_PAUSED"
PAUSED_VALUES = {"0": False, "1": True}


class CapSettingError(Exception):
    """A cap setting that is not a usable value."""


def values(environ=None) -> dict[str, tuple[Decimal, bool]]:
    """{name: (value, from_default)} for the three caps."""
    env = os.environ if environ is None else environ
    out = {}
    for name, var in SETTINGS.items():
        raw = env.get(var)
        if raw is None or raw.strip() == "":
            out[name] = (DEFAULTS[name], True)
            continue
        try:
            v = Decimal(raw.strip())
        except InvalidOperation:
            raise CapSettingError(f"{var} is not a number") from None
        if not v.is_finite() or v <= 0 or (name == "per_visit" and v != v.to_integral_value()):
            raise CapSettingError(f"{var} must be {'a whole number' if name == 'per_visit' else 'a number'} above zero")
        out[name] = (v, False)
    return out


def paused(environ=None) -> tuple[bool, bool]:
    """(paused, from_default) for the pause switch: unset or empty is not paused; "0" or "1" as set; anything else is
    refused, as a bad cap is."""
    env = os.environ if environ is None else environ
    raw = env.get(PAUSED_SETTING)
    if raw is None or raw.strip() == "":
        return False, True
    if raw.strip() not in PAUSED_VALUES:
        raise CapSettingError(f"{PAUSED_SETTING} must be 0 or 1")
    return PAUSED_VALUES[raw.strip()], False


def record_paused(engine, service: str = "web", environ=None) -> bool:
    """At the web service's start: the pause switch's value, recorded in the audit log when it differs from the last
    one recorded (owner, 2026-12-03). Never when a page is built or read. True if a row was written. Two instances
    starting at once could record the same change twice; that affects the audit history only, not admission (the
    second model's review, 2026-12-03; not serialized)."""
    import json
    from sqlalchemy import text
    now, default = paused(environ)
    with engine.begin() as conn:
        last = conn.execute(text("SELECT detail FROM audit_log WHERE stage = 'settings' AND function = 'readings_paused' "
                                 "AND role = :s ORDER BY id DESC LIMIT 1"), dict(s=service)).scalar()
        if last is not None and last.get("paused") == now and last.get("from_default") == default:
            return False
        conn.execute(text("INSERT INTO audit_log (run_id, role, stage, function, allowed, detail) VALUES "
                          "(NULL, :s, 'settings', 'readings_paused', true, CAST(:d AS jsonb))"),
                     dict(s=service, d=json.dumps({"paused": now, "from_default": default})))
    return True


def record_seen(engine, service: str, environ=None) -> list[str]:
    """At a service's start (owner, 2026-11-29, decision 5): each cap value it now holds, recorded when it differs
    from the last one that service recorded (or whether it is the default). Returns the names recorded."""
    from sqlalchemy import text
    vals = values(environ)
    done = []
    with engine.begin() as conn:
        for name, (v, default) in vals.items():
            last = conn.execute(text("SELECT value, from_default FROM cap_value_seen WHERE name = :n AND service = :s "
                                     "ORDER BY id DESC LIMIT 1"), dict(n=name, s=service)).one_or_none()
            if last is None or last.value != v or last.from_default != default:
                conn.execute(text("INSERT INTO cap_value_seen (name, value, service, from_default) VALUES "
                                  "(:n, :v, :s, :d)"), dict(n=name, v=v, s=service, d=default))
                done.append(name)
    return done


def history(engine) -> list[dict]:
    from sqlalchemy import text
    with engine.connect() as conn:
        return [dict(r) for r in conn.execute(text(
            "SELECT name, value, service, from_default, seen_at FROM cap_value_seen ORDER BY seen_at, id")).mappings()]
