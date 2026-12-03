"""Stage B merge 2, step 10: the light upload (merge 2 plan, sections 0 and 1; owner's decisions of 2026-11-29).

A signed-in visitor uploads one PDF from the spall example's Papers screen. It becomes a small project of its own
(kind uploaded_paper, four steps: Papers, Reading, Records, Export), read once by the site's reader as a reading job of
kind first_read under the same three caps as a re-read. Its records are shown read-only with their sources and a fixed
line about what the reader does not check, and export as a CSV built from its reading. It is kept until a signed-in
visitor deletes it, after one confirmation; its PDF and records are then deleted and the project row stays as a stub,
with the model calls and the reading's events kept. The Papers screen says how much disk uploads use, as information.
Uploads are never seen without signing in. No model is called here."""
from __future__ import annotations

import hashlib
import re

import pytest
from sqlalchemy import text

from hypocurate.db import models as M
from hypocurate.projects import uploads as U
from hypocurate.reading import child as CH
from hypocurate.reading import freeze as FZ
from hypocurate.reading import jobs as J
from test_web_projects import load, own, stored  # noqa: F401 (fixture)
from test_web_runs import NAME, make_client, plain, signed_in, token

SLUG = "spall-test"
PDF = b"%PDF-1.4\n% a test file, not a paper\n1 0 obj << >> endobj\ntrailer << >>\n%%EOF\n"


@pytest.fixture(autouse=True)
def published(monkeypatch):
    from hypocurate.web import app as A
    monkeypatch.setattr(A, "OPEN_PROJECT_SLUGS", frozenset({SLUG}))


def one(engine, sql, **kw):
    with engine.connect() as c:
        return c.execute(text(sql), kw).scalar()


def upload(c, data=PDF, name="shots.pdf", tok=None):
    return c.post(f"/projects/{SLUG}/upload", data={"csrf_token": token(c) if tok is None else tok},
                  files={"file": (name, data, "application/pdf")}, follow_redirects=False)


def made(resp) -> tuple[str, int]:
    m = re.fullmatch(r"/projects/(upload-[0-9a-f]{12})/reading\?job=(\d+)", resp.headers["location"])
    assert m, resp.headers.get("location")
    return m.group(1), int(m.group(2))


def finish(engine, j, labels=("S1",), value=1.25):
    """The upload's job claimed and its reading stored, as the reading process stores it."""
    J.claim_next(engine, "worker-1")
    with engine.connect() as conn:
        job = conn.execute(text("SELECT * FROM reading_job WHERE id = :j"), dict(j=j)).one()
    records = [{"index": i, "label": lab, "possible_duplicate": False, "seen_only_in_figures": [],
                "used": {"spall_strength": 0},
                "values": [{"field": "spall_strength", "text": f"{value}", "unit": "GPa", "value": value,
                            "tag": "stated", "labels": [], "status": "usable", "page": 3, "location": "Table 1",
                            "quote": f"{value} GPa"}]} for i, lab in enumerate(labels)]
    CH.store(engine, job, {"paper": {}, "records": records}, "read", FZ.V2_FROZEN, "b" * 64)


# --- the card ---------------------------------------------------------------------------------------------------------

def test_the_upload_card_is_on_the_spall_example_s_papers_screen_for_signed_in_visitors_only(own):
    engine, url = own
    load(engine, stored())
    page = signed_in(engine, url).get(f"/projects/{SLUG}/papers").text
    card = re.search(r'<section class="card upload-card".*?</section>', page, re.S).group(0)
    assert f'action="/projects/{SLUG}/upload"' in card and 'enctype="multipart/form-data"' in card
    assert 'type="file"' in card and 'accept=".pdf,application/pdf"' in card and 'type="checkbox"' not in card
    s = plain(card)
    assert "Add your own paper" in s and "PDF only, up to 50 MB" in s
    # the acceptance claim in the second model's words (packet review, its reply to the answer paste, 2026-12-03)
    assert ("PDF only, up to 50 MB. A file can pass the upload checks and still be unreadable. If the reader cannot "
            "open it or finds no pages, the reading fails before any model request.") in s
    assert "A damaged PDF is accepted" not in s
    assert "Spall strength, the only property with a reader profile today" in s
    assert "visible to everyone who signs in with the site's password, until someone deletes it" in s
    assert "upload-card" not in make_client(engine, url).get(f"/projects/{SLUG}/papers").text


# --- the upload -------------------------------------------------------------------------------------------------------

def test_an_upload_makes_a_project_with_its_pdf_and_queues_its_first_reading(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, j = made(upload(c))
    with engine.connect() as conn:
        p = conn.execute(text("SELECT * FROM project WHERE slug = :s"), dict(s=slug)).mappings().one()
        f = conn.execute(text("SELECT * FROM uploaded_pdf WHERE project_id = :p"), dict(p=p["id"])).mappings().one()
        pp = conn.execute(text("SELECT * FROM project_paper WHERE project_id = :p"), dict(p=p["id"])).mappings().one()
        job = conn.execute(text("SELECT * FROM reading_job WHERE id = :j"), dict(j=j)).mappings().one()
    assert (p["kind"], p["title"], p["profile"], p["created_by"], p["version"]) == \
        ("uploaded_paper", "Paper: shots.pdf", FZ.PROFILE, NAME, 1)
    assert (bytes(f["pdf"]), f["file_name"], f["uploaded_by"], f["pdf_sha256"]) == \
        (PDF, "shots.pdf", NAME, hashlib.sha256(PDF).hexdigest())
    assert (pp["position"], pp["label"], pp["uploaded_pdf_id"], pp["pdf_sha256"]) == (1, "shots.pdf", f["id"],
                                                                                        f["pdf_sha256"])
    assert (job["kind"], job["status"], job["project_id"], job["paper_position"], job["requested_by"]) == \
        ("first_read", "queued", p["id"], 1, NAME)
    assert one(engine, "SELECT count(*) FROM reading_event WHERE job_id = :j AND kind = 'queued'", j=j) == 1


@pytest.mark.parametrize("data, name, words", [
    (b"not a pdf at all", "shots.pdf", "The file is not a PDF."),
    (b"", "shots.pdf", "The file is empty."),
    (PDF, "shots.txt", "Only a file whose name ends in .pdf can be uploaded."),
    (PDF, ".pdf", "Only a file whose name ends in .pdf can be uploaded."),
])
def test_an_upload_is_refused_with_its_reason_and_nothing_is_stored(own, data, name, words):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    resp = upload(c, data, name)
    assert resp.status_code == 303 and resp.headers["location"] == f"/projects/{SLUG}/papers#upload"
    assert f"Not uploaded: {words}" in plain(c.get(f"/projects/{SLUG}/papers").text)
    assert one(engine, "SELECT count(*) FROM project WHERE kind = 'uploaded_paper'") == 0
    assert one(engine, "SELECT count(*) FROM reading_job") == 0
    assert "Not uploaded" not in plain(c.get(f"/projects/{SLUG}/papers").text)      # said once


def test_a_file_over_the_size_limit_is_refused_before_it_is_stored(own, monkeypatch):
    engine, url = own
    load(engine, stored())
    monkeypatch.setattr(M, "UPLOAD_MAX_BYTES", len(PDF) - 1)
    c = signed_in(engine, url)
    upload(c)
    assert "Not uploaded: The file is larger than the limit of" in plain(c.get(f"/projects/{SLUG}/papers").text)
    assert one(engine, "SELECT count(*) FROM uploaded_pdf") == 0


def test_a_file_name_keeps_only_its_last_part_and_fits_the_database_s_limit():
    assert U.clean_file_name("C:\\papers\\old/../shots.PDF") == "shots.PDF"
    assert U.clean_file_name("  my\tshots .pdf ") == "my shots .pdf"
    long = U.clean_file_name("x" * 300 + ".pdf")
    assert len(long) == U.FILE_NAME_MAX == 200 and long.endswith(".pdf")
    for bad in ("", "   ", "notes.txt", ".pdf", "a/b/"):
        with pytest.raises(U.UploadRefused):
            U.clean_file_name(bad)


def test_uploads_count_against_the_visit_s_cap_like_re_reads(own, monkeypatch):
    engine, url = own
    load(engine, stored())
    monkeypatch.setenv("HYPOCURATE_CAP_PER_VISIT", "1")
    c = signed_in(engine, url)
    made(upload(c))
    upload(c, name="second.pdf")
    assert "Not uploaded: This visit has used its 1 reading; re-reads and uploads count together." in \
        plain(c.get(f"/projects/{SLUG}/papers").text)
    assert one(engine, "SELECT count(*) FROM project WHERE kind = 'uploaded_paper'") == 1


def test_upload_needs_sign_in_and_the_form_token(own):
    engine, url = own
    load(engine, stored())
    out = make_client(engine, url)
    resp = out.post(f"/projects/{SLUG}/upload", files={"file": ("shots.pdf", PDF, "application/pdf")})
    assert resp.status_code == 303 and resp.headers["location"] == "/login"
    assert upload(signed_in(engine, url), tok="wrong").status_code == 403
    assert one(engine, "SELECT count(*) FROM uploaded_pdf") == 0


def test_only_the_spall_example_takes_an_upload(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, _ = made(upload(c))
    resp = c.post(f"/projects/{slug}/upload", data={"csrf_token": token(c)},
                  files={"file": ("x.pdf", PDF, "application/pdf")})
    assert resp.status_code == 404


# --- the upload's own project -----------------------------------------------------------------------------------------

def test_an_upload_has_four_steps_and_opens_on_its_reading(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, j = made(upload(c))
    page = c.get(f"/projects/{slug}/reading?job={j}").text
    bar = re.search(r'<ol class="stepbar".*?</ol>', page, re.S).group(0)
    assert [plain(x) for x in re.findall(r"<a [^>]*>(.*?)</a>", bar, re.S)] == \
        ["1 Papers", "2 Reading", "3 Records", "4 Export"]
    for step in ("claim", "plan", "dataset", "result"):
        assert c.get(f"/projects/{slug}/{step}").status_code == 404
    assert c.get(f"/projects/{slug}").headers["location"] == f"/projects/{slug}/reading?job={j}"


def test_an_upload_s_reading_screen_says_reading_and_offers_no_comparison(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, j = made(upload(c))
    s = plain(c.get(f"/projects/{slug}/reading").text)          # the upload's own reading, without asking for it
    assert "Reading shots.pdf: waiting to start" in s
    assert "re-read" not in s.lower() and "stored records" not in s and "beside the stored" not in s
    assert "When it finishes You will see its labelled records, with where each value came from." in s
    finish(engine, j)
    s = plain(c.get(f"/projects/{slug}/reading").text)
    assert re.search(r"Reading shots\.pdf: finished in \d+ s", s) and "Compare with the stored reading" not in s
    assert f'href="/projects/{slug}/records"' in c.get(f"/projects/{slug}/reading").text


def test_a_finished_upload_s_records_carry_the_fixed_line_and_the_examples_do_not(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, j = made(upload(c))
    finish(engine, j, labels=("S1", "S2"))
    s = plain(c.get(f"/projects/{slug}/records").text)
    assert "shots.pdf, 2 records" in s and "S1" in s and "1.25" in s
    assert U.FIXED_LINE in s
    assert U.FIXED_LINE == ("This reader does not check whether a strain rate is tensile, compressive or a model "
                            "rate, and does not check that a figure point belongs to the right panel or inset.")
    assert U.FIXED_LINE not in plain(c.get(f"/projects/{SLUG}/records").text)
    v = one(engine, "SELECT v.id FROM reader_value v JOIN reader_record rr ON rr.id = v.record_id "
                    "WHERE rr.label = 'S2'")
    side = plain(c.get(f"/projects/{slug}/records?value={v}").text)
    assert "The paper says (p. 3): 1.25 GPa" in side


def test_an_upload_s_records_before_its_reading_has_finished_say_so(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, _ = made(upload(c))
    resp = c.get(f"/projects/{slug}/records")
    assert resp.status_code == 200 and "Not read yet: its records show here once its reading has finished." in \
        plain(resp.text)


def test_an_upload_s_csv_is_built_from_its_own_reading(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, j = made(upload(c))
    assert c.get(f"/projects/{slug}/export/records.csv").status_code == 404          # nothing read yet
    finish(engine, j, labels=("S1",))
    resp = c.get(f"/projects/{slug}/export/records.csv")
    assert resp.status_code == 200 and resp.headers["content-type"].startswith("text/csv")
    assert resp.headers["content-disposition"] == f'attachment; filename="hypocurate-{slug}-records.csv"'
    lines = resp.text.splitlines()
    assert lines[0].startswith("paper,doi,shot,possible duplicate,spall_strength,")
    assert lines[1].startswith("shots.pdf,,S1,no,1.25,GPa,")
    assert "AGA1" not in resp.text                                                  # the example's records are not in it
    s = plain(c.get(f"/projects/{slug}/export").text)
    assert "Take the records away as a file." in s and "records.csv" in c.get(f"/projects/{slug}/export").text


# --- who sees uploads -------------------------------------------------------------------------------------------------

def test_signed_out_an_upload_is_closed_and_never_listed(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, j = made(upload(c))
    finish(engine, j)
    out = make_client(engine, url)
    for path in (f"/projects/{slug}", f"/projects/{slug}/papers", f"/projects/{slug}/reading",
                 f"/projects/{slug}/records", f"/projects/{slug}/export", f"/projects/{slug}/export/records.csv",
                 f"/projects/{slug}/remove"):
        resp = out.get(path)
        assert resp.status_code == 303 and resp.headers["location"] == "/login", path
    for path in ("/", "/projects", f"/projects/{SLUG}/papers"):
        page = out.get(path).text
        assert slug not in page and "shots.pdf" not in page, path


def test_signed_in_uploads_are_listed_on_the_card_and_the_projects_page_but_not_among_the_examples(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, _ = made(upload(c))
    card = re.search(r'<section class="card upload-card".*?</section>', c.get(f"/projects/{SLUG}/papers").text,
                     re.S).group(0)
    assert f'href="/projects/{slug}"' in card and "shots.pdf" in plain(card)
    home = c.get("/").text
    assert len(re.findall(r'<article class="card example"', home)) == 1 and "shots.pdf" not in home
    projects = c.get("/projects").text
    assert f'href="/projects/{slug}"' in projects and "Uploaded papers" in plain(projects)


# --- deleting an upload -----------------------------------------------------------------------------------------------

def test_deleting_an_upload_asks_once_then_leaves_a_stub_and_keeps_the_spending(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, j = made(upload(c))
    finish(engine, j, labels=("S1", "S2"))
    pid = one(engine, "SELECT id FROM project WHERE slug = :s", s=slug)
    events = one(engine, "SELECT count(*) FROM reading_event WHERE job_id = :j", j=j)
    confirm = c.get(f"/projects/{slug}/remove")
    assert confirm.status_code == 200
    s = plain(confirm.text)
    assert "Delete shots.pdf?" in s and "This deletes the PDF and its 2 records for everyone." in s
    assert f'action="/projects/{slug}/remove"' in confirm.text
    resp = c.post(f"/projects/{slug}/remove", data={"csrf_token": token(c)}, follow_redirects=False)
    assert resp.status_code == 303 and resp.headers["location"] == f"/projects/{slug}"
    for table, where in (("uploaded_pdf", "project_id = :p"), ("project_paper", "project_id = :p"),
                         ("reading", "project_paper_id IN (SELECT id FROM project_paper WHERE project_id = :p)")):
        assert one(engine, f"SELECT count(*) FROM {table} WHERE {where}", p=pid) == 0, table
    assert one(engine, "SELECT count(*) FROM reader_record rr WHERE rr.label IN ('S1', 'S2')") == 0
    assert one(engine, "SELECT count(*) FROM project WHERE id = :p", p=pid) == 1
    assert one(engine, "SELECT removed_by FROM upload_removal WHERE project_id = :p", p=pid) == NAME
    assert one(engine, "SELECT count(*) FROM reading_job WHERE id = :j", j=j) == 1
    assert one(engine, "SELECT count(*) FROM reading_event WHERE job_id = :j", j=j) == events
    stub = c.get(f"/projects/{slug}", follow_redirects=True)
    s = plain(stub.text)
    assert re.search(rf"Paper: shots\.pdf was deleted on \d+ \w+ \d{{4}} at \d\d:\d\d UTC by {NAME}\.", s)
    assert "Its PDF and its records are gone; the cost of its reading stays in the spending records." in s
    assert s.count("was deleted") == 2 and "This uploaded paper was deleted." in s         # the headline, then the stub
    for step in ("papers", "reading", "records", "export"):
        assert "was deleted on" in plain(c.get(f"/projects/{slug}/{step}").text), step
    assert c.get(f"/projects/{slug}/export/records.csv").status_code == 404
    assert re.search(rf"Paper: shots\.pdf uploaded by {NAME}, \d+ \w+ \d{{4}}; deleted \d+ \w+ \d{{4}}",
                     plain(c.get("/projects").text))
    assert slug not in c.get(f"/projects/{SLUG}/papers").text          # gone from the card's list
    assert c.post(f"/projects/{slug}/remove", data={"csrf_token": token(c)}).status_code == 303   # again: nothing new
    assert one(engine, "SELECT count(*) FROM upload_removal WHERE project_id = :p", p=pid) == 1


def test_deleting_keeps_the_upload_s_model_calls(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, j = made(upload(c))
    J.claim_next(engine, "worker-1")
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO model_call (reading_job_id, role, model, price_table_version, max_cost) "
                          "VALUES (:j, 'reader', 'claude-sonnet-5-5', 'anthropic-2026-09-25', 0.42)"), dict(j=j))
    J.end(engine, j, "stopped", "visitor")
    c.post(f"/projects/{slug}/remove", data={"csrf_token": token(c)})
    assert one(engine, "SELECT count(*) FROM upload_removal") == 1
    assert one(engine, "SELECT count(*) FROM model_call WHERE reading_job_id = :j", j=j) == 1


def test_an_upload_being_read_is_not_deleted(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, j = made(upload(c))
    s = plain(c.get(f"/projects/{slug}/remove").text)
    assert "It cannot be deleted while it is being read." in s and 'action="/projects/' not in \
        c.get(f"/projects/{slug}/remove").text.split("<main")[1]
    resp = c.post(f"/projects/{slug}/remove", data={"csrf_token": token(c)}, follow_redirects=False)
    assert resp.status_code == 409
    assert one(engine, "SELECT count(*) FROM upload_removal") == 0
    assert one(engine, "SELECT count(*) FROM uploaded_pdf") == 1


def test_only_an_upload_can_be_deleted_and_it_needs_the_form_token(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    assert c.get(f"/projects/{SLUG}/remove").status_code == 404
    assert c.post(f"/projects/{SLUG}/remove", data={"csrf_token": token(c)}).status_code == 404
    slug, j = made(upload(c))
    finish(engine, j)
    assert c.post(f"/projects/{slug}/remove", data={"csrf_token": "wrong"}).status_code == 403
    assert one(engine, "SELECT count(*) FROM upload_removal") == 0


# --- the disk line ----------------------------------------------------------------------------------------------------

def test_the_papers_screen_says_how_much_disk_uploads_use(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    assert "No papers are uploaded." in plain(c.get(f"/projects/{SLUG}/papers").text)
    made(upload(c))
    made(upload(c, PDF + b" " * 2_000_000, "big.pdf"))
    s = plain(c.get(f"/projects/{SLUG}/papers").text)
    assert "2 stored PDFs total 1.9 MB." in s and "of the database's" not in s
    assert (U.size_words(0), U.size_words(900), U.size_words(50 * 1024 ** 2), U.size_words(1024 ** 3)) == \
        ("0 KB", "1 KB", "50 MB", "1 GB")


# --- step 11 (owner, 2026-12-02): Home's card for reading a paper of one's own ----------------------------------------

def test_home_has_one_card_for_reading_a_paper_of_your_own(own):
    engine, url = own
    load(engine, stored())
    page = signed_in(engine, url).get("/").text
    card = re.search(r'<article class="card upload-home".*?</article>', page, re.S).group(0)
    s = plain(card)
    assert "Read a paper of your own" in s and "Upload one PDF and get its labelled records" in s
    assert "spall strength, the only property with a reader profile today" in s
    assert f'href="/projects/{SLUG}/papers#upload"' in card and "Upload a paper" in s
    out = make_client(engine, url).get("/").text
    card = re.search(r'<article class="card upload-home".*?</article>', out, re.S).group(0)
    assert "Sign in to upload a paper." in plain(card) and "papers#upload" not in card
    assert len(re.findall(r'class="card upload-home"', page)) == 1


# --- stop 7 proposals (owner's decision pending, 2026-12-02): the delete's count, and the examples commands -------------

def finish_with_duplicates(engine, j, shown=("S1", "S2"), duplicates=("S1 again",)):
    """The upload's reading stored with records shown and possible duplicates (hidden on Records, in the CSV)."""
    J.claim_next(engine, "worker-1")
    with engine.connect() as conn:
        job = conn.execute(text("SELECT * FROM reading_job WHERE id = :j"), dict(j=j)).one()
    labels = [(lab, False) for lab in shown] + [(lab, True) for lab in duplicates]
    records = [{"index": i, "label": lab, "possible_duplicate": dup, "seen_only_in_figures": [],
                "used": {"spall_strength": 0},
                "values": [{"field": "spall_strength", "text": "1.25", "unit": "GPa", "value": 1.25,
                            "tag": "stated", "labels": [], "status": "usable", "page": 3, "location": "Table 1",
                            "quote": "1.25 GPa"}]} for i, (lab, dup) in enumerate(labels)]
    CH.store(engine, job, {"paper": {}, "records": records}, "read", FZ.V2_FROZEN, "b" * 64)


@pytest.mark.parametrize("duplicates, words", [
    (("S1 again",), "This deletes the PDF and its 3 records (2 shown, 1 possible duplicate) for everyone."),
    (("S1 again", "S2 again"), "This deletes the PDF and its 4 records (2 shown, 2 possible duplicates) for everyone."),
])
def test_the_delete_counts_every_record_it_deletes_possible_duplicates_included(own, duplicates, words):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, j = made(upload(c))
    finish_with_duplicates(engine, j, duplicates=duplicates)
    assert words in plain(c.get(f"/projects/{slug}/remove").text)
    stored_records = one(engine, "SELECT count(*) FROM reader_record rr JOIN reading r ON r.id = rr.reading_id "
                                 "JOIN reading_job jb ON jb.id = r.job_id WHERE jb.id = :j", j=j)
    assert stored_records == 2 + len(duplicates)          # the count in the sentence is what the delete removes


def test_the_examples_status_and_file_check_list_the_examples_only(own):
    from hypocurate.projects import bundle as B
    engine, url = own
    load(engine, stored())
    before = {"status": B.status(engine), "files": B.check_stored_files(engine)}
    c = signed_in(engine, url)
    slug, j = made(upload(c))
    finish(engine, j, labels=("S1", "S2"))
    assert one(engine, "SELECT count(*) FROM project WHERE slug = :s", s=slug) == 1
    assert B.status(engine) == before["status"] and [r["slug"] for r in before["status"]] == [SLUG]
    files = B.check_stored_files(engine)
    assert files == before["files"] and [(r["slug"], r["equal"]) for r in files] == [(SLUG, True)]


def table_rows(engine) -> dict:
    with engine.connect() as c:
        tables = [r[0] for r in c.execute(text(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE' "
            "ORDER BY 1"))]
        return {t: c.execute(text(f"SELECT count(*), md5(coalesce(string_agg(x::text, '|' ORDER BY x::text), '')) "
                                  f"FROM {t} x")).one() for t in tables}


@pytest.mark.parametrize("version", [1, 2])
def test_a_bundle_never_loads_onto_an_upload_s_slug(own, version):
    """The loader refuses a bundle whose slug belongs to a project of another kind, whatever version it names, and
    writes nothing (the second model's round 1 on the rollback patch, item 3, applied to merge 2 by the owner,
    2026-12-03). Before, a version-2 bundle naming an upload's slug loaded an example version on top of the upload."""
    from hypocurate.projects import bundle as B
    from test_web_projects import HEAD
    engine, url = own
    load(engine, stored())
    slug, j = made(upload(signed_in(engine, url)))
    finish(engine, j)
    rows = table_rows(engine)
    bad = B.make([dict(stored(), slug=slug, version=version, replace_reason="a corrected load")], HEAD)
    with pytest.raises(B.BundleRefused, match=rf"{slug}: the slug belongs to a project of another kind \(uploaded_paper\)"):
        B.load(engine, bad, B.sha256(bad), by="loader test")
    assert table_rows(engine) == rows


def test_every_address_of_a_deleted_upload_answers_and_changes_nothing(own):
    """A deleted upload's addresses, /remove included (the second model's round 1 on the rollback patch, item 9,
    applied to merge 2 by the owner, 2026-12-03): signed out, every one is closed; signed in, /remove says it was
    already deleted and offers no form, and a second delete changes no row."""
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, j = made(upload(c))
    finish(engine, j)
    assert c.post(f"/projects/{slug}/remove", data={"csrf_token": token(c)}, follow_redirects=False).status_code == 303
    rows = table_rows(engine)
    out = make_client(engine, url)
    for path in (f"/projects/{slug}", f"/projects/{slug}/papers", f"/projects/{slug}/reading",
                 f"/projects/{slug}/records", f"/projects/{slug}/export", f"/projects/{slug}/export/records.csv",
                 f"/projects/{slug}/remove"):
        resp = out.get(path, follow_redirects=False)
        assert resp.status_code == 303 and resp.headers["location"] == "/login", path
    resp = out.post(f"/projects/{slug}/remove", data={"csrf_token": "x"}, follow_redirects=False)
    assert resp.status_code == 303 and resp.headers["location"] == "/login"
    page = c.get(f"/projects/{slug}/remove", follow_redirects=False)
    assert page.status_code == 200 and "was already deleted." in plain(page.text)
    assert f'action="/projects/{slug}/remove"' not in page.text
    again = c.post(f"/projects/{slug}/remove", data={"csrf_token": token(c)}, follow_redirects=False)
    assert again.status_code == 303 and again.headers["location"] == f"/projects/{slug}"
    assert table_rows(engine) == rows
