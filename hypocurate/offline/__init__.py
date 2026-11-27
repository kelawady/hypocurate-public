"""The offline evidence run of Stage A (final phase; owner, 2026-11-27): plan, eligibility, freeze and test, driven by
a property profile, outside the web application.

The checkpoints keep their meaning (CLAUDE.md rule 3) without the database's triggers: the **rules lock** is a plan
file in the repository whose fingerprint a test pins (`tests/test_offline_plan.py`), fixed before any record is read;
the **dataset freeze** is the fingerprint of the exact record set, computed by code before any statistic and stored
with the result. Offline, the fingerprints are the only protection: nothing stops a person editing a file, but any
edit changes a fingerprint and breaks the pinning test or the result's check.
"""
