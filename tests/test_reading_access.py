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
# C (safeguard 2, round 1): a second world in which everything rule 2 keeps from the reader differs
MARK_B = {"claim": "OTHER-CLAIM-77c0", "other_paper": "OTHER-PAPER-19fe", "this_paper": "OTHER-STORED-a4d2",
          "person": "OTHER-PERSON-6b31"}
LOCATED_BOX = [0.1, 0.1, 0.9, 0.5]           # where the simulated locator reply puts the one figure
H = "a" * 64


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


@pytest.fixture
def w(db):
    return World(db)


def _value(text_, quote):
    return json.dumps({"field": "spall_strength", "tag": "stated", "text": text_, "quote": quote})


def planted_world(w, variant=0, job=None, label=None):
    """The spall example as stored, with markers where the reader must never look; a running re-read of Paper 3.
    Variant 1 differs in everything rule 2 keeps from the reader: the claim's words and its direction (reversed), the
    plan, both papers' stored values and titles, and the person who asked. `job` overrides columns of the job;
    `label` replaces the read paper's label."""
    marks = (MARK, MARK_B)[variant]
    claim = (f"Spall strength rises with strain rate. {marks['claim']}",
             f"Spall strength falls as strain rate rises. {marks['claim']}")[variant]
    plan_key, plan_sha, value = (("spall_strength_v2_1", H, "1.5"), ("spall_strength_v2", "c" * 64, "2.7"))[variant]
    pid = w.val("INSERT INTO project (slug, version, bundle_sha256, kind, title, claim, profile, profile_sha256, "
                "plan_key, plan_sha256, plan_after_data, created_by) VALUES (:slug, 1, :h, 'example', 'Spall', "
                ":claim, 'spall_strength_v2_1', :h, :plan, :plan_sha, true, 'loader') RETURNING id",
                h=H, claim=claim, slug=("spall-access", "spall-access-b")[variant], plan=plan_key, plan_sha=plan_sha)
    for pos, path, mark in ((3, PAPER3, marks["this_paper"]), (1, PAPER1, marks["other_paper"])):
        pp = w.val("INSERT INTO project_paper (project_id, position, label, data_file, pdf_sha256, material, title) "
                   "VALUES (:p, :pos, :l, :f, :h, :m, :t) RETURNING id", p=pid, pos=pos,
                   l=label if label and pos == 3 else f"Paper {pos}",
                   f=f"data/papers/spall/{path.name}", h=sha(path), m=mark, t=f"Title {mark}")
        r = w.val("INSERT INTO reading (project_paper_id, kind, reader, reader_sha256, profile, profile_sha256, read_at, "
                  "cost_usd, cost_source, source_sha256, paper_info, imported_by) VALUES (:pp, 'imported', 'v2', :h, "
                  "'spall_strength_v2_1', :h, now(), 1, 'Stage A ledger', :h, CAST(:info AS jsonb), 'loader') "
                  "RETURNING id", pp=pp, h=H, info=json.dumps({"note": mark}))
        rec = w.val("INSERT INTO reader_record (reading_id, position, label, possible_duplicate, seen_only_in_figures) "
                    "VALUES (:r, 0, :l, false, '[]') RETURNING id", r=r, l=f"Shot {mark}")
        w.val("INSERT INTO reader_value (record_id, position, field, text, tag, status, used, raw, quote) VALUES "
              "(:rec, 0, 'spall_strength', :t, 'stated', 'usable', true, CAST(:raw AS jsonb), :q) RETURNING id",
              rec=rec, t=f"{value} {mark}", raw=_value(f"{value} {mark}", mark), q=mark)
    cols = {"prof": FZ.PROFILE, "fp": FZ.V2_FROZEN}
    cols.update({{"profile": "prof", "reader_fingerprint": "fp"}[k]: v for k, v in (job or {}).items()})
    j = w.val("INSERT INTO reading_job (project_id, paper_position, pdf_sha256, kind, profile, reader_fingerprint, "
              "per_paper_limit_usd, visit_sha256, requested_by) VALUES (:p, 3, :h, 're_read', :prof, :fp, 10, :v, :by) "
              "RETURNING id", p=pid, h=sha(PAPER3), v="e" * 64, by=marks["person"], **cols)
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
                    answer = {"figures": [{"figure": 1, "panel": None, "kind": "data_plot", "box": LOCATED_BOX,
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


def _read(w, tmp_path, monkeypatch):
    """A whole reading through the reading process (`child.do_job`, safeguard 2 review, round 1, F): the bindings,
    the paper through the reader's access object and its hash check, and the Stopping wrapper are on the path."""
    _, j = planted_world(w)
    status, sdk = _do_job(w, j, tmp_path / "work", monkeypatch)
    return j, sdk, status, tmp_path / "work" / "reading"


def test_no_planted_value_reaches_any_request(w, tmp_path, monkeypatch):
    from hypocurate.offline import plan as PL
    j, sdk, status, _ = _read(w, tmp_path, monkeypatch)
    assert status == "finished" and len(sdk.sent) >= 5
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


def test_every_request_s_input_is_accounted_for(w, tmp_path, monkeypatch):
    from hypocurate.reader import agent as AG
    from hypocurate.reader import read as RD
    from hypocurate.reader import records as R
    from hypocurate.reader.figures import plots as L
    from hypocurate.reader.figures import reader_model as M
    from hypocurate.reader.v2 import by_eye as BE
    from hypocurate.reader.v2 import read as RD2
    j, sdk, status, work = _read(w, tmp_path, monkeypatch)
    assert status == "finished"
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


# --- the second model's review of safeguard 2, round 1 (owner, 2026-12-01) -------------------------------------------

def _do_job(w, j, work, monkeypatch, sdk=None):
    """F: the reading through the reading process's own path (`child.do_job`): the job's bindings, the paper taken
    through the reader's access object and checked against the job's hash, and the Stopping wrapper. Only the work
    folder is kept (it is normally removed) so the test can read what the reading wrote."""
    from types import SimpleNamespace
    sdk = sdk or Responder()
    work.mkdir(parents=True)
    monkeypatch.setattr(CH, "tempfile", SimpleNamespace(mkdtemp=lambda prefix="": str(work)))
    monkeypatch.setattr(CH, "shutil", SimpleNamespace(rmtree=lambda *a, **k: None))
    factory = lambda job, engine: (RCL.RecordedClient(engine, job.id, sdk_client=sdk), False)  # noqa: E731
    return CH.do_job(w.e, j, client_factory=factory), sdk


def _expected_images(tmp_path):
    """A: the images the trusted code makes from the fixture PDF, made again here by the same trusted code: every page
    with a figure caption at the locator's 100 dpi, and the crop at the box the simulated locator reply names (widened
    by the locator's margin, as `locate.locate_figures` does), at the Figure Reader's resolution."""
    from hypocurate.reader.figures import locate as LOC
    from hypocurate.reader.figures import plots as L
    out = tmp_path / "expected"
    out.mkdir()
    L.worker("pages", str(PAPER3), str(LOC.PAGE_DPI), str(out))
    pages = json.loads((out / "pages.json").read_text())
    pg = pages[0]                                     # the simulated locator names one figure on the first page asked
    left, top, right, bottom = LOCATED_BOX
    mx, my = LOC.MARGIN
    box = [max(0.0, left - mx) * pg["width"], max(0.0, top - my) * pg["height"],
           min(1.0, right + mx) * pg["width"], min(1.0, bottom + my) * pg["height"]]
    crop = L.Crop("Paper3_fig1", PAPER3, pg["page"], box, out)
    crop_png, _ = crop.render(L.FIRST_DPI)
    return [Path(p["png"]).read_bytes() for p in pages], crop_png.read_bytes()


def _check_every_request(sdk, work, tmp_path):
    """A and B: every field of every request equals what the frozen code builds from the fixture PDF and the locked
    profiles; every image equals the trusted render; every token count sends exactly its request's fields."""
    from hypocurate.reader import agent as AG
    from hypocurate.reader import read as RD
    from hypocurate.reader import records as R
    from hypocurate.reader.figures import plots as L
    from hypocurate.reader.figures import reader_model as M
    from hypocurate.reader.v2 import by_eye as BE
    from hypocurate.reader.v2 import read as RD2
    p2, p1 = P.load(FZ.PROFILE), P.load(FZ.FORMULA_PROFILE)
    paper = RD.Paper("Paper3", PAPER3)
    pdf_b64 = base64.standard_b64encode(PAPER3.read_bytes()).decode("ascii")
    fmt = lambda effort, schema: {"effort": effort, "format": {"type": "json_schema", "schema": schema}}  # noqa: E731
    text_request = {"model": RD.READER_MODEL, "system": RD2.system_prompt(p2, RD.TEXT_ONLY_TAGS),
                    "messages": [{"role": "user", "content": RD.user_content(paper, "pdf", None)}],
                    "max_tokens": RD2.V2_MAX_TOKENS,
                    "output_config": fmt(RD.READER_EFFORT, RD2.output_schema(p2, RD.TEXT_ONLY_TAGS))}
    base = json.loads((work / "reading" / "Paper3.v2_text.json").read_text())
    formula_request = {
        "model": RD.READER_MODEL,
        "system": "\n\n".join([RD.ROLE, P.instructions(p1), RD.field_definitions(p1), AG.FORMULA_PASS_NOTE]),
        "messages": [{"role": "user", "content": [
            {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": pdf_b64},
             "cache_control": {"type": "ephemeral"}},
            {"type": "text", "text": "The records already read from this paper:\n\n"
                                     + AG.records_text(R.from_saved(base["records"]))
                                     + "\n\nAdd the values that can be calculated."}]}],
        "max_tokens": RD.READER_MAX_TOKENS, "tools": [AG.calculate_tool(p1)],
        "output_config": fmt(RD.READER_EFFORT, AG.additions_schema(p1))}
    pages, crop = _expected_images(tmp_path)
    b64 = lambda b: base64.standard_b64encode(b).decode("ascii")  # noqa: E731
    head = f"The figure is from the paper whose first page begins:\n{L.paper_head(PAPER3)}\n\n"
    # each Figure Reader ask the frozen code can send: its schema, and whether the paper's opening text goes before it
    asks = {M.LOCATE_ASK: (M.LOCATE_SCHEMA, False), M.TICKS_ASK: (M.TICKS_SCHEMA, False),
            M.MARKERS_ASK: (M.MARKERS_SCHEMA, True), M.TRACES_ASK: (M.TRACES_SCHEMA, True),
            M.INSPECT_ASK: (M.INSPECT_SCHEMA, False), BE.TRACES_ASK: (BE.TRACES_SCHEMA, True),
            BE.PLOT_ASK: (BE.PLOT_SCHEMA, True)}
    kinds, located, cropped = [], 0, 0
    for kw in sdk.sent:
        if kw.get("system") == text_request["system"]:
            kinds.append("text")
            assert kw == text_request
        elif kw.get("system") == formula_request["system"]:
            kinds.append("formula")
            assert kw == formula_request
        else:
            kinds.append("figure")
            words = kw["messages"][0]["content"][-1]["text"]
            ask = words[len(head):] if words.startswith(head) else words
            schema, headed = asks[ask]
            if ask == M.LOCATE_ASK:
                png = pages[located]                   # the locator sees each captioned page in turn
                located += 1
            else:
                png = crop
                cropped += 1
            expected = {"model": M.FIGURE_MODEL, "system": M.SYSTEM,
                        "messages": [{"role": "user", "content": [
                            {"type": "image",
                             "source": {"type": "base64", "media_type": "image/png", "data": b64(png)}},
                            {"type": "text", "text": (head if headed else "") + ask}]}],
                        "max_tokens": M.FIGURE_MAX_TOKENS, "output_config": fmt(M.FIGURE_EFFORT, schema)}
            assert kw == expected, ask[:60]
    assert set(kinds) == {"text", "formula", "figure"} and located >= 1
    # Round 2, additional finding 3: the image comparison ran. The locator saw every captioned page of the fixture,
    # and at least one Figure Reader request other than the locator's carried the crop, compared above.
    assert located == len(pages) and cropped >= 1
    assert len(sdk.counted) == len(sdk.sent)
    for count, kw in zip(sdk.counted, sdk.sent):
        assert count == {k: kw[k] for k in ("model", "system", "messages", "tools") if k in kw}
    return kinds


def test_every_field_of_every_request_and_token_count_through_the_reading_process(w, tmp_path, monkeypatch):
    """A, B and F (safeguard 2, round 1): through `child.do_job`, every request's model, system prompt, messages
    (with each image compared, byte for byte, with the trusted render of the fixture PDF), tools, output settings and
    schema, output limit and the absence of thinking are what the frozen code builds; each token count sends exactly
    its request's model, system prompt, messages and tools. Real rendering and cropping, with a simulated locator
    reply."""
    _, j = planted_world(w)
    status, sdk = _do_job(w, j, tmp_path / "work", monkeypatch)
    assert status == "finished"
    kinds = _check_every_request(sdk, tmp_path / "work", tmp_path)
    assert kinds.count("text") == 2 and kinds.count("formula") == 1


def test_what_rule_2_keeps_from_the_reader_changes_no_byte_of_any_request(w, tmp_path, monkeypatch):
    """C: the same paper read twice through the reading process, with the PDF, the locked profile and the simulated
    replies held fixed, and everything rule 2 keeps from the reader different: the claim's words, its direction
    reversed, the plan, the other paper's stored values, this paper's earlier stored values and the person who asked.
    Every request and every token count is the same, byte for byte."""
    _, ja = planted_world(w)
    status_a, a = _do_job(w, ja, tmp_path / "a", monkeypatch)
    _, jb = planted_world(w, variant=1)
    status_b, b = _do_job(w, jb, tmp_path / "b", monkeypatch)
    assert status_a == status_b == "finished" and len(a.sent) >= 5
    assert json.dumps(a.sent) == json.dumps(b.sent)
    assert json.dumps(a.counted) == json.dumps(b.counted)


@pytest.mark.parametrize("column,value", [("profile", "spall_strength_v2"), ("reader_fingerprint", "f" * 64)])
def test_a_job_whose_profile_or_fingerprint_is_not_the_runner_s_is_refused_before_any_request(w, tmp_path, monkeypatch,
                                                                                            column, value):
    """E (other finding 1): the runner reads with `freeze.PROFILE` and the frozen reader; a job naming anything else
    ends failed, with the reason, before any request or token count."""
    _, j = planted_world(w, job={column: value})
    status, sdk = _do_job(w, j, tmp_path / "work", monkeypatch)
    assert status == "failed" and sdk.sent == [] and sdk.counted == []
    reason, error = w.rows("SELECT end_reason, error FROM reading_job WHERE id = :j", j=j)[0]
    assert reason == "error" and error.startswith("The reading was refused before any request:") and value in error
    assert w.rows("SELECT id FROM model_call WHERE reading_job_id = :j", j=j) == []


def _ask_stop(w, j):
    w.run_sql("UPDATE reading_job SET stop_requested_at = now(), stop_requested_by = 'v' WHERE id = :j", j=j)


def test_a_stop_asked_after_both_bindings_and_before_the_paper_is_read_ends_the_reading_stopped(w, tmp_path,
                                                                                               monkeypatch):
    """Round 2, additional finding 1: a stop committed after both roles are bound and before the paper is taken
    through the reader's access object ends the reading stopped by the visitor, not failed: no token count, no
    request, no call recorded."""
    _, j = planted_world(w)
    real, seen = CH._paper, []

    def stop_then_read(access, work):
        seen.append(access.context.role)
        _ask_stop(w, j)
        return real(access, work)
    monkeypatch.setattr(CH, "_paper", stop_then_read)
    status, sdk = _do_job(w, j, tmp_path / "work", monkeypatch)
    assert seen == ["reader"]
    assert {role for role, _, _, allowed, _ in audit(w, "bind") if allowed} == set(dispatch.READING_ROLES)
    assert status == "stopped" and sdk.sent == [] and sdk.counted == []
    assert w.rows("SELECT status, end_reason FROM reading_job WHERE id = :j", j=j) == [("stopped", "visitor")]
    assert w.rows("SELECT id FROM model_call WHERE reading_job_id = :j", j=j) == []


@pytest.mark.parametrize("label", ["Paper/3", "../Paper 3", "Paper.3", "Paper\\3", "Papier\u00e93"])
def test_a_paper_whose_name_is_not_a_single_safe_file_name_is_refused_before_any_request(w, tmp_path, monkeypatch,
                                                                                       label):
    """Round 2, additional finding 2: the paper's id (an example's label without whitespace) is put into file names
    in the work folder. Nothing in the loader or the database makes it one safe file-name component, so the reading
    process checks it (letters, digits, dash and underscore only) before any path is built from it, and ends the
    reading failed with the reason, before any token count or request."""
    _, j = planted_world(w, label=label)
    status, sdk = _do_job(w, j, tmp_path / "work", monkeypatch)
    assert status == "failed" and sdk.sent == [] and sdk.counted == []
    reason, error = w.rows("SELECT end_reason, error FROM reading_job WHERE id = :j", j=j)[0]
    assert reason == "error" and error.startswith("The reading was refused before any request:")
    assert "letters, digits, dash and underscore" in error
    assert w.rows("SELECT id FROM model_call WHERE reading_job_id = :j", j=j) == []
    assert sorted(p.name for p in (tmp_path / "work").iterdir()) == ["paper.pdf"]


@pytest.mark.parametrize("paper_id,safe", [("Paper3", True), ("Upload12", True), ("Paper_3-b", True), ("", False),
                                           ("Paper/3", False), ("..", False), (".", False), ("Paper.3", False)])
def test_the_paper_id_check_allows_only_letters_digits_dash_and_underscore(paper_id, safe):
    """The same check for an upload's id (`Upload` and the project's number, so safe by construction) and an
    example's."""
    assert CH.safe_paper_id(paper_id) is safe


class _PaperAccess:
    def __init__(self, got):
        self.got = got

    def get(self, field):
        assert field == "reading_paper"
        return self.got


def test_an_example_file_that_resolves_outside_data_papers_is_refused_before_it_is_opened(tmp_path, monkeypatch):
    """G (point 4): the path is resolved and refused unless it is inside data/papers/, before the file is opened:
    a path that climbs out, and a link inside data/papers/ that points outside."""
    opened = []
    real = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda self: opened.append(self) or real(self))
    target = REPO / "pyproject.toml"
    got = {"data_file": "data/papers/../../pyproject.toml", "pdf": None, "pdf_sha256": sha(target), "paper_id": "x"}
    opened.clear()
    with pytest.raises(ValueError, match="not inside data/papers"):
        CH._paper(_PaperAccess(got), tmp_path)
    assert opened == []
    repo = tmp_path / "repo"
    (repo / "data/papers/spall").mkdir(parents=True)
    (tmp_path / "outside.pdf").write_bytes(b"%PDF-1.4 outside")
    (repo / "data/papers/spall/linked.pdf").symlink_to(tmp_path / "outside.pdf")
    monkeypatch.setattr(CH, "REPO", repo)
    got = {"data_file": "data/papers/spall/linked.pdf", "pdf": None, "pdf_sha256": sha(tmp_path / "outside.pdf"),
           "paper_id": "x"}
    opened.clear()
    with pytest.raises(ValueError, match="not inside data/papers"):
        CH._paper(_PaperAccess(got), tmp_path)
    assert opened == []


@pytest.mark.parametrize("other", [{"run_id": 1}, {"invocation_id": 1}, {"source_key": "mpea"},
                                   {"agent_setting_id": 1}, {"source_version_id": 1}, {"document_parse_id": 1}])
def test_a_reading_context_refuses_any_other_identifier(other):
    """H (point 7): a reading context names its reading job and nothing else."""
    from hypocurate.access.context import AccessContext
    AccessContext(None, "reader", "reading", reading_job_id=5)
    kw = {"run_id": None, **other}
    with pytest.raises(ValueError, match="names only its reading job"):
        AccessContext(kw.pop("run_id"), "reader", "reading", reading_job_id=5, **kw)
