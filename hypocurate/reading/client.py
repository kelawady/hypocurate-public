"""The site's model client for a live reading: every request recorded in `model_call`, under the caps (Stage B merge 2,
step 6; safeguard 1, the spending path; merge 2 plan, section 5.2).

It has the frozen client's interface (`send(...)` returning `reader.client.Reply`) and sends exactly the same request
(`reader/client.py`): the same arguments to the SDK, the SDK's own retries off. In place of the Stage A ledger:

1. count the request's input tokens exactly (`messages.count_tokens`, not billed), plus the output schema's bytes, as
   the frozen client does;
2. in one transaction: lock the job's row, then the site's month-wide lock (`spend.MONTH_LOCK_KEY`), then read the
   totals, and refuse unless the request's largest possible cost (`ledger.reservation_cost`, as Stage A reserved)
   fits all three of
   - the job's per-paper limit (stored on the job when it was queued), over its calls so far;
   - the total for all live readings, ever (`caps`), over every reading's calls;
   - the site's monthly cap (`spend.MONTH_CAP_USD`), over every call this month;
   each call counted at its cost, or at its reserved amount while unfinished. A refusal reserves and streams nothing;
   the authorized token-count request may already have reached the provider (the token count is not billed). It
   writes an `audit_log` row in the same transaction, and raises `CapRefused`, which ends the reading. Otherwise the call is
   recorded as started (`model_call`, role reader or figure_reader, its reading job; migration 0012 refuses it unless
   the job is running and no stop was asked);
3. send it (streamed), outside any transaction;
4. finish the call once (owner, 2026-12-01, the failed-request rule):
   - succeeded, with its usage and cost (`ledger.request_cost`, as Stage A priced it);
   - refused by the provider before any of the answer arrived, which means only the SDK's own HTTP status error
     (`anthropic.APIStatusError`) with a status of 400 or above, raised before the stream opened (round 2 of the
     second model's review, point 4): the provider did not bill it, so it counts at zero (zero tokens, zero cost, the
     code `refused_not_billed`), as Stage A's ledger settled such a request as "unsent";
   - anything else (after the answer began, an unknown outcome such as a dropped connection, or any other exception,
     whatever status it carries): no usage, counted at its reserved amount (`cost_unknown`); a worker restart
     leaves it interrupted, counted the same way;
   and for a refusal, its HTTP status, error type (as the provider gave it, at most 80 characters) and the provider's
   message, at most 200 characters with quoted text removed (Stage B item 4). The message is kept because it says why
   the request failed; an unquoted echo of request content could remain in it (owner, 2026-12-01). Two refusals in a
   row end the reading failed, with the provider's status and error type as the reason (`ProviderFailing`), rather
   than going on request after request.

Each step writes a progress event (counts and amounts only). The Stage A ledger and its $150 are never touched.
"""
from __future__ import annotations

import json
import re
import time
from decimal import Decimal
from typing import Any

from sqlalchemy import Engine, bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

from hypocurate.db.retry import run_transaction
from hypocurate.pipeline.agents import spend
from hypocurate.pipeline.agents.prices import PRICE_TABLE_VERSION
from hypocurate.reader import ledger as L
from hypocurate.reader.client import Reply
from hypocurate.reading import caps, jobs

ROLE_OF = {"read_paper": "reader", "tool_turn": "reader", "figure_reader": "figure_reader"}
CODES = {"per_paper_limit": "the next request would pass this paper's limit",
         "total_cap": "the next request would pass the total for all live readings",
         "month_cap": "the next request would pass the site's monthly cap"}
ERROR_MESSAGE_MAX = 200
PROVIDER_ERRORS_TO_END = 2      # error statuses in a row that end a reading (owner, 2026-12-01: "repeated")
NOT_BILLED = "refused_not_billed"
_AUDIT = text("INSERT INTO audit_log (run_id, role, stage, function, allowed, detail) "
              "VALUES (NULL, :role, 'reading', 'model_call', false, :d)").bindparams(bindparam("d", type_=JSONB))


class CapRefused(Exception):
    """No request was sent; the refusal is in the audit log. Ends the reading (`ends_reading`)."""
    ends_reading = True

    def __init__(self, code: str):
        self.code = code
        super().__init__(f"model call refused: {CODES[code]}")


class ProviderError(Exception):
    """A request the provider did not answer (owner, 2026-12-01, the second model's review, point 8). It replaces the
    SDK's own exception, so that only these words are stored or shown: for a refusal, the HTTP status, the error type
    and the message the call's row keeps (`error_detail`); otherwise the kind of failure only. The kept message can
    still hold an unquoted echo of request content (owner, 2026-12-01, round 2)."""

    def __init__(self, detail: dict | None = None, kind: str | None = None):
        self.detail, self.kind = detail, kind
        if detail is not None:
            words = (f"The provider answered HTTP {detail['http_status']} ({detail['error_type']}): "
                     f"{detail['message']}")
        else:
            words = f"The request to the provider failed ({kind}); its outcome is unknown."
        super().__init__(words)


class ProviderFailing(Exception):
    """The provider refused requests in a row: the reading ends failed, with the reason (`ends_reading`)."""
    ends_reading = True


class AccessRefused(Exception):
    """A request with no access object bound to this job and role, or one whose binding no longer holds: nothing is
    sent; the refusal is in the audit log. Ends the reading (safeguard 2)."""
    ends_reading = True


class StopAsked(Exception):
    """A stop was asked between the check before the request and its reservation. Ends the reading."""
    ends_reading = True


def total_spent(conn) -> Decimal:
    return conn.execute(text("SELECT coalesce(sum(coalesce(cost, max_cost)), 0) FROM model_call "
                             "WHERE reading_job_id IS NOT NULL")).scalar_one()


CACHE_WRITE_FACTORS = {None: Decimal("1.25"), "5m": Decimal("1.25"), "1h": Decimal("2")}   # of the base input rate


def _cache_marks(node):
    if isinstance(node, dict):
        if isinstance(node.get("cache_control"), dict):
            yield node["cache_control"]
        for v in node.values():
            yield from _cache_marks(v)
    elif isinstance(node, list):
        for v in node:
            yield from _cache_marks(v)


def cache_write_factor(system, messages, tools) -> Decimal:
    """Review point 2 (owner, 2026-12-01): the highest input rate a request can be billed, as a multiple of the base
    rate. 1 with no cache mark; a cache write otherwise: 1.25 for the 5-minute kind (the frozen formula pass asks for
    it: {"type": "ephemeral"}, no ttl), 2 for the 1-hour kind. An unknown lifetime is reserved at the highest.
    Round 2: settlement (`ledger.request_cost`) prices every cache write at the 5-minute rate, so only 5-minute marks
    are supported; the frozen reader uses only those (tested on a real reading's requests). 1-hour settlement is not
    built."""
    factors = [CACHE_WRITE_FACTORS.get(m.get("ttl"), max(CACHE_WRITE_FACTORS.values()))
               for m in _cache_marks([system, messages, tools])]
    return max(factors, default=Decimal(1))


def cache_write_margin(model: str, counted: int, factor: Decimal) -> Decimal:
    """What a cache write can add to Stage A's reservation, which prices all input at the base rate."""
    from hypocurate.pipeline.agents import prices
    if factor <= 1:
        return Decimal(0)
    return (Decimal(counted + prices.FRAMING_ALLOWANCE_TOKENS) * prices.price(model).input * (factor - 1)
            / prices.PER_MILLION)


def _plain(block) -> dict:
    return block.model_dump() if hasattr(block, "model_dump") else dict(block)


def provider_refused(error: Exception) -> bool:
    """Round 2 of the second model's review, point 4 (owner, 2026-12-01): a refusal is the SDK's own HTTP status error
    with a status of 400 or above, and nothing else. Only a refusal raised before the stream opened counts at zero and
    counts toward the two-in-a-row rule; any other exception keeps its reservation, whatever status it carries."""
    import anthropic
    status = getattr(error, "status_code", None)
    return (isinstance(error, anthropic.APIStatusError) and isinstance(status, int) and not isinstance(status, bool)
            and status >= 400)


def error_detail(error: Exception) -> dict | None:
    """Item 4: a refusal (`provider_refused`) as three fields; None for anything else. The HTTP status; the error type
    as the provider gave it, at most 80 characters; the provider's message, at most 200 characters, with quoted text
    removed. The message is kept because it says why the request failed (owner, 2026-12-01, round 2). An unquoted echo
    of request content could remain in it; only quoted text is removed."""
    if not provider_refused(error):
        return None
    status = error.status_code
    body = getattr(error, "body", None) or {}
    inner = body.get("error") if isinstance(body, dict) else None
    kind = (inner or {}).get("type") if isinstance(inner, dict) else None
    message = (inner or {}).get("message") if isinstance(inner, dict) else None
    message = re.sub(r"'[^']*'|\"[^\"]*\"", "'…'", str(message or type(error).__name__))
    return {"http_status": int(status), "error_type": str(kind or type(error).__name__)[:80],
            "message": message[:ERROR_MESSAGE_MAX]}


class RecordedClient:
    def __init__(self, engine: Engine, job_id: int, *, sdk_client=None, total_cap: Decimal | None = None,
                 accesses: dict | None = None):
        if sdk_client is None:
            import anthropic
            sdk_client = anthropic.Anthropic(max_retries=0)
        self.sdk, self.engine, self.job_id = sdk_client, engine, int(job_id)
        self.total_cap = total_cap if total_cap is not None else caps.values()["total_usd"][0]
        self.errors_in_a_row = 0
        # Safeguard 2 (owner, 2026-11-30): {role: Access} from dispatch.bind_reading, set by the reading process.
        self.accesses = accesses

    def _check_access(self, role: str) -> None:
        """Before each request: the access object bound to this job for the request's role must still hold (the job
        running, no stop asked); its read is in the audit log. Otherwise nothing is sent."""
        from hypocurate.access.context import AccessContext
        from hypocurate.access.errors import AccessDenied, AccessFailed
        from hypocurate.access.layer import _AUDIT, _detail, _row
        access = (self.accesses or {}).get(role)
        if access is None or access.context.reading_job_id != self.job_id or access.context.role != role:
            ctx = AccessContext(None, role, "reading", reading_job_id=self.job_id)
            with self.engine.begin() as conn:
                conn.execute(_AUDIT, _row(ctx, None, "bind", False, _detail(ctx, "denied", "not_bound")))
            raise AccessRefused(f"no access object is bound to reading {self.job_id} for the {role}")
        try:
            access.get("reading_profile")
        except (AccessDenied, AccessFailed):
            with self.engine.connect() as conn:
                asked = conn.execute(text("SELECT stop_requested_at IS NOT NULL FROM reading_job WHERE id = :j"),
                                     dict(j=self.job_id)).scalar()
            if asked:
                raise StopAsked("a stop was asked") from None
            raise AccessRefused(f"the {role}'s access to reading {self.job_id} no longer holds") from None

    def _event(self, kind: str, detail: dict) -> None:
        try:
            with self.engine.begin() as conn:
                jobs.event(conn, self.job_id, kind, None, detail)
        except Exception:  # noqa: BLE001 (a progress record never fails the reading)
            pass

    def _reserve(self, role: str, model: str, max_cost: Decimal) -> int:
        def body(conn):
            job = conn.execute(text("SELECT status, stop_requested_at, per_paper_limit_usd FROM reading_job "
                                    "WHERE id = :j FOR UPDATE"), dict(j=self.job_id)).one()
            if job.status != "running" or job.stop_requested_at is not None:
                return ("stop", None, None)
            conn.execute(text("SELECT pg_advisory_xact_lock(:k)"), dict(k=spend.MONTH_LOCK_KEY))
            spent = conn.execute(text("SELECT coalesce(sum(coalesce(cost, max_cost)), 0) FROM model_call "
                                      "WHERE reading_job_id = :j"), dict(j=self.job_id)).scalar_one()
            total = total_spent(conn)
            month = spend.month_total(conn)
            code = ("per_paper_limit" if spent + max_cost > job.per_paper_limit_usd else
                    "total_cap" if total + max_cost > self.total_cap else
                    "month_cap" if month + max_cost > spend.MONTH_CAP_USD else None)
            totals = {"spent": str(spent), "limit": str(job.per_paper_limit_usd), "total": str(total),
                      "total_cap": str(self.total_cap), "month": str(month), "max_cost": str(max_cost)}
            if code:
                conn.execute(_AUDIT, dict(role=role, d={"result": "rejected", "code": code,
                                                         "reading_job": self.job_id, **totals}))
                return ("refused", code, totals)
            call = conn.execute(text(
                "INSERT INTO model_call (reading_job_id, role, model, price_table_version, max_cost) "
                "VALUES (:j, :o, :m, :p, :c) RETURNING id"),
                dict(j=self.job_id, o=role, m=model, p=PRICE_TABLE_VERSION, c=max_cost)).scalar_one()
            return ("reserved", call, totals)
        outcome = run_transaction(self.engine, body)
        if outcome[0] == "stop":
            raise StopAsked("a stop was asked")
        if outcome[0] == "refused":
            self._event("request_refused", {"code": outcome[1], "max_cost": str(max_cost)})
            raise CapRefused(outcome[1])
        return outcome[1]

    def _finish(self, call_id: int, status: str, **cols) -> None:
        def body(conn):
            detail = cols.get("detail")
            conn.execute(text(
                "UPDATE model_call SET status = :st, input_tokens = :i, output_tokens = :o, cached_tokens = :c, "
                "cost = :cost, error = :e, error_detail = CAST(:d AS jsonb), finished_at = now() WHERE id = :id"),
                dict(st=status, i=cols.get("i"), o=cols.get("o"), c=cols.get("c"), cost=cols.get("cost"),
                     e=cols.get("code"), d=json.dumps(detail) if detail else None, id=call_id))
        run_transaction(self.engine, body)

    def _failed(self, error: Exception, role: str, *, call_id: int | None, opened: bool):
        """A request (or its token count, `call_id` None) that the provider did not answer: finish its row, keep the
        count of error statuses in a row, and raise ProviderError or ProviderFailing, never the SDK's exception.
        - A refusal (`provider_refused`) before the stream opened (or from the count): not billed. Its row, if any,
          counts at zero; it adds one to the count in a row; at PROVIDER_ERRORS_TO_END the reading ends.
        - Anything else (after the stream opened, or any other exception, whatever status it carries): its row counts
          at its reserved amount (`cost_unknown`); the count in a row is left as it was (owner, 2026-12-01:
          neither adds nor resets)."""
        detail = None if opened else error_detail(error)
        if detail is not None:
            if call_id is not None:
                self._finish(call_id, "failed", i=0, o=0, c=0, cost=Decimal(0), code=NOT_BILLED, detail=detail)
                self._event("request_finished", {"role": role, "status": "failed", "cost": "0"})
            self.errors_in_a_row += 1
            if self.errors_in_a_row >= PROVIDER_ERRORS_TO_END:
                raise ProviderFailing(f"the provider refused {self.errors_in_a_row} requests in a row "
                                      f"(HTTP {detail['http_status']}, {detail['error_type']})") from None
            raise ProviderError(detail=detail) from None
        if call_id is not None:
            self._finish(call_id, "failed", code="cost_unknown")     # it may have been billed: in full
            self._event("request_finished", {"role": role, "status": "failed"})
        raise ProviderError(kind=type(error).__name__) from None

    def send(self, *, model: str, system: str, messages: list, max_tokens: int, purpose: str, paper: str,
             profile: str, tools: list | None = None, output_config: dict | None = None,
             thinking: dict | None = None, note: str = "") -> Reply:
        role = ROLE_OF[purpose]                      # an unknown purpose is a programming error: KeyError, nothing sent
        self._check_access(role)
        count_args: dict[str, Any] = {"model": model, "system": system, "messages": messages}
        if tools:
            count_args["tools"] = tools
        try:                                   # review point 8: the count is the provider's answer too
            counted = self.sdk.messages.count_tokens(**count_args).input_tokens
        except Exception as error:  # nothing reserved, nothing recorded as spent
            self._failed(error, role, call_id=None, opened=False)
        if output_config and "format" in output_config:  # the output schema is input too (as the frozen client)
            counted += len(json.dumps(output_config["format"]).encode("utf-8"))
        max_cost = L.reservation_cost(model, counted, max_tokens) + cache_write_margin(
            model, counted, cache_write_factor(system, messages, tools))
        call_id = self._reserve(role, model, max_cost)
        self._event("request_reserved", {"role": role, "max_cost": str(max_cost)})
        args: dict[str, Any] = {"model": model, "system": system, "messages": messages, "max_tokens": max_tokens}
        if tools:
            args["tools"] = tools
        if output_config:
            args["output_config"] = output_config
        if thinking:
            args["thinking"] = thinking
        started = time.monotonic()
        opened = False
        try:
            with self.sdk.messages.stream(**args) as stream:
                opened = True
                message = stream.get_final_message()
        except Exception as error:  # finish the call as failed, then raise the site's own error
            self._failed(error, role, call_id=call_id, opened=opened)
        seconds = time.monotonic() - started
        self.errors_in_a_row = 0
        usage = _plain(message.usage)
        cost = L.request_cost(model, usage)
        cache_read = int(usage.get("cache_read_input_tokens") or 0)
        cache_write = int(usage.get("cache_creation_input_tokens") or 0)
        self._finish(call_id, "succeeded", i=int(usage["input_tokens"]) + cache_read + cache_write,
                     o=int(usage["output_tokens"]), c=cache_read + cache_write, cost=cost)
        self._event("request_finished", {"role": role, "status": "succeeded", "cost": str(cost)})
        return Reply([_plain(b) for b in message.content], message.stop_reason, message.model, usage, cost, seconds,
                     f"model_call:{call_id}")
