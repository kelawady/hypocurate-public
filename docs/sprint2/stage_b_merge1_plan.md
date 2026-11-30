# Stage B, merge 1: the plan (for the owner's approval)

Version 2026-11-29 v2: approved by the owner (2026-11-29) with the changes in sections 5 and 6. Branch `stage-b-estimate`. **No build work starts until the owner approves this plan.**
- **Merge 1 delivers:** both finished examples (grain size, run 11; spall, 30 papers with reader version 2) as
  eight-step projects that anyone can view without signing in, with "Re-run the test" for signed-in visitors.
- **The decisions behind it:** `stage_b_estimate.md` section 4.

## 1. Build steps, in order

| # | Step | Hours | What the owner can see when it is done |
|---|---|---|---|
| 1 | The PDF check changes (by folder), the manifest command, the reader docstring; the public-copy scan on a throwaway build with the 30 PDFs | 3 | The exact diff of the two checks, and any words the scan finds in the papers (**stop 1**) |
| 2 | Migration 0011 (as approved, appendix A) and its tests | 5 | Nothing on screen; the tests |
| 3 | The example loader: a hashed bundle holding both examples, and the command that loads it | 14 | A count report from a scratch database: projects, papers, readings, values, and the stored result reproduced |
| 4 | Projects, the new menu, the step bar, Home; each step page showing today's content for that step | 16 | **The first preview** (section 3): both examples clickable, step by step, unfinished |
| 5 | The Result screen and "Re-run the test" | 18 | Result as in the image (cautions chosen by code, the plot from the run's records); the re-run reproducing the stored numbers |
| 6 | The Records screen, read-only: tags C, F, A and !, possible duplicates hidden, series values above the table, the side panel, the trace strain rates as estimates, the known-issues list | 16 | Records as in the image, without decision buttons; the known-issues list for wording (**stop 2**) |
| 7 | The Papers screen, read-only | 5 | Papers as in the image, without re-read or upload (merge 2) |
| 8 | Claim, Plan, Dataset and Export: step bar, headline, detail folded; Help's links | 9 | All eight steps in the new style |
| 9 | Read-only access without sign-in, with a test over every address that writes or spends | 8 | Both examples open without signing in (**stop 3**, a safeguard change) |
| 10 | Today's web tests updated, register entries, Stage B item 27 (pooled connections at the suite's end) | 10 | The suite green |
| 11 | The rehearsal: a scratch database built like the live one, the bundle loaded with the owner's command, then a deliberately corrected bundle loaded over it as version 2, every screen checked | 4 | The rehearsal record (**stop 4**) |
| 12 | The whole suite, the review packet, the second-model review | 8 | The packet (**stop 5**) |
| | **Total** | **116**, and about 128 with the Result addition (section 6) | The estimate said about 104; the known-issues list (+4), item 27 (+2) and a separate rehearsal step (+3) add 9, and Records gained 2 hours for the hidden duplicates and the series line |

## 2. Where I stop for the owner's approval, in order

1. **Now:** this plan and migration 0011 (appendix A).
2. **Stop 1 (step 1):** the exact diff of `tests/test_no_private_material.py` and `scripts/publish/scan.py`, and the
   scan's findings in the 30 PDFs. Nothing is committed before the approval.
3. **Stop 2 (step 6):** the known-issues list, each entry with its paper, record, field, note and quote. The owner
   approves the wording.
4. **Stop 3 (step 9):** the read-only access change, with its own second-model review.
5. **Stop 4 (step 11):** the rehearsal record, before the packet.
6. **Stop 5 (step 12):** the review packet and the second-model review, then the go for the push and the merge.
7. **After the deploy:** the live load of the examples. As with the pilot bundle in October, the owner runs the load
   command from his own terminal with the live address. Between the deploy and the load, Home says "The examples are
   being loaded".

The public push stays the owner's, after the merge.

## 3. The first preview, and the ones after it

- **First preview: after step 4, about 38 hours in.** The site runs in the Codespace on a scratch database holding
  both examples, at the Codespace's forwarded address, which only the owner's GitHub sign-in can open.
  - The owner clicks through Home, the step bar and all eight steps of both examples.
  - Each step shows today's content under the new layout; the five full screens are not yet redesigned.
  - Nothing touches the live site.
- **The same address is kept up to date after steps 5, 6 and 8,** so Result, Records and the rest can be seen as
  each is finished.

## 4. What still conflicts or is unclear

1. **The spall example's plan was written after some data were seen.**
   - Plan v2.1 was written after round 1's results on 14 papers.
   - The owner's rule for "Build a dataset" (the Result screen says so plainly) applies here too.
   - Proposal: the project stores this as a fact (the column `plan_after_data`), and code chooses the caution from
     it, so the spall Result always says it.
2. **The grain-size example was not read by reader version 2.**
   - Run 11's papers were read in October by the pilot's extractor. Its records carry a different provenance: the
     extractor's quote, the reconciliation and the owner's review.
   - **Reading:** the grain-size example shows the pilot's steps, not version 2's five.
   - **Records:** values from the MPEA dataset show as "from the dataset". The 10 papers' values show their quotes.
     The tags C, F and A rarely apply, and "!" marks only values the pilot left disputed or unresolved.
   - **Re-reading (merge 2):** a paper of this example cannot be re-read, because grain size has no version 2
     profile. Its Papers screen says so.
3. **The spall test was run offline, not as a site run.**
   - Its Result and Dataset screens draw on the stored result (`project_result`) and the reader tables, not the run
     pages.
   - "Re-run the test" runs the same offline test code (`offline/run_v2.py`) inside the site, with no model call.
     It must reproduce 178 records, 17 papers and k = −0.037 ± 0.122 exactly.
4. **The live database's disk.** The spall example's values (16,489 values with their sources) take an estimated
   20–40 MB of the 1 GB (UNVERIFIED until the scratch load measures it).
5. **Finding run 11 in two databases.** Run 11 has one id on the live database and another on a scratch database
   built from development data. The loader finds it by its dataset fingerprint, not its id, and refuses if it is
   missing.

## 5. Changes after the owner's approval (2026-11-29)

**Point 2, stated on the screens:** the grain-size example's Papers and Reading screens say plainly that its papers
were read in October by the pilot's extractor, and that they cannot be re-read because grain size has no version 2
reader profile.

**Correcting a bad load, without any update or delete** (migration change 1):
- **Every example is loaded as a version.** `project` gains:
  - `version` (1, 2, …);
  - `replaces_version` (the version before; a database rule allows only version − 1, of the same example);
  - `replace_reason` (required from version 2 on);
  - `bundle_sha256` (the bundle the loader checked).
- **Slugs:** the slug is unique per version, not alone.
- **The other five tables are unchanged:** a new version has its own papers, readings, values and results; the old
  version's rows stay as they were.
- **Which version the site shows:** the latest version of each example. An older version is "replaced" because a
  newer one exists; nothing on it is marked by an update. Its pages stay readable at their own address, with a line:
  "Replaced by version N on <date>: <reason>".
- **The loader:**
  - It loads a version all or nothing, in one transaction, so a failed load leaves nothing behind and can simply be
    run again.
  - It refuses a bundle whose hashes do not match its manifest.
  - It refuses a version that does not follow the latest one, and a correction without a reason.
- **The rehearsal (step 11)** loads a first bundle, then a deliberately corrected one over it, and checks that:
  - version 1 is kept and shown as replaced;
  - version 2 is what Home and the steps show;
  - a re-run attaches to the version it was run on.
- **One more hour,** in step 11.

**The paper folder** (migration change 2): `ck_project_paper_data_file` accepts a PDF in any one folder under
`data/papers/`, so a second property's papers need no migration. The repository checks stay as decided: they allow
PDFs under `data/papers/spall/` only.

## 6. The Result addition: the same data without the plan

**What the owner asked for:**
1. One line under the three numbers: "Without the plan's rules, the same data give a slope of X ± Y from N records".
   The numbers come from code.
2. Both fitted lines on the plot, the no-plan line lighter, each labelled on the plot.
3. In the folded detail, a short table of what each rule changes on its own.

**How it is computed:**
- the same model and code (`statistics.descriptive_fit`);
- all records in the frozen pool, with the plan's eligibility rules switched off;
- only what the model needs to run stays on: both values present, and at least two distinct grain sizes per alloy.

It is a comparison, not a test, with no verdict, and the screen says so. It is stored with the result, reproduced by
"Re-run the test", and registered as an assumption.

**Grain size, with the site's own code** (run 12's records, as in Stage A's C3; run 12 reproduced run 11):

| | The site's code | The owner's figure (2 November) |
|---|---|---|
| Under the plan | 419.7 ± 62.3, 77 records, 13 alloys, 20 papers | 419.7 ± 62.3, 77, 13 |
| No plan | **194.7 ± 45.0**, 153 of 212 records, 27 alloys, 40 papers | 194.7 ± 45.0, 153 of 212, 27, 40 |
| Phase rule alone (FCC) | 417.7 ± 61.6 (80 records) | 417.7 ± 61.6 |
| Test-type rule alone (tension) | 227.0 ± 58.4 (138 records) | 227.0 ± 58.4 |
| Temperature rule alone (room temperature) | **195.8 ± 45.6** (146 records) | 196.7 ± 45.8 |

**The one difference: the temperature rule.**
- The owner's 196.7 ± 45.8 is reproduced exactly (149 records) by also counting three extracted records whose band
  says "room temperature" with no number.
- The site's eligibility rule treats a band with no number as "scope not confirmed" (rule 6) and leaves them out,
  which gives 195.8 ± 45.6.
- The screen will show the site's rule: 195.8.

**Spall: can be computed; for the owner to judge before it is shown.**
- Computed with all of version 2's usable records and plan v2.1's rules switched off (its own no-plan comparison,
  `offline/run_v2.descriptive`): **0.014 ± 0.056** from 276 records (297 with both values) and 23 papers. Under the
  plan: −0.037 ± 0.122 from 178 records and 17 papers.
- **Is it worth showing?** It is honest, but it does not show curation giving a better answer: both are near zero,
  and neither supports the claim. It also includes the compressive and model rates the plan's rules do not remove.
- Recommendation: store it (it costs nothing) but show it on the spall Result only if the owner wants the contrast
  "the rules did not change the answer here".

**Hours: about 12 more for step 5** (18 → 30), merge 1 to about 128:

| Work | Hours |
|---|---|
| The no-plan fit stored and re-run | 3 |
| The second line and its labels on the plot | 2 |
| The per-rule table, built as plan variants with one rule each, with no change to the eligibility code | 4 |
| The register entry, tests and mutation checks | 3 |

## Appendix A. Migration 0011, full text (for approval)

**What it holds:**
- **project:** one row per project. Merge 1 has only the kind `example`.
- **project_paper:** the papers of a project. A paper is either a file under `data/papers/spall/` (spall) or a
  `document` row (run 11's pilot papers).
- **reading:** one reading of one paper. Merge 1 has only `imported` readings: version 2's offline reads, with their
  date and cost from the Stage A ledger.
- **reader_record** and **reader_value:** version 2's records and values, for any property. Each value is stored with
  typed columns for the screens, and its whole offline form in `raw`.
- **project_result:** the stored result of a project's test, and every "Re-run the test" beside it.

**What it does not hold:** anything merge 2 uses (live readings and their stages, uploads, the caps' history, the link
from `model_call`). That is migration 0012, designed after merge 2's rehearsal.

**All six tables are append-only:** no update, no delete, no truncate (the existing `hc_append_only()`). An example's
stored records can never be changed, and a re-run only adds a row. The downgrade refuses if any of them holds a row.

```python
"""Stage B merge 1: projects, imported readings and their values, project results (owner, 2026-11-29).

Merge 1 only (decision 7): example projects, each loaded as a version (a corrected load is a new version that
replaces the one before; nothing is updated or deleted); readings imported from reader version 2's offline reads; the stored
result and its re-runs. Live readings, uploads, the caps' history and model_call's link to a reading are migration
0012 (merge 2). All six tables are append-only (hc_append_only, migration 0001).

Revision ID: 0011
Revises: 0010
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0011'
down_revision = '0010'
branch_labels = None
depends_on = None

NAME_MAX = 200
TEXT_MAX = 2000
SHA256 = "~ '^[0-9a-f]{64}$'"
PROJECT_KINDS = ("example",)                      # merge 2 adds the uploaded paper (0012)
READING_KINDS = ("imported",)                     # merge 2 adds first reads and re-reads (0012)
RESULT_KINDS = ("stored", "re_run")
VALUE_TAGS = ("stated", "calculated", "figure", "figure_by_eye", "reference", "assumed")
VALUE_STATUSES = ("usable", "alternate", "not_readable", "unknown_field", "tag_not_allowed", "not_carried")
NEW_TABLES = ["project", "project_paper", "reading", "reader_record", "reader_value", "project_result"]


def ck(name: str) -> str:
    return op.f(name)


def _in(column: str, values) -> str:
    return f"{column} IN (" + ", ".join(f"'{v}'" for v in values) + ")"


def _named(column: str, nullable: bool = False, most: int = NAME_MAX) -> str:
    rule = f"({column} = btrim({column}) AND length({column}) BETWEEN 1 AND {most})"
    return f"{column} IS NULL OR {rule}" if nullable else rule


def _object(column: str, nullable: bool = True) -> str:
    rule = f"jsonb_typeof({column}) = 'object'"
    return f"{column} IS NULL OR {rule}" if nullable else rule


def upgrade() -> None:
    op.create_table('project',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('slug', sa.Text(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),            # 1, then 2 for a corrected load, ...
        sa.Column('replaces_version', sa.Integer(), nullable=True),     # the version this one replaces (version - 1)
        sa.Column('replace_reason', sa.Text(), nullable=True),         # why the earlier version was replaced
        sa.Column('bundle_sha256', sa.Text(), nullable=False),         # the loaded bundle, as checked by the loader
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('title', sa.Text(), nullable=False),
        sa.Column('claim', sa.Text(), nullable=False),
        sa.Column('profile', sa.Text(), nullable=False),               # the property's profile, e.g. spall_strength_v2_1
        sa.Column('profile_sha256', sa.Text(), nullable=False),
        sa.Column('run_id', sa.BigInteger(), nullable=True),           # a site run (run 11)
        sa.Column('plan_key', sa.Text(), nullable=True),               # or a locked offline plan (spall_strength_v2_1)
        sa.Column('plan_sha256', sa.Text(), nullable=True),
        sa.Column('plan_after_data', sa.Boolean(), nullable=False),    # the plan was written after data were seen
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(['run_id'], ['run.id'], name=op.f('fk_project_run_id')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_project')),
        sa.UniqueConstraint('slug', 'version', name=op.f('uq_project_slug_version')),
        sa.ForeignKeyConstraint(['slug', 'replaces_version'], ['project.slug', 'project.version'],
                                name=op.f('fk_project_replaces')),
        sa.CheckConstraint("slug ~ '^[a-z0-9][a-z0-9-]{2,59}$'", name=ck('ck_project_slug')),
        sa.CheckConstraint("version >= 1", name=ck('ck_project_version')),
        sa.CheckConstraint("(version = 1 AND replaces_version IS NULL AND replace_reason IS NULL) "
                           "OR (version > 1 AND replaces_version = version - 1 AND replace_reason IS NOT NULL)",
                           name=ck('ck_project_replaces')),
        sa.CheckConstraint(_named('replace_reason', nullable=True, most=500), name=ck('ck_project_replace_reason')),
        sa.CheckConstraint(f"bundle_sha256 {SHA256}", name=ck('ck_project_bundle_sha256')),
        sa.CheckConstraint(_in('kind', PROJECT_KINDS), name=ck('ck_project_kind')),
        sa.CheckConstraint(_named('title'), name=ck('ck_project_title')),
        sa.CheckConstraint(_named('claim', most=500), name=ck('ck_project_claim')),
        sa.CheckConstraint("profile ~ '^[a-z][a-z0-9_]{1,62}$'", name=ck('ck_project_profile')),
        sa.CheckConstraint(f"profile_sha256 {SHA256}", name=ck('ck_project_profile_sha256')),
        sa.CheckConstraint("plan_key IS NULL OR plan_key ~ '^[a-z][a-z0-9_]{1,62}$'", name=ck('ck_project_plan_key')),
        sa.CheckConstraint(f"plan_sha256 IS NULL OR plan_sha256 {SHA256}", name=ck('ck_project_plan_sha256')),
        sa.CheckConstraint("(run_id IS NULL) <> (plan_key IS NULL)", name=ck('ck_project_one_test_source')),
        sa.CheckConstraint("(plan_key IS NULL) = (plan_sha256 IS NULL)", name=ck('ck_project_plan_pair')),
        sa.CheckConstraint(_named('created_by'), name=ck('ck_project_created_by')),
    )
    op.create_table('project_paper',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('project_id', sa.BigInteger(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('label', sa.Text(), nullable=False),                 # "Paper 12"
        sa.Column('data_file', sa.Text(), nullable=True),              # data/papers/<one folder>/Paper12.pdf
        sa.Column('document_id', sa.BigInteger(), nullable=True),      # or a stored document (run 11's papers)
        sa.Column('pdf_sha256', sa.Text(), nullable=False),
        sa.Column('pages', sa.Integer(), nullable=True),
        sa.Column('material', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['project_id'], ['project.id'], name=op.f('fk_project_paper_project_id')),
        sa.ForeignKeyConstraint(['document_id'], ['document.id'], name=op.f('fk_project_paper_document_id')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_project_paper')),
        sa.UniqueConstraint('project_id', 'position', name=op.f('uq_project_paper_position')),
        sa.UniqueConstraint('project_id', 'label', name=op.f('uq_project_paper_label')),
        sa.CheckConstraint("position >= 1", name=ck('ck_project_paper_position')),
        sa.CheckConstraint(_named('label'), name=ck('ck_project_paper_label')),
        sa.CheckConstraint("data_file IS NULL OR data_file ~ '^data/papers/[a-z0-9_-]+/[^/]+[.]pdf$'",
                           name=ck('ck_project_paper_data_file')),
        sa.CheckConstraint("(data_file IS NULL) <> (document_id IS NULL)", name=ck('ck_project_paper_one_source')),
        sa.CheckConstraint(f"pdf_sha256 {SHA256}", name=ck('ck_project_paper_pdf_sha256')),
        sa.CheckConstraint("pages IS NULL OR pages >= 1", name=ck('ck_project_paper_pages')),
        sa.CheckConstraint(_named('material', nullable=True), name=ck('ck_project_paper_material')),
    )
    op.create_table('reading',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('project_paper_id', sa.BigInteger(), nullable=False),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('reader', sa.Text(), nullable=False),                # "reader version 2"
        sa.Column('reader_sha256', sa.Text(), nullable=False),         # the freeze fingerprint, d0bbac37...
        sa.Column('profile', sa.Text(), nullable=False),
        sa.Column('profile_sha256', sa.Text(), nullable=False),
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=False),   # when the reading was made
        sa.Column('cost_usd', sa.Numeric(10, 6), nullable=True),
        sa.Column('cost_source', sa.Text(), nullable=True),            # "Stage A ledger"
        sa.Column('source_sha256', sa.Text(), nullable=False),         # the imported file, as read
        sa.Column('imported_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('imported_by', sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(['project_paper_id'], ['project_paper.id'], name=op.f('fk_reading_project_paper_id')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_reading')),
        sa.CheckConstraint(_in('kind', READING_KINDS), name=ck('ck_reading_kind')),
        sa.CheckConstraint(_named('reader'), name=ck('ck_reading_reader')),
        sa.CheckConstraint(f"reader_sha256 {SHA256}", name=ck('ck_reading_reader_sha256')),
        sa.CheckConstraint("profile ~ '^[a-z][a-z0-9_]{1,62}$'", name=ck('ck_reading_profile')),
        sa.CheckConstraint(f"profile_sha256 {SHA256}", name=ck('ck_reading_profile_sha256')),
        sa.CheckConstraint("cost_usd IS NULL OR cost_usd >= 0", name=ck('ck_reading_cost')),
        sa.CheckConstraint("(cost_usd IS NULL) = (cost_source IS NULL)", name=ck('ck_reading_cost_pair')),
        sa.CheckConstraint(_named('cost_source', nullable=True), name=ck('ck_reading_cost_source')),
        sa.CheckConstraint(f"source_sha256 {SHA256}", name=ck('ck_reading_source_sha256')),
        sa.CheckConstraint(_named('imported_by'), name=ck('ck_reading_imported_by')),
    )
    op.create_index('uq_reading_one_import', 'reading', ['project_paper_id'], unique=True,
                    postgresql_where=sa.text("kind = 'imported'"))
    op.create_table('reader_record',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('reading_id', sa.BigInteger(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),           # the record's index in the reading
        sa.Column('label', sa.Text(), nullable=False),
        sa.Column('possible_duplicate', sa.Boolean(), nullable=False),
        sa.Column('seen_only_in_figures', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(['reading_id'], ['reading.id'], name=op.f('fk_reader_record_reading_id')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_reader_record')),
        sa.UniqueConstraint('reading_id', 'position', name=op.f('uq_reader_record_position')),
        sa.CheckConstraint("position >= 0", name=ck('ck_reader_record_position')),
        sa.CheckConstraint(_named('label', most=500), name=ck('ck_reader_record_label')),
        sa.CheckConstraint("jsonb_typeof(seen_only_in_figures) = 'array'", name=ck('ck_reader_record_seen_only')),
    )
    op.create_table('reader_value',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('record_id', sa.BigInteger(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),           # the value's index in the record
        sa.Column('field', sa.Text(), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('unit', sa.Text(), nullable=True),
        sa.Column('value', sa.Float(), nullable=True),
        sa.Column('low', sa.Float(), nullable=True),
        sa.Column('high', sa.Float(), nullable=True),
        sa.Column('tag', sa.Text(), nullable=False),
        sa.Column('labels', postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
        sa.Column('status', sa.Text(), nullable=False),
        sa.Column('page', sa.Integer(), nullable=True),
        sa.Column('location', sa.Text(), nullable=True),
        sa.Column('quote', sa.Text(), nullable=True),
        sa.Column('figure', sa.Text(), nullable=True),
        sa.Column('formula', sa.Text(), nullable=True),
        sa.Column('used', sa.Boolean(), nullable=False),               # the value the record uses for its field
        sa.Column('raw', postgresql.JSONB(astext_type=sa.Text()), nullable=False),   # the value as stored offline
        sa.ForeignKeyConstraint(['record_id'], ['reader_record.id'], name=op.f('fk_reader_value_record_id')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_reader_value')),
        sa.UniqueConstraint('record_id', 'position', name=op.f('uq_reader_value_position')),
        sa.CheckConstraint("position >= 0", name=ck('ck_reader_value_position')),
        sa.CheckConstraint("field ~ '^[a-z][a-z0-9_]{0,62}$'", name=ck('ck_reader_value_field')),
        sa.CheckConstraint(f"length(text) <= {TEXT_MAX}", name=ck('ck_reader_value_text')),
        sa.CheckConstraint(_in('tag', VALUE_TAGS), name=ck('ck_reader_value_tag')),
        sa.CheckConstraint(_in('status', VALUE_STATUSES), name=ck('ck_reader_value_status')),
        sa.CheckConstraint("page IS NULL OR page >= 1", name=ck('ck_reader_value_page')),
        sa.CheckConstraint(f"location IS NULL OR length(location) <= {TEXT_MAX}", name=ck('ck_reader_value_location')),
        sa.CheckConstraint(f"quote IS NULL OR length(quote) <= {TEXT_MAX}", name=ck('ck_reader_value_quote')),
        sa.CheckConstraint(_object('raw', nullable=False) + " AND raw->>'field' = field AND raw->>'tag' = tag",
                           name=ck('ck_reader_value_raw')),
    )
    op.create_index('uq_reader_value_one_used', 'reader_value', ['record_id', 'field'], unique=True,
                    postgresql_where=sa.text('used'))
    op.create_table('project_result',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('project_id', sa.BigInteger(), nullable=False),
        sa.Column('kind', sa.Text(), nullable=False),                  # stored, or a re-run of the test
        sa.Column('computed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('computed_by', sa.Text(), nullable=False),
        sa.Column('code_version', sa.Text(), nullable=False),          # the commit that computed it
        sa.Column('dataset_sha256', sa.Text(), nullable=False),
        sa.Column('numbers', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('matches_stored', sa.Boolean(), nullable=True),
        sa.ForeignKeyConstraint(['project_id'], ['project.id'], name=op.f('fk_project_result_project_id')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_project_result')),
        sa.CheckConstraint(_in('kind', RESULT_KINDS), name=ck('ck_project_result_kind')),
        sa.CheckConstraint(_named('computed_by'), name=ck('ck_project_result_computed_by')),
        sa.CheckConstraint(_named('code_version'), name=ck('ck_project_result_code_version')),
        sa.CheckConstraint(f"dataset_sha256 {SHA256}", name=ck('ck_project_result_dataset_sha256')),
        sa.CheckConstraint(_object('numbers', nullable=False), name=ck('ck_project_result_numbers')),
        sa.CheckConstraint("(kind = 'stored') = (matches_stored IS NULL)", name=ck('ck_project_result_matches')),
    )
    op.create_index('uq_project_result_one_stored', 'project_result', ['project_id'], unique=True,
                    postgresql_where=sa.text("kind = 'stored'"))
    for t in NEW_TABLES:
        op.execute(f"CREATE TRIGGER hc_{t}_append_only BEFORE UPDATE OR DELETE ON {t} "
                   f"FOR EACH ROW EXECUTE FUNCTION hc_append_only()")
        op.execute(f"CREATE TRIGGER hc_{t}_no_truncate BEFORE TRUNCATE ON {t} "
                   f"FOR EACH STATEMENT EXECUTE FUNCTION hc_append_only()")


def downgrade() -> None:
    # Refuses once any of the six tables holds a row: stored examples are never dropped by a downgrade.
    op.execute("DO $$\nBEGIN\n    IF " + "\n       OR ".join(f"EXISTS (SELECT 1 FROM {t})" for t in NEW_TABLES)
               + "\n    THEN\n        RAISE EXCEPTION 'migration 0011 holds data; downgrade refused';\n    END IF;\nEND\n$$;")
    for t in reversed(NEW_TABLES):
        op.drop_table(t)
```

**Before it is written into the repository:**
- **Conventions:** it will be checked against migration 0010's conventions: the write lock, the shared constants and
  the test that pins every check constraint by name.
- **The trigger function:** `hc_append_only()` is the existing one from migration 0001 and is not redefined.
- **Any difference** found while writing it comes back to the owner before it is committed.
