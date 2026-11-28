"""One model request through the Stage A ledger (CLAUDE.md rule 12, Stage A).

The reader talks to the provider with the official SDK (`anthropic`, a development dependency in Stage A), never
through the app's agent path. One request:

1. count its input tokens exactly (`messages.count_tokens`, which is not billed);
2. reserve the maximum cost in the ledger (refused past the budget: nothing is sent);
3. send it, streamed (long outputs), with the SDK's own retries off: a retry is a new request with a new
   reservation, decided by the caller;
4. settle the reservation: `finish` with the reported usage; `unsent` only when the provider answered with an error
   status (the request was refused, not billed); `unknown` for anything else (a timeout, a dropped connection), because
   the request may have been billed without a usage coming back, so its maximum stays counted.

A refusal (`stop_reason == "refusal"`) is settled as finished (it was billed) and returned as such; the caller records
it as its own outcome. No server-side fallback is requested: the fallback model is not in the price table and would
change which model produced the values.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any

from hypocurate.reader.ledger import Ledger


@dataclass(frozen=True)
class Reply:
    content: list  # the response's content blocks, as plain dicts
    stop_reason: str
    served_model: str
    usage: dict
    cost: Any
    seconds: float
    request_id: str


def _provider_refused(error: Exception) -> bool:
    """An error status the provider returned (400, 401, 403, 404, 413, 429, 5xx...): it answered without generating,
    so nothing was billed. Any other failure is unknown."""
    try:
        import anthropic
    except ImportError:
        return False
    return isinstance(error, anthropic.APIStatusError)


def _plain(block) -> dict:
    return block.model_dump() if hasattr(block, "model_dump") else dict(block)


class ReaderClient:
    def __init__(self, ledger: Ledger, *, sdk_client=None):
        if sdk_client is None:
            import anthropic  # development dependency (Stage A)
            sdk_client = anthropic.Anthropic(max_retries=0)
        self.sdk = sdk_client
        self.ledger = ledger

    def send(self, *, model: str, system: str, messages: list, max_tokens: int, purpose: str, paper: str,
             profile: str, tools: list | None = None, output_config: dict | None = None,
             thinking: dict | None = None, note: str = "") -> Reply:
        count_args: dict[str, Any] = {"model": model, "system": system, "messages": messages}
        if tools:
            count_args["tools"] = tools
        counted = self.sdk.messages.count_tokens(**count_args).input_tokens
        if output_config and "format" in output_config:  # the output schema is input too; a token is at least a byte
            counted += len(json.dumps(output_config["format"]).encode("utf-8"))
        r = self.ledger.reserve(model=model, input_tokens=counted, max_output_tokens=max_tokens, purpose=purpose,
                                paper=paper, profile=profile, note=note)
        args: dict[str, Any] = {"model": model, "system": system, "messages": messages, "max_tokens": max_tokens}
        if tools:
            args["tools"] = tools
        if output_config:
            args["output_config"] = output_config
        if thinking:
            args["thinking"] = thinking
        started = time.monotonic()
        opened = False  # an error status after the stream opened may follow generated (billed) output
        try:
            with self.sdk.messages.stream(**args) as stream:
                opened = True
                message = stream.get_final_message()
        except Exception as error:  # settle the reservation, then re-raise unchanged
            if not opened and _provider_refused(error):
                self.ledger.unsent(r, f"{type(error).__name__} {getattr(error, 'status_code', '')}".strip())
            else:
                self.ledger.unknown(r, type(error).__name__)
            raise
        seconds = time.monotonic() - started
        usage = _plain(message.usage)
        cost = self.ledger.finish(r, usage=usage, served_model=message.model, stop_reason=message.stop_reason,
                                  seconds=seconds)
        return Reply([_plain(b) for b in message.content], message.stop_reason, message.model, usage, cost, seconds,
                     r.request_id)
