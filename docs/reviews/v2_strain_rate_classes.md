# What each paper's strain rate is: a new analysis beside the held-out report

*Wording (owner, 2026-11-28): "the reference table" is JHU's table. It is not human curation: it was built from Gemini and Claude extractions, kept where the two agreed and hand-checked only where they disagreed. Earlier versions of this document called it the "human table" and its records "human records"; code names and the locked plan files keep their old wording.*

Version 2026-11-28 v1. Branch `reader-v2` (unpushed). **This is a new analysis, made after every result was known.**
The classification below was made by the builder (Claude, in this session), reading the saved paper texts after the
held-out read, the held-out report and the owner's finding were all in hand. It is not blind and was not fixed in
advance. It does not replace any earlier number: the held-out report (`v2_heldout_report.md`) stands as it is. No model
call was made. Nothing in the frozen reader (`d0bbac37…`), the profiles or the plans changed. Aggregates only; the reference
tables and the 30 PDFs stay outside the repository.

## 1. The owner's finding (checked by digitizing the papers' figures with WebPlotDigitizer)

The reference table's "Strain Rate" column mixes quantities:
- **Paper 2:** its values are Fig. 7's, "the strain rate at the midpoint of the plastic wave" (compression), not the
  tensile rate.
- **Paper 12:** its values are above the whole range of the paper's own tensile strain rates (Fig. 5c, 2.3e5 to 4.2e5);
  they are the compressive rates of Fig. 4c. Digitized tensile rates for the undeformed shots: 2.90e5, 3.52e5, 4.07e5, assigned to the 300, 470 and
  610 m/s shots in rising order by assumption (the figure does not label them; owner, 2026-11-28).
- **Paper 10:** its values equal impact velocity times about 322 per metre, the paper's model formula for an imposed
  rate.
- **Paper 1:** the paper reports plastic strain rates in the compression wave.

The paper texts below agree with each point. (The owner's digitized Paper 12 values are not used anywhere in this
analysis.)

## 2. What the paper says the reference table's strain rate is

Every reference-table record with a strain rate, in all 30 papers: 214 records in 16 papers (the other 14 papers have
none). In each paper all its records' rates are the same kind of quantity, so the class is given per paper, with the
paper's own words (the saved pymupdf text, the reader's own extraction; page in brackets).

| Paper | Records | Class | What the paper says |
|---|---|---|---|
| 1 | 16 | compressive or plastic-wave | [p5] "FIG. 6. Initial plastic strain rates behind the elastic precursor front as function of the shear stress at different temperatures" |
| 2 | 18 | compressive or plastic-wave | [p4] "FIG. 7. The strain rate εm at the midpoint of the plastic wave as a function of the preheat temperature" |
| 3 | 3 | tensile or unloading | [p5] "The unloading strain rate was calculated as ε̇ = −u̇1/2c0 where u̇1 is the velocity gradient in front of the spall pulse" |
| 10 | 8 | model or computed | [p11] "the imposed strain rate is ε̇l = vshock/L, where vshock is the shock velocity and L is the thickness of rear target" |
| 11 | 4 | tensile or unloading (a) | [p5] "the initial damage rate ε̇v … is given by the empirical formula (9)", ε̇v = u̇1/cb with \|u̇1\| = dFSV/2dt, "the initial unloading rate" |
| 12 | 9 | compressive or plastic-wave | [p5] "(c) Maximum compressive strain rate ε̇ as a function of elastic compressive stress σEL" (Fig. 4) |
| 13 | 29 | tensile or unloading (b) | [p3] "we report the directly observed peak deceleration rate of the free-surface velocity … which provides an estimate of the tensile loading rate" |
| 14 | 5 | tensile or unloading | [p3] Table 3, "ε̇: tensile strain rate" |
| 15 | 6 | tensile or unloading | [p4] "The tensile strain rate can be estimated with: ε̇ ≈ (1/2CB) dufs(t)/dt \|DE" |
| 17 | 13 | tensile or unloading | [p11] "decompression strain rate ε̇ = u̇1/2cb calculated from the corresponding measurements from the multiple PDV profiles" |
| 22 | 37 | tensile or unloading | [p5] "The spall strength of aluminum AD1 as a function of the pressure and the decompression strain rate"; [p4] "a strain rate on unloading of approximately 4×10^4 s−1" |
| 23 | 13 | tensile or unloading | [p3] Table 1, "ε̇: tensile strain rate" |
| 24 | 16 | tensile or unloading | [p3] Table 1, "ε̇: tensile strain rate" |
| 25 | 12 | tensile or unloading | [p5] Table, "ε̇: tensile strain rate" |
| 27 | 18 | tensile or unloading | [p12] "strain rate ε̇ can be approximated from (half) the slope of the unloading trace … approximately 1.1×10^5/s for the small experiments and 6×10^4/s for the large experiments" |
| 28 | 7 | tensile or unloading | [p7] "The tensile strain rate can be calculated using Equation (3)", dε/dt = (1/2c0) dufs/dt |

**Count per class:**

| Class | Records | Papers |
|---|---|---|
| tensile or unloading | 163 | 12 (3, 11, 13, 14, 15, 17, 22, 23, 24, 25, 27, 28) |
| compressive or plastic-wave | 43 | 3 (1, 2, 12) |
| model or computed | 8 | 1 (10) |
| unclear | 0 | (Paper 13 under variant B: 29) |

Two judgement calls, for the owner:
- (a) **Paper 11** calls the value "initial damage rate", but its formula is the unloading slope over twice the bulk
  sound speed, so it is classed as tensile or unloading.
- (b) **Paper 13**'s quantity comes from the unloading wave and the paper calls it "an estimate of the tensile loading
  rate". The paper also writes [p8] "We do not interpret the normalized deceleration as strain rate", and the reference-table
  values are the ends of a paper-wide range ("about (0.13–1.5)×10^6 s−1"), not per-shot values. It is classed as
  tensile or unloading. **Variant B** below treats it as unclear and removes it.

At room temperature (plan v1's band), the records that lose their rate are Paper 2's one room-temperature shot,
Paper 10's 8 and Paper 12's 9 (18 records). Papers 1 and 2's other shots are outside the band.

## 3. Version 2's strain rates by source

Every strain-rate candidate version 2 holds (all 30 papers), classed by its own source:
- **Code's unloading-slope formula on a trace:** a tensile or unloading rate by construction.
- **A paper's own statement or table:** classed as in section 2.
- **A figure point:** classed by what the figure plots, from its caption.

Classed as **not tensile**:

| Paper | Candidates | Of them used | Source |
|---|---|---|---|
| 1 | 4 | 4 | Fig. 6 (initial plastic strain rates) 3; Fig. 10 (plastic strain rate in the plastic shock wave) 1 |
| 2 | 11 | 0 | Fig. 7 (strain rate at the midpoint of the plastic wave) |
| 10 | 8 | 8 | "than the imposed strain rate of 10^4 s−1" (model) |
| 12 | 5 | 0 | Fig. 4(c) (maximum compressive strain rate) |
| 29 | 74 | 0 | Figs. 16–18 (yield strength from split Hopkinson pressure bar compression tests) |

Every other candidate is tensile or unloading. That includes:
- Paper 2's "With a tensile rate of about 10^5 s−1 characteristic of these shots" [p6];
- Paper 12's Fig. 5(c) points ("tensile strain rate");
- Papers 18 and 19's pull-back and release-rate columns (u̇1, u̇2), which version 2 already labels "not strictly the
  field".

**How these are removed:**
- **Plans v2 and v2.1:** the sets choose among all of a record's usable candidates, with the frozen `V2.choose`, not
  only the used one. So every non-tensile candidate is removed from the record's values, and the frozen code chooses
  among what is left. No new rule is applied.
- **Bug in my script, found and fixed before these numbers:** the script's first pass removed only the used value, and
  the sets still found Paper 10's rate among the candidates. The check that exposed this is below.
- **Check:** Paper 10's 8 records go from "eligible" to "outcome or predictor missing". Paper 1's 2 eligible records keep
  their tensile rates, derived from the traces.

## 4. The test on all 30 papers, with only tensile or unloading rates

The reference-table records are the same under plans v1, v2 and v2.1 (as in the held-out report), so one row gives all three.
Each "±" is one cluster-robust standard error.

| Records | Rates kept | Plan | Eligible | Papers | Materials | k | p | Outcome |
|---|---|---|---|---|---|---|---|---|
| Reference table | all (held-out report) | v1 = v2 = v2.1 | 157 | 14 | 19 | 0.059 ± 0.072 | 0.21 | not supported |
| Reference table | **tensile or unloading** | v1 = v2 = v2.1 | **139** | **12** | **17** | **0.058 ± 0.081** | **0.24** | not supported |
| Reference table | tensile, Paper 13 unclear (B) | v1 = v2 = v2.1 | 110 | 11 | 14 | 0.032 ± 0.097 | 0.38 | not supported |
| Version 2 | all (held-out report) | v2.1 | 178 | 17 | 21 | −0.037 ± 0.122 | 0.62 | not supported |
| Version 2 | **compressive and model removed** | v2.1 | **170** | **17** | **21** | **−0.037 ± 0.122** | **0.62** | not supported |
| Version 2 | the same, Paper 13 unclear (B) | v2.1 | 141 | 16 | 17 | −0.048 ± 0.133 | 0.64 | not supported |
| Version 2 | any | v2 | 16 | 3 | 3 | — | — | insufficient ("data found; not enough to test") |

"Papers" counts informative papers: papers whose records help estimate the slope.

What the removal changes:
- **Version 2:** the primary set loses Paper 10's 8 records only. Each of them had the same model rate, so they carried
  no slope information, and k, its standard error and p are unchanged.
- **Reference-table records:** the primary set loses Paper 10 and Paper 12. Paper 12 carried 0.106 of the slope information, and
  removing it leaves k almost unchanged and widens the standard error.

**Sensitivity sets.** All are in `~/hc-work/spall/reads/sr_class/report.json`; the main ones:

| Set | Reference table, tensile | Reference table, tensile (B) | Version 2 (v2.1), tensile | Version 2 (v2.1), tensile (B) |
|---|---|---|---|---|
| drop explosively driven (= without the most influential paper, Paper 22, for the reference-table records) | 121 rec, 11 papers, 0.162 ± 0.030, p 0.0001 | 92, 10, 0.187 ± 0.038, p 0.0004 | 146, 16, 0.067 ± 0.136, p 0.31 | 117, 15, 0.069 ± 0.161, p 0.34 |
| widen band to 600 K | 144, 12, 0.059 ± 0.079, p 0.24 | 115, 11, 0.032 ± 0.095, p 0.37 | 175, 17, −0.036 ± 0.119, p 0.62 | 146, 16, −0.046 ± 0.130, p 0.64 |
| drop series value | — | — | 98, 12, 0.053 ± 0.136, p 0.35 | 97, 12, 0.053 ± 0.136, p 0.35 |
| drop derived | — | — | 145, 12, 0.020 ± 0.132, p 0.44 | 116, 11, 0.015 ± 0.130, p 0.46 |
| drop from figure | — | — | 143, 11, 0.018 ± 0.131, p 0.45 | 114, 10, 0.012 ± 0.130, p 0.47 |
| drop readings disagree | — | — | 133, 15, −0.115 ± 0.118, p 0.83 | 132, 15, −0.115 ± 0.118, p 0.83 |
| add average slope | — | — | 183, 20, −0.016 ± 0.120, p 0.55 | 154, 19, −0.024 ± 0.131, p 0.57 |

The reference-table records' other sets (add figure by eye, stated only, exclude assigned temperature) equal their primary.

**Share of the slope information** (primary set):
- **Reference-table records, tensile only:**

  | Paper | 22 | 13 | 23 | 24 | 27 | 28 | 11 | 15 | 25 | 17 | 3 | 14 |
  |---|---|---|---|---|---|---|---|---|---|---|---|---|
  | Share | 0.393 | 0.271 | 0.177 | 0.076 | 0.021 | 0.019 | 0.015 | 0.014 | 0.007 | 0.004 | 0.001 | 0.001 |

- **Reference-table records, variant B:** Paper 22 0.539, Paper 23 0.243, Paper 24 0.104.
- **Version 2:** unchanged from the held-out report (Paper 22 0.389, Paper 23 0.239, Paper 24 0.103, Paper 13 0.097, …).

## 5. What this does not do

- **Version 2 is not re-read or re-assembled.** A rate the paper prints but version 2 did not take is not added. This
  includes the owner's digitized Paper 12 tensile rates.
- **The reference table is not corrected.** Its non-tensile rates are only left out of this analysis.
- **The sufficiency outcomes and verdicts of the held-out report are unchanged.** This is a sensitivity analysis made
  after the fact.
- **The rule for the site's reader goes on the Stage B list** (item 21 of `docs/sprint2/post_pilot_list.md`): the spall
  profile defines strain rate as the tensile (unloading) rate; a compressive, plastic-wave or model rate is recorded
  with its own label and kept out of the primary set.

## 6. Files (outside the repository)

| File | SHA-256 | What |
|---|---|---|
| `~/hc-work/spall/texts/Paper{1..30}.pages.json` | — | The reader's own pymupdf page text (`reader/read.pdf_text`), saved for this analysis |
| `~/hc-work/spall/scripts/save_texts.py` | `888ce77336abe98f34b527277e1c6450af8780c5499e46106ecf66e2fcc90904` | Saves the texts |
| `~/hc-work/spall/scripts/ctx.py` | `f001aa6b2d9f9d8dd284781e59ff4f14e2fccdcb837e4c7facd61ec0651a416c` | Prints a pattern's contexts in a saved text |
| `~/hc-work/spall/scripts/sr_sources.py` | `6b93905c9c3301ef73c9441aefad2a7c2dc22fa75386b553cbea4f48e63728f6` | Lists version 2's strain-rate sources |
| `~/hc-work/spall/scripts/sr_class.py` | `47f0b70ed13430c66a0c7a1e50c07049497e5dfce0f0832d55adf394b479aa94` | The classes, the removals and the runs; per-record detail in `reads/sr_class/` |
| `~/hc-work/spall/reads/sr_class/report.json` | `006288f39023981e5dbb2782d43d62348c332fa7771a16a56dfeb4fedb5f3820` | All runs, all sets, slope shares |
| `~/hc-work/spall/scripts/export_v2_values.py` | `7f16abc75bd2a447aaf60b6d9de40a4566b63bf9df62fc6ad7fd9eddda8d8060` | Task 1's export |
| `~/hc-work/spall/exports/v2_values_P1_2_3_10_12_22_28.csv` | `58221cdc63d626e38251a777c32e0feb4d48296bc6db0d9f273660f14444cf86` | Version 2's records for Papers 1, 2, 3, 10, 12, 22, 28 (reader output only) |

No container image is used, so no image digest is recorded.
