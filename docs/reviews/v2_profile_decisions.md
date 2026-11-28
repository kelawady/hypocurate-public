# Reader version 2: profile decisions (for the owner, one at a time)

Version 2026-11-28 v1. Each decision becomes a setting in profile `spall_strength` version 2 and a register entry.

## Decision 2: conflict preferences (no conflict drops both values) — APPROVED as proposed (owner, 2026-11-28)

**Addition (owner):** a stated spall strength known to be by a corrected or other non-acoustic method carries a
method label (`method: corrected`, `method: two sound speeds`, `method: other`), so the report can count how many
primary-set values are not acoustic.

When two candidates of the same field on one record disagree beyond the scoring tolerance (2%), version 2 keeps the
preferred one as the value and the other with the label `alternate`. Stage A used neither. The kinds of conflict:

| # | Conflict | Proposed preference | Why | Seen in Stage A |
|---|---|---|---|---|
| a | **Spall strength by two methods** (the acoustic form against a corrected or two-sound-speed form), both stated | **The acoustic value preferred**, the corrected one kept as `alternate` | The acoustic form is the one code can also compute per shot from a pullback and printed constants, so stated and derived spall strengths in the test come from one method across papers. Within a paper either choice is consistent; across papers the acoustic form is the common one | Paper 27 (Table 4: 5.5 acoustic, 6.8 corrected; 16 records lost) |
| b | **A per-shot value against a value stated once for a series** | The per-shot value | It is the more specific statement | not yet (version 2 creates series values) |
| c | **Two stated values at different places** (a table and the text) | The table's value | Tables give per-shot values with their precision; text often rounds | rare |
| d | **A stated value against a derived one** (a formula from printed inputs) | The stated value | As Stage A's source priority (stated > calculated > figure); the derived one is kept as `alternate` | — |
| e | **Two figure readings** (the vision reading and the pixel measurement of a trace) | The vision reading, the pixel measurement as the cross-check | Decision 1 (CLAUDE.md rule 2, version 2) | — |
| f | **Two candidates of the same kind and place that disagree** (the reader gave two numbers for one field from one location) | The first as given, the other as `alternate`, both labelled `conflict` so the plan can drop them | No basis to prefer either; keeping both visible is the curator's practice | a few values |

Paper 22's table-against-figure disagreement (Al-t-40) is not a conflict of this kind: the stated value already wins by
the source priority, and the figure value is kept with both values and the gap (Stage A, unchanged).
