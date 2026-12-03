"""Stage B merge 2: reader version 2 on the site (owner, 2026-11-30; docs/sprint2/stage_b_merge2_plan.md).

`runner` reads one paper with version 2's frozen functions, in the order of the outside runner that produced the
stored readings (`~/hc-work/spall/scripts/v2_round.py`, SHA-256 1ba6260c…): two text readings, combined; Stage A's
formula pass; the figures; assembly at no cost. `freeze` refuses to read unless version 2's fingerprint, computed from
the deployed files, is the frozen one. No reader code is changed here: this package only calls it.
"""
