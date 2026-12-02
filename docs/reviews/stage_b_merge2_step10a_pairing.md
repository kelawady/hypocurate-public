# Stage B merge 2, step 10a: pairing a re-read's records with the stored reading

Version 2026-12-02 v1. Branch `stage-b-merge2`. For the owner, and for the second model's review with the merge's
packet. Added by the owner on 2026-12-02 (option A) after the step 9 readings. No model was called; nothing was spent.

## 1. Why

The comparison paired records only by their exact label (case and spacing set aside). The reader names the same shot
differently from one reading to the next. On Paper 13 the stored reading has "1" to "29" and the step 9 re-read has
"Expt. 1" to "Expt. 29", so no record paired and the Reading screen said "0 of the 0 values both readings have agree
within 2%", when 375 of the 471 values the two readings share agree. The comparison is what a re-read is for.

## 2. What changed

**The pairing** (`hypocurate/projects/compare.py`, `pair_labels`), one to one, never two to one:
1. by label with case and spacing set aside, where that label is on exactly one record on each side;
2. among the records left, by label with one or more leading words from `COMPARE_LABEL_PREFIXES` (Experiment, Expt.,
   Exp., Shot, Test, Run, Sample, Specimen, Serial number, Number, No., #) and every character that is not a letter or
   a digit set aside, where the result is not empty and is on exactly one record on each side.

Nothing else pairs: not by value, not by the order of figure points. Records left are listed by name, never guessed.
Records are now kept apart even when two have the same label (before, two records with one label were merged field by
field); such a label is not paired. Values are compared as before (2% for numbers; text with case and spacing set
aside).

**The screen** (`_reading_state.html`):
- The headline says records first: "29 of the 29 stored records were matched with a record in the new reading; 0 could
  not be matched." Then, only when there are values to compare: "Of the values both matched records have, 375 of 471
  agree within 2%."
- No record matched: "the two readings name their records differently, and none could be matched, so their values
  could not be compared record by record. Both readings' records are listed below." No count of agreement.
- Records matched but no field in common: "The matched records have no field in common, so no values could be
  compared."
- The table: "Records matched" (with how many were matched once a leading word and punctuation were set aside), the
  value rows only when there are values to compare, and two new rows, "Not matched in the stored reading" and "Not
  matched in the new reading", listing the labels. A differing value whose records were matched under different labels
  shows both ("1 (new: Expt. 1)").
- The note under it states the rule.

**The register:** `reread_comparison` restated, with `COMPARE_LABEL_PREFIXES` as a second setting, its earlier wording
in its history, and the five new tests.

## 3. Paper 13 before and after

| | Headline on the Reading screen |
|---|---|
| Before | Compare with the stored reading: 0 of the 0 values both readings have agree within 2%. |
| After | Compare with the stored reading: 29 of the 29 stored records were matched with a record in the new reading; 0 could not be matched. Of the values both matched records have, 375 of 471 agree within 2%. |

## 4. The six step 9 re-reads, under the new code (scratch database `hc_m2_rehearsal`)

| Paper | Stored records | New records | Matched, exact before | Matched now (by the second pass) | Values agree | Not matched (stored / new) |
|---|---|---|---|---|---|---|
| 1 | 27 | 27 | 27 | 27 (0) | 379 of 444 | 0 / 0 |
| 8 | 3 | 3 | 3 | 3 (0) | 64 of 74 | 0 / 0 |
| 13 | 29 | 29 | 0 | 29 (29) | 375 of 471 | 0 / 0 |
| 22 | 50 | 77 | 39 | 39 (0) | 490 of 569 | 11 / 38 |
| 24 | 16 | 16 | 16 | 16 (0) | 269 of 318 | 0 / 0 |
| 29 | 84 | 48 | 31 | 36 (5) | 462 of 537 | 48 / 12 |

Across the 30 stored readings (435 records), the second pass makes no two records of one reading alike. What stays
unmatched on Papers 22 and 29 are records named by description (figure series the Figure Reader named differently,
table rows worded differently); pairing those would need matching on content, which was not proposed.

A correction to the proposal: it gave 404 of 471 for Paper 13's values. That side check had replaced the label
function everywhere, including where text values are compared, so it set aside leading words inside text values too.
The code compares text values as before; 375 is the right number. The record counts in the proposal are unchanged.

## 5. Tests

Failing first (17 of 18 selected failed before the change; list in `~/hc-work/stage-b/step10a_failing_first.txt`):
- `test_records_pair_exactly_first_then_without_a_leading_word_and_punctuation_and_never_two_to_one` (12 cases: case,
  a leading word, "Serial number", "No."/"#", punctuation, exact first, two alike on either side, the same label twice,
  nothing left, a word not in the list, Paper 7's "391 m/s spall shot");
- `test_paper_13_s_stored_reading_and_its_re_read_pair_all_29_records` (and "Expt. 1" twice pairs neither "1");
- `test_a_re_read_whose_records_cannot_be_matched_never_says_0_of_0_agree`;
- `test_a_record_named_with_a_leading_word_is_matched_and_its_values_compared`;
- `test_matched_records_with_no_field_in_common_say_so_rather_than_0_of_0`.

**One existing test changed:** `test_a_finished_re_read_says_what_it_produced_and_shows_the_comparison` checked
the old headline word for word ("0 of the 1 values both readings have agree within 2%"). It now checks the approved
headline ("1 of the 1 stored records were matched …; Of the values both matched records have, 0 of 1 agree within
2%."). Its other checks are unchanged. The test helper `_finished_reread` gained a field argument (default as before).

**Mutation checks** (each reverted): no second pass, 6 fail; two records allowed to pair with one, 4 fail; an empty
label allowed to pair, 1 fails; the old headline when nothing matched, 1 fails.

## 6. What it touches

Merge 2's own code only: `compare.py` and the Reading screen were added in step 5 (`ea45f9f`) and are not on `main`.
Nothing merge 1 created, no migration, no stored data; the rollback note is unchanged. No safeguard: the comparison
shows values and decides nothing.

## 7. Open

- Records named by description (Papers 22 and 29) stay unmatched and are listed.
- Whole suite: 3623 passed in 52:29 (commit message has the same).
