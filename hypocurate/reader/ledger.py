"""The Stage A reader's cost ledger (CLAUDE.md rule 12, Stage A; owner, 2026-11-27).

One append-only JSON-lines file, outside the repository (default `~/hc-work/spall/ledger.jsonl`). Every request the
reader sends is reserved before it is sent and settled after:

- `reserve`: the request's maximum cost (exact input tokens from the token-counting endpoint plus the whole output
  limit, at the price table's rates) is reserved against `BUDGET_USD`. A reservation that would take the total past
  the budget is refused (`BudgetExceeded`) and nothing is sent.
- `finish`: the provider's reported usage and the cost computed from it by code (`prices.py`, read only).
- `unsent`: the request was not sent after all (for example the client failed before sending). The reservation is
  released.
- `unknown`: the request may have reached the provider but no usage came back (a timeout, a dropped connection). The
  reservation stays counted at its maximum, because the provider may have billed it.

The total is the sum of finished costs plus the maximum of every reservation not settled as finished or unsent. It
never goes down except by an `unsent` entry.

Each line carries the SHA-256 of the line before it (`prev`); the first line's `prev` is 64 zeros. `verify()` checks
the whole chain and every rule above; the ledger refuses to reserve on a file that fails the check. The file is
locked (`fcntl.flock`) for every read-modify-append, so two processes cannot both pass the budget check.

This is a tripwire against our own mistakes (a loop that never ends, a wrong cost estimate), not a defence against
someone editing the file: the chain shows that an edit happened, it cannot prevent one.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from hypocurate.pipeline.agents import prices

BUDGET_USD = Decimal("150")  # the whole of Stage A (owner, 2026-11-27; CLAUDE.md rule 12)
DEFAULT_PATH = Path.home() / "hc-work" / "spall" / "ledger.jsonl"
GENESIS = "0" * 64
KINDS = ("reserve", "finish", "unsent", "unknown")
PURPOSES = ("read_paper", "figure_reader", "plan_draft", "tool_turn", "test")


class LedgerError(RuntimeError):
    """The ledger file breaks a rule (a broken chain, an unknown entry, a settlement without its reservation)."""


class BudgetExceeded(RuntimeError):
    """The reservation would take the total past the budget; nothing was sent."""


@dataclass(frozen=True)
class Reservation:
    request_id: str
    model: str
    max_cost: Decimal


def _digest(line: str) -> str:
    return hashlib.sha256(line.encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="microseconds")


def request_cost(model: str, usage: dict) -> Decimal:
    """The cost of the provider's reported usage. The Messages API reports `input_tokens` WITHOUT the cached tokens;
    `prices.cost` takes the total including them, so they are added back here."""
    cache_read = int(usage.get("cache_read_input_tokens") or 0)
    cache_write = int(usage.get("cache_creation_input_tokens") or 0)
    total_input = int(usage["input_tokens"]) + cache_read + cache_write
    return prices.cost(model, total_input, int(usage["output_tokens"]), cache_read, cache_write)


def reservation_cost(model: str, input_tokens: int, max_output_tokens: int) -> Decimal:
    """The most a request can cost: its counted input tokens plus the framing allowance at the input price, and its
    whole output limit (thinking included) at the output price."""
    p = prices.price(model)
    return ((Decimal(input_tokens + prices.FRAMING_ALLOWANCE_TOKENS) * p.input
             + Decimal(max_output_tokens) * p.output) / prices.PER_MILLION)


class Ledger:
    def __init__(self, path: Path | str = DEFAULT_PATH, budget: Decimal = BUDGET_USD):
        self.path = Path(path)
        self.budget = Decimal(budget)

    # --- reading -----------------------------------------------------------------------------------------------
    def entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        out = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line))
        return out

    def verify(self) -> dict:
        """Check the chain and the settlement rules. Returns the totals; raises LedgerError on any break."""
        prev = GENESIS
        open_ = {}
        spent = Decimal(0)
        held = Decimal(0)  # reservations settled as unknown: still counted at their maximum
        seen = set()
        if self.path.exists():
            for n, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
                if not line.strip():
                    continue
                e = json.loads(line)
                if e.get("prev") != prev:
                    raise LedgerError(f"line {n}: the chain is broken")
                prev = _digest(line)
                kind, rid = e.get("kind"), e.get("request_id")
                if kind not in KINDS:
                    raise LedgerError(f"line {n}: unknown kind {kind!r}")
                if kind == "reserve":
                    if rid in seen:
                        raise LedgerError(f"line {n}: request {rid} reserved twice")
                    seen.add(rid)
                    open_[rid] = Decimal(e["max_cost"])
                    continue
                if rid not in open_:
                    raise LedgerError(f"line {n}: {kind} of request {rid} without an open reservation")
                reserved = open_.pop(rid)
                if kind == "finish":
                    cost = Decimal(e["cost"])
                    if cost < 0:
                        raise LedgerError(f"line {n}: a negative cost")
                    spent += cost
                elif kind == "unknown":
                    held += reserved
        reserved_open = sum(open_.values(), Decimal(0))
        return {"spent": spent, "held_unknown": held, "reserved_open": reserved_open,
                "total": spent + held + reserved_open, "budget": self.budget, "head": prev,
                "open_requests": sorted(open_)}

    def total(self) -> Decimal:
        return self.verify()["total"]

    # --- writing -----------------------------------------------------------------------------------------------
    @contextmanager
    def _locked(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a+", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                yield f
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    def _append(self, f, entry: dict) -> None:
        state = self.verify()  # under the lock: the chain head and the totals as they are now
        entry = {"prev": state["head"], "at": _now(), **entry}
        line = json.dumps(entry, sort_keys=True, ensure_ascii=False)
        f.seek(0, os.SEEK_END)
        f.write(line + "\n")
        f.flush()
        os.fsync(f.fileno())

    def reserve(self, *, model: str, input_tokens: int, max_output_tokens: int, purpose: str, paper: str,
                profile: str, note: str = "") -> Reservation:
        if purpose not in PURPOSES:
            raise ValueError(f"purpose must be one of {PURPOSES}")
        max_cost = reservation_cost(model, input_tokens, max_output_tokens)
        with self._locked() as f:
            state = self.verify()
            if state["total"] + max_cost > self.budget:
                raise BudgetExceeded(f"reserving ${max_cost} would take the total ${state['total']} past the budget "
                                     f"${self.budget}; nothing was sent")
            rid = uuid.uuid4().hex
            self._append(f, {"kind": "reserve", "request_id": rid, "model": model, "purpose": purpose,
                             "paper": paper, "profile": profile, "input_tokens_counted": input_tokens,
                             "max_output_tokens": max_output_tokens, "max_cost": str(max_cost),
                             "price_table": prices.PRICE_TABLE_VERSION, "note": note})
        return Reservation(rid, model, max_cost)

    def finish(self, r: Reservation, *, usage: dict, served_model: str, stop_reason: str, seconds: float) -> Decimal:
        cost = request_cost(r.model, usage)
        with self._locked() as f:
            self._append(f, {"kind": "finish", "request_id": r.request_id, "model": r.model,
                             "served_model": served_model, "stop_reason": stop_reason,
                             "usage": {k: int(usage.get(k) or 0) for k in ("input_tokens", "output_tokens",
                                       "cache_read_input_tokens", "cache_creation_input_tokens")},
                             "cost": str(cost), "seconds": round(seconds, 3)})
        return cost

    def unsent(self, r: Reservation, reason: str) -> None:
        with self._locked() as f:
            self._append(f, {"kind": "unsent", "request_id": r.request_id, "reason": reason[:200]})

    def unknown(self, r: Reservation, reason: str) -> None:
        with self._locked() as f:
            self._append(f, {"kind": "unknown", "request_id": r.request_id, "reason": reason[:200]})
