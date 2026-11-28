"""The human-curated reference table, read for scoring (final phase, Stage A).

The table is not ours to publish: it is read only from a path the trusted caller gives (kept under `~/hc-work/`),
never copied into the repository, and only its SHA-256 is recorded. The profile says how to read it
(`scoring.header_row`, `paper_column`, `record_label_column`, `reference_columns`).

Each row becomes a `ReferenceRecord`: the paper, the record's label, and per field the cell as written plus, for a
number field, the value parsed by `reader.values.parse` (the table's columns are already in the profile's units, as
their headers say). A cell that is empty or one of `EMPTY` counts as not reported. A number cell that cannot be read
is kept as text with `value` None and counted separately; nothing is guessed. A header the profile does not list, or a
listed column missing from the table, refuses the table as a whole.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

from hypocurate.reader import values as V

EMPTY = frozenset({"", "-", "–", "null", "none", "nan", "n/a", "na", "not reported", "not available"})


class ReferenceTableError(ValueError):
    pass


@dataclass(frozen=True)
class Cell:
    text: str
    value: float | None = None
    low: float | None = None
    high: float | None = None


@dataclass
class ReferenceRecord:
    paper: str
    label: str
    row: int
    cells: dict = field(default_factory=dict)  # field -> Cell, only the reported ones


@dataclass
class ReferenceTable:
    sha256: str
    records: list
    unreadable_numbers: int

    def papers(self) -> list[str]:
        return sorted({r.paper for r in self.records}, key=_paper_order)

    def count_by_paper(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for r in self.records:
            out[r.paper] = out.get(r.paper, 0) + 1
        return out


def _paper_order(name: str):
    digits = "".join(ch for ch in name if ch.isdigit())
    return (int(digits) if digits else 0, name)


def is_empty(cell) -> bool:
    return cell is None or str(cell).strip().casefold() in EMPTY


def load(path: Path | str, profile: Mapping) -> ReferenceTable:
    import openpyxl

    path = Path(path)
    data = path.read_bytes()
    sc = profile["scoring"]
    columns = dict(sc["reference_columns"])
    fields = {f["name"]: f for f in profile["fields"]}
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(wb.worksheets[0].iter_rows(values_only=True))
    header = [None if h is None else str(h).strip() for h in rows[sc["header_row"] - 1]]
    known = set(columns) | {sc["paper_column"]}
    present = {h for h in header if h}
    if present != known:
        raise ReferenceTableError(f"the table's columns differ from the profile's: "
                                  f"not in the profile {sorted(present - known)}, missing {sorted(known - present)}")
    index = {h: i for i, h in enumerate(header) if h}
    records, unreadable = [], 0
    for n, row in enumerate(rows[sc["header_row"]:], start=sc["header_row"] + 1):
        if all(is_empty(c) for c in row):
            continue
        paper = str(row[index[sc["paper_column"]]]).strip()
        rec = ReferenceRecord(paper=paper, label=str(row[index[sc["record_label_column"]]] or "").strip(), row=n)
        for col, name in columns.items():
            cell = row[index[col]]
            if is_empty(cell):
                continue
            text = str(cell).strip()
            if fields[name]["kind"] == "number":
                parsed = V.parse(text)
                if parsed is None:
                    unreadable += 1
                    rec.cells[name] = Cell(text)
                else:
                    rec.cells[name] = Cell(text, parsed.value, parsed.low, parsed.high)
            else:
                rec.cells[name] = Cell(text)
        records.append(rec)
    return ReferenceTable(hashlib.sha256(data).hexdigest(), records, unreadable)
