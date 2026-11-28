"""Reader version 2's freeze (owner, 2026-11-28): the fingerprint covers the files outside the profile's fingerprint
(the reading instructions, the Marsh table with its mapping rule and the mapping code, the figure rules) as well as
the prompt, version 2's code, the frozen Stage A tools it runs, and the plan. Pinned when the owner approves the freeze;
until then this checks only what it covers."""
import shutil

import pytest

from hypocurate import profiles as P
from hypocurate.reader.v2 import freeze as FZ

KEYS = {"profile", "instructions", "reference_table", "mapping_code", "figure_rules", "prompt", "code",
        "stage_a_tools", "plan", "version_2"}


@pytest.mark.parametrize("name", ["spall_strength_v2", "spall_strength_v2_1"])
def test_the_version_2_fingerprint_covers_the_companion_files(name):
    assert set(FZ.fingerprints(P.load(name), "plan-x")) == KEYS


@pytest.mark.parametrize("companion, key", [("spall_strength_v2.reading.md", "instructions"),
                                            ("spall_strength_v2.reference.json", "reference_table"),
                                            ("spall_strength_v2_1.figures.json", "figure_rules")])
def test_a_change_to_a_companion_file_changes_the_fingerprint(tmp_path, monkeypatch, companion, key):
    copy = tmp_path / "profiles"
    shutil.copytree(P.HERE, copy, ignore=shutil.ignore_patterns("__pycache__"))
    monkeypatch.setattr(P, "HERE", copy)
    before = FZ.fingerprints(P.load("spall_strength_v2_1"), "plan-x")
    f = copy / companion
    text = f.read_text(encoding="utf-8")
    f.write_text(text.replace("Marsh", "Marsh ", 1) if companion.endswith("reference.json") else
                 (text[:-2] + " " + text[-2:] if companion.endswith(".json") else text + "\n"), encoding="utf-8")
    after = FZ.fingerprints(P.load("spall_strength_v2_1"), "plan-x")
    assert before[key] != after[key] and before["version_2"] != after["version_2"]


def test_the_plan_is_part_of_the_fingerprint():
    p = P.load("spall_strength_v2_1")
    assert FZ.fingerprints(p, "a")["version_2"] != FZ.fingerprints(p, "b")["version_2"]


def test_the_code_part_covers_what_the_plan_runner_relies_on():
    # a gap found writing the freeze report (2026-11-28): the profile loader, the plan checker, plan v1's runner
    # functions, the loading categories and the statistics decide how version 2's records are tested
    for rel in ("profiles/__init__.py", "offline/plan.py", "offline/run.py", "offline/categories.py",
                "pipeline/statistics.py"):
        assert rel in FZ.V2_CODE, rel
        assert (FZ.ROOT / rel).exists()


# The version 2 freeze, approved by the owner on 2026-11-28 (docs/reviews/v2_freeze_report.md v2), before the 16
# held-out papers were read. Any change to what the fingerprint covers fails this test and needs the owner's decision.
V2_FROZEN = "d0bbac372ec54ca8130d88636c4b5cdb561fbd3c7d4147b22bcb40cd669274e1"


def test_version_2_is_as_frozen():
    from hypocurate.offline import plan as PL
    p = P.load("spall_strength_v2_1")
    plan = PL.load("spall_strength_v2_1", p)
    assert PL.fingerprint(plan) == "1c37574019371d5d368a69fcefe7b5af63a1ce435320de0e4fc1683c94c1c783"
    assert FZ.fingerprints(p, PL.fingerprint(plan))["version_2"] == V2_FROZEN
