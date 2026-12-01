"""Stage B merge 2, step 7: what the reader and the Figure Reader may see (safeguard 2; merge 2 plan, section 5.1).

The trusted dispatcher binds a reading job and one of the two roles (`dispatch.bind_reading`), at the stage 'reading'
(the job running, no stop asked). The access layer delivers two fields: the job's paper (an upload's bytes, or an
example's file, read by the trusted reading process and checked against the job's hash) and the locked profile. The
site's client sends each request only through the access object bound to its job and role; a request with no binding,
or one whose binding no longer holds, sends nothing and is in the audit log.

What reaches the model is tested on the outbound requests themselves, through the real frozen reader (text readings,
the formula pass, the figure locator and the figure pass on real crops of a real paper):
- **the complete input:** every request's system prompt is one the frozen code builds from the locked profiles; every
  document is the job's PDF; images go to the Figure Reader only; every text block is one of the frozen code's own
  asks (with, where the code adds it, the first 500 characters of the paper's first page) or the formula pass's
  wording around the reader's own earlier records; the tools are the frozen formula tool;
- **planted values:** a marker placed in the claim, in another paper's stored values, in this paper's stored values,
  in the name of the person who asked, and the plan's own wording, reaches no request.

These tests use the helper Python (pymupdf), as the frozen reader does; step 8 puts it in the image.
"""
from __future__ import annotations

import base64
import hashlib
import json
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import text

import test_reader_core as RC
import test_reading_runner as TR
from hypocurate import profiles as P
from hypocurate.access import dispatch
from hypocurate.access.errors import AccessDenied, AccessFailed
from hypocurate.reading import child as CH
from hypocurate.reading import client as RCL
from hypocurate.reading import freeze as FZ
from hypocurate.reading import jobs as J
from hypocurate.reading import runner as SR
from model_builder import World

REPO = Path(__file__).resolve().parents[1]
PAPER3 = REPO / "data/papers/spall/Paper3.pdf"
PAPER1 = REPO / "data/papers/spall/Paper1.pdf"
MARK = {"claim": "PLANTED-CLAIM-5e1d", "other_paper": "PLANTED-OTHER-PAPER-8c2a", "this_paper": "PLANTED-STORED-3b7f",
        "person": "PLANTED-PERSON-41aa"}
H = "a" * 64


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


@pytest.fixture
def w(db):
    return World(db)


def _value(text_, quote):
    return json.dumps({"field": "spall_strength", "tag": "stated", "text": text_, "quote": quote})


def planted_world(w):
    """The spall example as stored, with markers where the reader must never look; a running re-read of Paper 3."""
    pid = w.val("INSERT INTO project (slug, version, bundle_sha256, kind, title, claim, profile, profile_sha256, "
                "plan_key, plan_sha256, plan_after_data, created_by) VALUES ('spall-access', 1, :h, 'example', 'Spall', "
                ":claim, 'spall_strength_v2_1', :h, 'spall_strength_v2_1', :h, true, 'loader') RETURNING id",
                h=H, claim=f"Spall strength rises with strain rate. {MARK['claim']}")
    for pos, path, mark in ((3, PAPER3, MARK["this_paper"]), (1, PAPER1, MARK["other_paper"])):
        pp = w.val("INSERT INTO project_paper (project_id, position, label, data_file, pdf_sha256, material, title) "
                   "VALUES (:p, :pos, :l, :f, :h, :m, :t) RETURNING id", p=pid, pos=pos, l=f"Paper {pos}",
                   f=f"data/papers/spall/{path.name}", h=sha(path), m=mark, t=f"Title {mark}")
        r = w.val("INSERT INTO reading (project_paper_id, kind, reader, reader_sha256, profile, profile_sha256, read_at, "
                  "cost_usd, cost_source, source_sha256, paper_info, imported_by) VALUES (:pp, 'imported', 'v2', :h, "
                  "'spall_strength_v2_1', :h, now(), 1, 'Stage A ledger', :h, CAST(:info AS jsonb), 'loader') "
                  "RETURNING id", pp=pp, h=H, info=json.dumps({"note": mark}))
        rec = w.val("INSERT INTO reader_record (reading_id, position, label, possible_duplicate, seen_only_in_figures) "
                    "VALUES (:r, 0, :l, false, '[]') RETURNING id", r=r, l=f"Shot {mark}")
        w.val("INSERT INTO reader_value (record_id, position, field, text, tag, status, used, raw, quote) VALUES "
              "(:rec, 0, 'spall_strength', :t, 'stated', 'usable', true, CAST(:raw AS jsonb), :q) RETURNING id",
              rec=rec, t=f"1.5 {mark}", raw=_value(f"1.5 {mark}", mark), q=mark)
    j = w.val("INSERT INTO reading_job (project_id, paper_position, pdf_sha256, kind, profile, reader_fingerprint, "
              "per_paper_limit_usd, visit_sha256, requested_by) VALUES (:p, 3, :h, 're_read', :prof, :fp, 10, :v, :by) "
              "RETURNING id", p=pid, h=sha(PAPER3), prof=FZ.PROFILE, fp=FZ.V2_FROZEN, v="e" * 64, by=MARK["person"])
    J.claim_next(w.e, "worker-1")
    return pid, j


def bind_both(w, j):
    return {r: dispatch.bind_reading(w.e, j, r) for r in dispatch.READING_ROLES}


def audit(w, function=None):
    return w.rows("SELECT role, stage, function, allowed, detail FROM audit_log WHERE stage = 'reading'"
                  + (" AND function = :f" if function else "") + " ORDER BY id", f=function)


# --- binding --------------------------------------------------------------------------------------------------------

def test_both_roles_bind_to_a_running_job_and_read_exactly_their_two_fields(w):
    _, j = planted_world(w)
    accesses = bind_both(w, j)
    for role, access in accesses.items():
        assert (access.context.role, access.context.stage, access.context.reading_job_id, access.context.run_id) == \
               (role, "reading", j, None)
        paper = access.get("reading_paper")
        assert paper == {"data_file": "data/papers/spall/Paper3.pdf", "pdf": None, "pdf_sha256": sha(PAPER3),
                         "paper_id": "Paper3"}
        assert access.get("reading_profile")["profile"] == FZ.PROFILE
        with pytest.raises(AccessDenied, match="not on the role's list"):
            access.get("claim")
    assert {(r, f, a) for r, _, f, a, _ in audit(w, "bind")} == {("reader", "bind", True), ("figure_reader", "bind", True)}


@pytest.mark.parametrize("role", ["planner", "extractor", "analyst", "invalid-role"])
def test_no_other_role_binds_to_a_reading(w, role):
    _, j = planted_world(w)
    with pytest.raises(AccessDenied, match="only for the reader or the Figure Reader"):
        dispatch.bind_reading(w.e, j, role)
    assert audit(w, "bind")[-1][3] is False


@pytest.mark.parametrize("state", ["queued", "stop asked", "ended"])
def test_a_reading_that_is_not_running_or_has_a_stop_asked_cannot_be_bound(w, state):
    pid, j = planted_world(w)
    if state == "queued":
        j = w.val("INSERT INTO reading_job (project_id, paper_position, pdf_sha256, kind, profile, reader_fingerprint, "
                  "per_paper_limit_usd, visit_sha256, requested_by) VALUES (:p, 3, :h, 're_read', :prof, :fp, 3, :v, "
                  "'x') RETURNING id", p=pid, h=sha(PAPER3), prof=FZ.PROFILE, fp=FZ.V2_FROZEN, v="f" * 64)
    elif state == "stop asked":
        w.run_sql("UPDATE reading_job SET stop_requested_at = now(), stop_requested_by = 'v' WHERE id = :j", j=j)
    else:
        J.end(w.e, j, "failed", "error", "x")
    with pytest.raises(AccessDenied, match="no longer at the stage"):
        dispatch.bind_reading(w.e, j, "reader")


def test_an_unknown_reading_job_is_a_logged_failure(w):
    with pytest.raises(AccessFailed):
        dispatch.bind_reading(w.e, 999_999, "reader")
    with pytest.raises(TypeError):
        dispatch.bind_reading(w.e, "1", "reader")


def test_a_binding_stops_holding_when_a_stop_is_asked(w):
    _, j = planted_world(w)
    access = dispatch.bind_reading(w.e, j, "reader")
    w.run_sql("UPDATE reading_job SET stop_requested_at = now(), stop_requested_by = 'v' WHERE id = :j", j=j)
    with pytest.raises(AccessDenied, match="no longer at the stage"):
        access.get("reading_profile")


# --- the client sends only through its binding ------------------------------------------------------------------------

def _request(purpose="read_paper"):
    return dict(model="claude-sonnet-5-5", system="s", messages=[{"role": "user", "content": "x"}], max_tokens=100,
                purpose=purpose, paper="Paper3", profile=FZ.PROFILE)


@pytest.mark.parametrize("how", ["none", "another job", "the other role"])
def test_a_request_without_its_own_binding_sends_nothing_and_is_logged(w, how):
    pid, j = planted_world(w)
    if how == "none":
        accesses = None
    elif how == "another job":
        j2 = w.val("INSERT INTO reading_job (project_id, paper_position, pdf_sha256, kind, profile, reader_fingerprint, "
                   "per_paper_limit_usd, visit_sha256, requested_by) VALUES (:p, 3, :h, 're_read', :prof, :fp, 3, :v, "
                   "'x') RETURNING id", p=pid, h=sha(PAPER3), prof=FZ.PROFILE, fp=FZ.V2_FROZEN, v="f" * 64)
        J.claim_next(w.e, "worker-1")
        accesses = bind_both(w, j2)
    else:
        accesses = {"figure_reader": dispatch.bind_reading(w.e, j, "figure_reader"),
                    "reader": dispatch.bind_reading(w.e, j, "figure_reader")}
    sdk = RC.FakeSDK(RC.FakeMessage("{}"))
    c = RCL.RecordedClient(w.e, j, sdk_client=sdk, accesses=accesses)
    with pytest.raises(RCL.AccessRefused):
        c.send(**_request())
    assert sdk.sent == [] and sdk.counted == []
    assert w.val("SELECT count(*) FROM model_call WHERE reading_job_id = :j", j=j) == 0
    assert audit(w, "bind")[-1][3] is False and audit(w, "bind")[-1][4]["code"] == "not_bound"


def test_a_request_after_the_reading_ended_sends_nothing(w):
    _, j = planted_world(w)
    sdk = RC.FakeSDK(RC.FakeMessage("{}"))
    c = RCL.RecordedClient(w.e, j, sdk_client=sdk, accesses=bind_both(w, j))
    J.end(w.e, j, "failed", "error", "x")
    with pytest.raises(RCL.AccessRefused, match="no longer holds"):
        c.send(**_request())
    assert sdk.sent == []


def test_every_request_reads_through_its_binding_first(w):
    _, j = planted_world(w)
    c = RCL.RecordedClient(w.e, j, sdk_client=RC.FakeSDK(RC.FakeMessage("{}"), RC.FakeMessage("{}")),
                           accesses=bind_both(w, j))
    c.send(**_request("read_paper"))
    c.send(**_request("figure_reader"))
    reads = [(r, a) for r, _, f, a, _ in audit(w, "reading_profile")]
    assert reads == [("reader", True), ("figure_reader", True)]


# --- what reaches the model: the complete input, and planted values ---------------------------------------------------

class Responder(RC.FakeSDK):
    """Answers each request by its kind: the text reading, the formula turn, the locator (one figure on the first page
    it is asked about), and every other Figure Reader ask with an empty answer (the frozen failure path)."""

    def __init__(self):
        super().__init__()
        sdk, located = self, []

        class Messages:
            def count_tokens(self, **kw):
                sdk.counted.append(kw)
                return type("C", (), {"input_tokens": 20_000})()

            def stream(self, **kw):
                sdk.sent.append(kw)
                schema = (kw.get("output_config") or {}).get("format", {}).get("schema", {})
                if kw.get("tools"):
                    answer = {"additions": [], "notes": ""}
                elif "records" in (schema.get("required") or []):
                    answer = TR.ANSWER
                elif "figures" in (schema.get("required") or []) and not located:
                    located.append(1)
                    answer = {"figures": [{"figure": 1, "panel": None, "kind": "data_plot", "box": [0.1, 0.1, 0.9, 0.5],
                                           "x_quantity": "x", "y_quantity": "y"}]}
                elif "figures" in (schema.get("required") or []):
                    answer = {"figures": []}
                else:
                    answer = {}
                message = RC.FakeMessage(json.dumps(answer), model=kw["model"])

                class Stream:
                    def __enter__(self):
                        return self

                    def __exit__(self, *a):
                        return False

                    def get_final_message(self):
                        return message
                return Stream()

        self.messages = Messages()


def _read(w, tmp_path):
    _, j = planted_world(w)
    accesses = bind_both(w, j)
    sdk = Responder()
    client = RCL.RecordedClient(w.e, j, sdk_client=sdk, accesses=accesses)
    paper = accesses["reader"].get("reading_paper")
    work = tmp_path / "work"
    out = SR.read_paper(REPO / paper["data_file"], paper["paper_id"], client, work)
    return j, sdk, out, work


def test_no_planted_value_reaches_any_request(w, tmp_path):
    from hypocurate.offline import plan as PL
    j, sdk, out, _ = _read(w, tmp_path)
    assert out["outcome"] == "read" and len(sdk.sent) >= 5
    sent = json.dumps([sdk.sent, sdk.counted], default=str)
    for name, marker in MARK.items():
        assert marker not in sent, name
    plan = PL.load(FZ.PROFILE, P.load(FZ.PROFILE))
    profile_text = json.dumps(P.load(FZ.PROFILE), default=dict) + (P.HERE / "spall_strength_v2.reading.md").read_text()
    plan_words = {v for v in _strings(plan) if len(v) >= 25 and v not in profile_text}
    assert plan_words and not [v for v in plan_words if v in sent]


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from _strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v)


def test_every_request_s_input_is_accounted_for(w, tmp_path):
    from hypocurate.reader import agent as AG
    from hypocurate.reader import read as RD
    from hypocurate.reader import records as R
    from hypocurate.reader.figures import plots as L
    from hypocurate.reader.figures import reader_model as M
    from hypocurate.reader.v2 import by_eye as BE
    from hypocurate.reader.v2 import read as RD2
    j, sdk, out, work = _read(w, tmp_path)
    p2, p1 = P.load(FZ.PROFILE), P.load(FZ.FORMULA_PROFILE)
    pdf_b64 = base64.standard_b64encode(PAPER3.read_bytes()).decode("ascii")
    base = json.loads((work / "Paper3.v2_text.json").read_text())
    systems = {"text": RD2.system_prompt(p2, RD.TEXT_ONLY_TAGS),
               "formula": "\n\n".join([RD.ROLE, P.instructions(p1), RD.field_definitions(p1), AG.FORMULA_PASS_NOTE]),
               "figure": M.SYSTEM}
    asks = {v for mod in (M, BE) for k, v in vars(mod).items() if k.endswith("_ASK") and isinstance(v, str)}
    text_asks = {b["text"] for b in RD.user_content(RD.Paper("Paper3", PAPER3), "pdf", None) if b.get("type") == "text"}
    head = f"The figure is from the paper whose first page begins:\n{L.paper_head(PAPER3)}\n\n"
    formula_text = ("The records already read from this paper:\n\n" + AG.records_text(R.from_saved(base["records"]))
                    + "\n\nAdd the values that can be calculated.")
    seen_kinds = set()
    for kw in sdk.sent:
        assert kw.get("thinking") is None
        content = kw["messages"][0]["content"]
        if kw["system"] == systems["text"]:
            kind = "text"
            assert kw.get("tools") is None
        elif kw["system"] == systems["formula"]:
            kind = "formula"
            assert kw["tools"] == [AG.calculate_tool(p1)]
        elif kw["system"] == systems["figure"]:
            kind = "figure"
            assert kw.get("tools") is None
        else:
            raise AssertionError(f"a system prompt the frozen code does not build: {kw['system'][:80]!r}")
        seen_kinds.add(kind)
        assert len(kw["messages"]) == 1 and kw["messages"][0]["role"] == "user"
        for block in content:
            t = block["type"]
            if t == "document":
                assert kind in ("text", "formula") and block["source"]["data"] == pdf_b64
            elif t == "image":
                assert kind == "figure" and block["source"]["media_type"] == "image/png"
                assert base64.b64decode(block["source"]["data"])[:8] == b"\x89PNG\r\n\x1a\n"
            elif t == "text":
                s = block["text"]
                if kind == "text":
                    assert s in text_asks
                elif kind == "formula":
                    assert s == formula_text
                else:
                    assert s in asks or (s.startswith(head) and s[len(head):] in asks), s[:120]
            else:
                raise AssertionError(f"an unexpected block: {t}")
    assert seen_kinds == {"text", "formula", "figure"}
    assert [k["messages"] for k in sdk.counted] == [k["messages"] for k in sdk.sent]
