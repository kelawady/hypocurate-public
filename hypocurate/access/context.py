"""The access context: what one agent call may read, captured once (step 5 review, finding 2).

Immutable. Created only by the trusted dispatcher (`dispatch.bind`), which reads the role from
the run's recorded agent settings, the stage from the database, and checks a Curator's source
against the run's `run_source` rows. Every read of an access object uses this one context.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AccessContext:
    """A run context (run_id set), or, from step 8a, a registration context: no run, the Curator,
    stage 'registration', the sealed source version its invocation names; or, from the Sprint 2 pilot, a document
    context: no run, the Extractor, stage 'document', the parsed document its invocation names."""
    run_id: int | None
    role: str
    stage: str
    source_key: str | None = None
    agent_setting_id: int | None = None
    source_version_id: int | None = None
    invocation_id: int | None = None
    document_parse_id: int | None = None
    reading_job_id: int | None = None   # Stage B merge 2: a reading context (no run, stage 'reading')

    def __post_init__(self):
        # Safeguard 2 review, point 7: a reading context names its reading job and no other identifier (no run, no
        # invocation, no source, no agent setting, no parsed document).
        if self.reading_job_id is not None and any(
                v is not None for v in (self.run_id, self.source_key, self.agent_setting_id, self.source_version_id,
                                        self.invocation_id, self.document_parse_id)):
            raise ValueError("a reading context names only its reading job")
