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
