"""No material that is not ours to publish sits in the repository folder (final phase, owner, 2026-11-27).

The reference tables and every per-record result live outside the repository (under ~/hc-work/), and code reads them
only from a path given on the command line. This test is the tripwire for the repository folder itself: it walks the
files on disk (the test image holds no .git, so it cannot ask git), by name only.

- No reference table (the JHU spall table and its source workbook), anywhere in the folder.
- Every PDF, spreadsheet or Word file is one of the documents listed here (each reviewed when it was added), a PDF in
  the example papers' folder, or sits in a folder that .gitignore keeps out of every commit.

The example papers' folder (owner, 2026-11-29, Stage B decision 6): the restriction on the 30 spall papers is lifted.
Any PDF directly in `data/papers/spall/` is allowed by folder; the owner decides which papers go there, with no
listing or review per paper. The rule for the reference tables is unchanged.

A new document needs the owner's decision and an entry here; the public-copy scan has its own list."""
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", "node_modules"}
DOCUMENT = re.compile(r"\.(pdf|xlsx|xlsm|xls|docx|doc|pptx)$", re.IGNORECASE)
KNOWN_DOCUMENTS = frozenset({
    # removed from the public copy by its filter (scripts/publish/remove_paths.txt)
    "docs/HypoCurate_Combined_Overview_2026-10-04_v3.13.pdf",
    "docs/HypoCurate_Sprint1_PRD_2026-10-04_v1.6.pdf",
    "docs/sprint2/HypoCurate_Sprint2_PRD_2026-10-22_v1.2.pdf",
    "docs/sprint2/HypoCurate_Target_Design_2026-10-22_v1.6.pdf",
    # in the public copy
    "data/sources/tamu_fcc/Grain_Size_Summary_v3.xlsx",
    "docs/sprint2/annotation/HypoCurate_annotation_template_B1+identity-2.xlsx",
    "docs/sprint2/annotation_KE_v1.xlsx",
    "docs/sprint2/annotation_KE_v1_corrected.xlsx",
    "docs/sprint2/h2_inventory_2026-10-23.xlsx",
    "docs/sprint2/review/review_sheet_v1.xlsx",
    "docs/sprint2/review/review_sheet_v1_reviewed_v2.xlsx",
    "docs/sprint2/review/review_sheet_v2.xlsx",
    "docs/sprint2/review/review_sheet_v2_reviewed.xlsx",
})
# The example papers' folder (owner, 2026-11-29): a PDF directly in it is allowed by folder.
PAPER_FOLDER = "data/papers/spall/"
# Folders whose documents .gitignore keeps out of every commit (the Sprint 2 pilot's papers fetched by hand).
IGNORED = {"docs/sprint2/byhand/": "docs/sprint2/byhand/", "docs/sprint2/review/": "docs/sprint2/review/*.pdf"}
PRIVATE_NAMES = re.compile(r"ground[ _-]?truth|database_spall", re.IGNORECASE)   # the reference tables


def files():
    for here, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            yield Path(here, name).relative_to(ROOT).as_posix()


def ignored(path):
    return any(path.startswith(folder) and (pattern.endswith("/") or path.endswith(".pdf"))
               for folder, pattern in IGNORED.items())


def example_paper(path):
    """A PDF directly in the example papers' folder (not in a folder below it)."""
    return path.startswith(PAPER_FOLDER) and "/" not in path[len(PAPER_FOLDER):] and path.lower().endswith(".pdf")


def test_no_reference_table_in_the_folder():
    found = sorted(p for p in files() if PRIVATE_NAMES.search(p))
    assert found == [], found


def test_every_document_is_known_or_kept_out_of_commits():
    unknown = sorted(p for p in files() if DOCUMENT.search(p) and p not in KNOWN_DOCUMENTS and not ignored(p)
                     and not example_paper(p))
    assert unknown == [], unknown


def test_the_ignored_folders_are_in_gitignore():
    rules = set((ROOT / ".gitignore").read_text(encoding="utf-8").splitlines())
    assert set(IGNORED.values()) <= rules


def test_the_rule_catches_the_names_it_is_for():
    for name in ("data/Ground_truth Table.xlsx", "a/groundtruth.csv", "b/Database_Spall_New.xlsx",
                 "data/papers/spall/Ground_truth Table.xlsx"):
        assert PRIVATE_NAMES.search(name), name
    for name in ("docs/paper_notes.md", "hypocurate/scoring/score.py", "tests/test_paper1.py",
                 "data/papers/spall/Paper7.pdf"):
        assert not PRIVATE_NAMES.search(name), name


def test_only_pdfs_directly_in_the_example_papers_folder_are_allowed_by_folder():
    assert example_paper("data/papers/spall/Paper7.pdf") and example_paper("data/papers/spall/Paper30.PDF")
    for name in ("data/papers/spall/sub/Paper7.pdf", "data/papers/other/Paper7.pdf", "data/Paper7.pdf",
                 "Paper7.pdf", "data/papers/spall/Ground_truth Table.xlsx", "data/papers/spall/notes.docx"):
        assert not example_paper(name), name
