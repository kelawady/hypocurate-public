"""The practice client (Stage B merge 2, Preview 1): fixed practice answers, no model, no cost.

It lets the reading job, its events and the Reading screen run end to end before the recorded client exists (step 6).
It is never used in production: `allowed()` is false there whatever the settings, and a test checks it. A reading
made with it is marked as practice on its first event, and the screen says so, chosen by code from that mark.

Its answers: one text reading with two practice records (values that no paper states; their quotes are not in the
paper, so the frozen checks label them); no additions from the formula pass; two figures found on the first page the locator asks about,
whose readings then fail on the frozen code's own path. Each request waits `PRACTICE_SECONDS`, so the stages can be
watched.
"""
from __future__ import annotations

import json
import os
import time
from decimal import Decimal
from types import SimpleNamespace as NS

PRACTICE_SECONDS = float(os.environ.get("HYPOCURATE_READER_PRACTICE_SECONDS", "3"))


def allowed() -> bool:
    return (os.environ.get("HYPOCURATE_READER_PRACTICE") == "1"
            and os.environ.get("HYPOCURATE_ENV", "development") != "production")


def _value(field, text, unit):
    return {"field": field, "text": text, "unit": unit, "tag": "stated", "page": 1, "location": "practice",
            "quote": f"practice value {text}", "figure": None, "scope": "shot", "caveat": None}


ANSWER = {"paper": {"non_ambient_tests": "no", "quote": None}, "notes": "practice reading",
          "records": [{"label": f"Practice shot {i}", "seen_only_in_figures": [], "spalled": "not stated",
                       "spalled_quote": None,
                       "values": [_value("material", "practice metal", None),
                                  _value("spall_strength", f"{1 + i / 10:.1f} GPa", "GPa")]}
                      for i in (1, 2)]}
FIGURES = {"figures": [{"figure": 1, "panel": None, "kind": "data_plot", "box": [0.1, 0.1, 0.9, 0.45],
                        "x_quantity": "practice x", "y_quantity": "practice y"},
                       {"figure": 2, "panel": None, "kind": "velocity_trace", "box": [0.1, 0.5, 0.9, 0.9],
                        "x_quantity": "time", "y_quantity": "velocity"}]}


class PracticeClient:
    def __init__(self):
        if not allowed():
            raise RuntimeError("the practice client is not allowed here")
        self.located = False

    def send(self, **kw):
        time.sleep(PRACTICE_SECONDS)
        purpose = kw.get("purpose")
        if purpose == "read_paper":
            text = json.dumps(ANSWER)
        elif purpose == "tool_turn":
            text = json.dumps({"additions": [], "notes": "practice"})
        else:
            schema = ((kw.get("output_config") or {}).get("format") or {}).get("schema") or {}
            if "figures" in (schema.get("required") or []):        # the locator: two figures on the first page asked
                text, self.located = json.dumps({"figures": []} if self.located else FIGURES), True
            else:
                text = "{}"
        return NS(content=[{"type": "text", "text": text}], stop_reason="end_turn", served_model="practice",
                  usage={}, cost=Decimal(0), seconds=PRACTICE_SECONDS, request_id="practice")
