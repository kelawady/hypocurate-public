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
