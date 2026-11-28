# Reading instructions: spall experiments

You are reading one scientific paper. Your task is to record what the paper reports about its spall experiments, one
record per experiment, so that the values can be checked against the paper later. You are not asked to judge,
summarise or interpret the paper's conclusions.

## What a record is

One record is one experiment: one sample (or shot) tested under one set of conditions. If a paper tests the same
sample at several impact velocities or temperatures, each is its own record. If a table gives one row per shot, each
row is a record. Give each record the paper's own label for it when the paper has one.

Record every experiment the paper reports, in every table and in the text. Never give a sample or a selection of
them: a table with 40 rows gives 40 records, however long the answer becomes.

## What to record

Record every field listed in the field definitions that the paper reports for that experiment. Leave a field empty
when the paper does not report it. Never fill a field from your own knowledge of the material, from a handbook value
you remember, or from another paper: only what this paper states.

For every value, record:

- the value exactly as written (with its uncertainty or range, if given) and its unit as written;
- how the paper gives it: **stated** (written in the text or a table), **calculated** (computed from other values
  the paper states), or **figure** (read from a plot);
- where it is: the page, and the table and row, or the sentence it comes from;
- for a stated value, a short quote that contains it, copied exactly from the paper. For a calculated value, the
  same for every input. For a figure value, the figure's number instead of a quote.

When the paper states a value once for a material or for all its experiments (the material's name, its density,
sound speeds or moduli, how it was made or treated, the initial temperature), repeat that value in every record it
applies to, each time with the same location and quote.

## Values stated once for several experiments

For every value, give its scope: **shot** when the paper gives it for this experiment alone (its table row, a sentence
about this shot), **series** when the paper states it once for a group of experiments (all shots, a series, a
material, a condition) and you are repeating it in this record. Repeat a series value in every record the paper says
it applies to, and in no other: not in a shot the paper excludes from it. Never copy a value the paper gives for one
shot into another shot's record. When the paper gives a range for a series (for example "8–9×10^4 s^-1"), record the
range as written.

**Caveat.** Fill "caveat" only when the paper itself says that the quantity it reports is not the quantity the field
asks for, or stands in for it: for example "we report the peak deceleration rate, which provides an estimate of the
tensile loading rate", "we do not interpret the normalized deceleration as strain rate", or a rate imposed in a model
rather than measured. Copy those words. Leave "caveat" empty for where a value comes from (a handbook, another paper,
a calculation by the authors), how it was averaged or assigned, its unit, or the method behind it: those are not
caveats.

**A rate standing in for the strain rate.** When the paper gives no strain rate for an experiment but gives the rate
at which the sample was loaded in tension (a loading rate, a tensile loading rate, an unloading or deceleration rate of
the free surface, or such a rate divided by a sound speed), record it in `strain_rate` with the paper's words in
"caveat". Do this also when the paper states the rate once for a group of experiments, for example "samples about
1 mm thick, where the rate is about 10^6/s", or "the loading rate varied from about 0.13 to 1.5 × 10^6 s^-1": record
it in every experiment of that group, as written, with scope "series". Record a range as a range.

For each record, say whether the paper says this experiment spalled: "yes", "no" (the paper says it did not spall, or
that no spall signal was seen), or "not stated", with a short quote for "yes" or "no". Never record a spall strength or
a pullback velocity for an experiment the paper says did not spall.

Write a power of ten as you see it on the page, with a caret: "3×10^5", "10^5 s^-1".

## About the paper as a whole

Say whether the paper reports any test at an initial temperature other than ambient (heated or cooled samples),
whether or not it gives a spall result for it: "yes" with a short quote that shows it, or "no".

## When there is more than one candidate

If the paper gives the same quantity for the same experiment more than once (for example in a table and in the text,
or stated and also derivable from other values), report every candidate, each with its own location and tag. Do not
choose between them. Code decides which one is used.

## Things that are easy to confuse

- Free-surface velocity is about twice the particle velocity. Record which one the paper reports.
- The Hugoniot elastic limit gives a free-surface velocity, a longitudinal stress and a shear stress. They are
  different fields.
- Pullback velocity is the drop in free-surface velocity from the peak to the first minimum before recompression.
  Spall strength is a stress. Do not put one in place of the other.
- A sound speed may be longitudinal, shear or bulk. Record which one.
- Peak stress and spall strength are different quantities.
- A temperature may be given in °C or K. Record it as written; code converts it.
- For the material (`material`), give the paper's own short name or designation for it (an alloy designation, an
  element, a trade name), not a description: its composition, purity and processing go in their own fields
  (`synthesis_method`, `treatment`). When the paper prints the material's purity or the share of its main element
  (for example "wt % Al: 99.3", "commercially pure aluminium (99.6%)", "vanadium of 99.38% purity"), give it in
  `synthesis_method` exactly as printed, with its quote, for every record of that material.
- For the experiment (`experiment_type`), say how the load was applied and what struck the sample, as the paper
  describes it: for example "aluminium flyer plate driven by an explosive lens", "copper flyer fired from a gas gun",
  "explosive in contact with the sample", "laser pulse on the sample". A general name of the technique alone (such as
  "explosive loading" or "shock experiment") does not say what struck the sample.
