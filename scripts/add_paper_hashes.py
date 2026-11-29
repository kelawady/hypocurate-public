"""Add the SHA-256 of every new PDF under data/papers/<folder>/ to data/papers/manifest.json (owner, 2026-11-29, Stage
B decision 6). Run from the repository folder after placing papers there:

    python scripts/add_paper_hashes.py

A PDF already listed keeps its entry; if its bytes changed, the command refuses and names it (a changed paper is the
owner's decision, never silent). A listed file that is gone is reported and refused too. Prints what it added."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPERS = ROOT / "data/papers"
MANIFEST = PAPERS / "manifest.json"


def entry(path: Path) -> dict:
    data = path.read_bytes()
    return {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def on_disk(root: Path = PAPERS) -> dict:
    """{path relative to the repository: entry} for every PDF directly in a folder under data/papers/."""
    return {p.relative_to(root.parents[1]).as_posix(): entry(p)
            for p in sorted(root.glob("*/*")) if p.is_file() and p.suffix.lower() == ".pdf"}


def update(listed: dict, disk: dict) -> tuple[dict, list, list]:
    """(the new listing, the paths added, the problems). Problems: a listed file changed or missing."""
    problems = [f"{p}: listed but missing" for p in sorted(set(listed) - set(disk))]
    problems += [f"{p}: bytes changed since it was listed" for p in sorted(set(listed) & set(disk))
                 if listed[p] != disk[p]]
    added = sorted(set(disk) - set(listed))
    return {**listed, **{p: disk[p] for p in added}}, added, problems


def main() -> int:
    listed = json.loads(MANIFEST.read_text(encoding="utf-8"))["papers"] if MANIFEST.exists() else {}
    new, added, problems = update(listed, on_disk())
    if problems:
        print("\n".join(problems) + "\nrefused: nothing written", file=sys.stderr)
        return 1
    MANIFEST.write_text(json.dumps({"note": "SHA-256 and size of every PDF under data/papers/<folder>/ (owner, "
                                             "2026-11-29). Written by scripts/add_paper_hashes.py; checked by "
                                             "tests/test_example_papers.py.",
                                    "papers": dict(sorted(new.items()))}, indent=1) + "\n", encoding="utf-8")
    print(f"{len(added)} added, {len(new)} listed" + "".join(f"\n  + {p}" for p in added))
    return 0


if __name__ == "__main__":
    sys.exit(main())
