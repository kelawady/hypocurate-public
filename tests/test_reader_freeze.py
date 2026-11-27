"""The freeze of the text-only reader (owner, 2026-11-27): fixed before the 22 test papers were read.

After the freeze no change to text-only reading may be motivated by a test paper. A change to the reading
instructions, the prompt, the checking code or the scoring code changes a fingerprint below and fails this test;
it then needs the owner's decision, recorded in docs/reviews/stageA_text_only_freeze.md."""
from hypocurate import profiles as P
from hypocurate.reader.freeze import fingerprints

FROZEN = {
    "instructions": "2888018fa9fdc9da49beef56e54663f8c5395fe529bec3afbc3b18e58ef0410d",
    "prompt": "7b07d27f57c9c4c20f43d044404e126acc2cd980bf43688d0d1fd86137f1be48",
    "checking_code": "9aed7ad06e22e64d0ebf17d68741263b93db40d8a703810a64c1101e787149c9",
    "scoring_code": "9585b1293fdf3fd69f726a7bb3061be6f845cef8ebc6fde50f94daa4a7b4c775",
    "profile": "1dd3cdb5a65bc3cf5c1bb425af9050373d1b3f285200da0ec331a50759d7618a",
    "text_only_reader": "e4ad125261694b7b611ba436be1d570576fe4ee09e4cefdae8c60b7ddb6402b5"
}


def test_the_text_only_reader_is_as_frozen():
    assert fingerprints(P.load("spall_strength")) == FROZEN


# The formula pass (configuration B), frozen before the test papers' pass (owner, 2026-11-27).
FROZEN_FORMULA_PASS = {
    "prompt": "7ccbbf8887f02171da4625e7850cfaecf740480a9ecdce1dfaa3100bcd5dd022",
    "code": "cefb49247eb39bba9b4a3da3cceec0264bc1226bb9c10118b63062f8e17532f1",
    "text_only_reader": "e4ad125261694b7b611ba436be1d570576fe4ee09e4cefdae8c60b7ddb6402b5",
    "formula_pass": "889de34b8f728258c0dd27a5dd49f7086af1ae13c2a63246c728bfd073676bc6"
}


def test_the_formula_pass_is_as_frozen():
    from hypocurate.reader.freeze import formula_pass_fingerprints
    assert formula_pass_fingerprints(P.load("spall_strength")) == FROZEN_FORMULA_PASS


# The figure tool and the figure pass (configuration C), frozen before the test papers' figures were opened (owner,
# 2026-11-27: freeze report approved with the flagged-value change, which is included; so is the separate tag
# "figure_plain_formula" of decision 3). No change to these may be motivated by a test paper.
FROZEN_FIGURE_TOOL = {
    "prompt": "7351a1c3920f40bc93ae0e9df2b1126cceaedbd4dcd1e71fbf9859d47eca9690",
    "figure_rules": "f1b667086b95cc0887aa073b13c0e651a523582423118ddbb1c158c5a50b3b59",
    "code": "e0d99a65d12a84d183784e5c04995531a24116ecd3fefbb29283d57a8b7735c3",
    "formula_pass": "889de34b8f728258c0dd27a5dd49f7086af1ae13c2a63246c728bfd073676bc6",
    "figure_tool": "1f2b3b873778ebe15062f60438038691c58911a561d1d3c0bc27556a534c2f2f"
}


def test_the_figure_tool_is_as_frozen():
    from hypocurate.reader.freeze import figure_tool_fingerprints
    assert figure_tool_fingerprints(P.load("spall_strength")) == FROZEN_FIGURE_TOOL
