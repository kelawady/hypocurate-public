"""The example papers under data/papers/<folder>/ match their listed SHA-256 (owner, 2026-11-29, Stage B decision 6).

Every PDF there is listed in data/papers/manifest.json with its SHA-256 and size, and every listed file is there with
those bytes. `python scripts/add_paper_hashes.py` adds new papers to the listing; it never changes a listed one."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("add_paper_hashes", ROOT / "scripts/add_paper_hashes.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
LISTED = json.loads((ROOT / "data/papers/manifest.json").read_text(encoding="utf-8"))["papers"]


def test_every_paper_on_disk_is_listed_with_its_bytes():
    assert tool.on_disk() == LISTED


@pytest.mark.parametrize("path", sorted(LISTED))
def test_a_listed_paper_is_a_pdf_in_one_folder_under_data_papers(path):
    parts = path.split("/")
    assert len(parts) == 4 and parts[:2] == ["data", "papers"] and path.lower().endswith(".pdf")
    assert (ROOT / path).read_bytes()[:5] == b"%PDF-"


def test_the_command_adds_new_papers_and_refuses_a_changed_or_missing_one():
    a, b = {"sha256": "a" * 64, "bytes": 1}, {"sha256": "b" * 64, "bytes": 2}
    new, added, problems = tool.update({"x/1.pdf": a}, {"x/1.pdf": a, "x/2.pdf": b})
    assert (new, added, problems) == ({"x/1.pdf": a, "x/2.pdf": b}, ["x/2.pdf"], [])
    assert tool.update({"x/1.pdf": a}, {"x/1.pdf": b})[2] == ["x/1.pdf: bytes changed since it was listed"]
    assert tool.update({"x/1.pdf": a}, {})[2] == ["x/1.pdf: listed but missing"]
