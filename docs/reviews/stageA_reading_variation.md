# Stage A: reading-to-reading variation of the frozen text-only reader (development papers only, 2026-11-27)

For the owner and a second-model review (ChatGPT). The review is advice; the tests decide. Aggregate numbers only.
Asked by the owner (2026-11-27) before the tool configurations are compared.

## What was run
- **The readings:** each of the 8 development papers was read **twice more** by the frozen text-only reader
  (fingerprint `e4ad1252…`), at $5.65 for the 16 readings. For papers 7, 16, 18 and 28, the earlier reading under the
  same prompt (`dev_round2`) is a third reading.
- **The test papers:** they keep their single reading.
- **Scoring:** every reading re-checked and scored by the frozen code.
- **Pairing:** records of two readings are paired by their label (`label_key`), and each core value of a pair is
  compared at the 2% tolerance.

## Result

| Paper | Readings | Records found | Core precision | Core recall | Core values in paired records: same / changed / in one reading only |
|---|---|---|---|---|---|
| 3 | 2 | 11, 11 | 1.00, 1.00 | 0.96, 0.96 | 77 / 0 / 0 |
| 7 | 3 | 7, 7, 7 | 0.48, 0.72, 0.72 | 0.30, 0.45, 0.45 | 9 / 0 / 0 (labels differ: 36 records unpaired) |
| 15 | 2 | 13, 13 | 1.00, 1.00 | 0.75, 0.75 | 58 / 0 / 0 |
| 16 | 3 | 16, 16, 13 | 0.86, 0.83, 1.00 | 0.86, 0.70, 1.00 | 187 / 0 / 50 |
| 18 | 3 | 3, 3, 3 | 0.83, 0.76, 0.89 | 0.48, 0.76, 0.76 | 42 / 0 / 18 |
| 22 | 2 | 39, 39 | 0.64, 0.50 | 0.41, 0.24 | 130 / 0 / 52 |
| 27 | 2 | 18, 18 | 1.00, 1.00 | 0.76, 0.63 | 90 / 0 / 18 |
| 28 | 3 | 7, 7, 7 | 0.88, 0.88, 1.00 | 0.88, 0.88, 1.00 | 154 / 14 / 0 |

**Over all pairs of readings,** for core values on records found in both readings: **83.1% the same, 1.6% changed,
15.4% given in one reading only.**

## What varies, and what does not
1. **The number of records found is stable.** It is the same in every reading of 7 of the 8 papers. Paper 16 found
   16, 16 and 13: the three spall/impedance pairs of Tables 6–7 are sometimes recorded as their own records.
2. **When both readings give a value, it is almost always the same value** (1.6% changed). The 14 changes are all on
   Paper 28.
3. **Most of the variation is whether a value is given at all** (15.4%). The reader sometimes leaves out a field
   in one reading that it records in another, most often a value stated once for the material, such as a sound
   speed or density.
4. **Labels vary on Paper 7,** so most of its records cannot be paired by label between readings, although the same 7
   experiments are found each time.
5. **Material names explain most of Paper 22's spread.** Under the frozen instruction ("the paper's own short name
   or designation") the reader writes "AD1" and "Mg95". The human table writes "Al-AD1" and "Mg-Mg95", so those count
   as wrong. The earlier development reading, made before that instruction, wrote "aluminum AD1", which matches. The
   instruction was developed on papers 16 and 28, where it helped. It stays as frozen, because changing it would
   change the frozen reader.

## What this means for comparing configurations
A whole new reading moves core recall on one paper by up to 0.24 (Paper 18: 0.48 to 0.76; Paper 22: 0.24 to 0.41).
So the tool configurations are built as **additive passes on one fixed text-only reading** (owner, 2026-11-27). What
a tool adds is then measured on the same records, without this variation.
