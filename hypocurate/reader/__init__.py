"""The Stage A reader (final phase; owner, 2026-11-27): a paper and a property profile go in, labelled records come out.

Self-contained and offline. It does not use the app's agent path, access layer or spending code: it has its own
client (`client.py`, the official SDK) and its own ledger with a hard budget (`ledger.py`; CLAUDE.md rule 12, Stage A).
Model output is advice: code checks every value (`records.py`) and applies the source priority. The reader is never
told the claim or its direction (CLAUDE.md rule 2). The ledger and the per-record results live outside the repository;
code reads a paper only from a path the trusted caller gives. The 30 example spall papers may also sit in the
repository, under data/papers/spall/ (owner, 2026-11-29, Stage B decision 6); the reference tables never do.
"""
