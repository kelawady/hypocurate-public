# Reader version 2: draft wording for CLAUDE.md rule 2 (for the owner's approval)

Version 2026-11-28 v2: **approved by the owner with one edit** (a figure point completes a record only when what it matches identifies exactly one record). The Stage A text of the Reader and Figure Reader bullets stays as it is: it describes the frozen
Stage A tools, whose results stand. Each bullet gains one sub-paragraph for version 2. Rule 1 (code decides), the
access contract, and rules 3-14 are unchanged. A safeguard change: owner's approval and a second-model review.

## Reader: added after the Stage A text

> **Version 2** (`hypocurate/reader/v2/`; owner, 2026-11-28): label, don't discard. A stated value whose quote code
> cannot confirm in the paper's text is kept with the label "unverified"; a value whose unit code cannot confirm is
> kept with the label "unit unverified"; a value the paper states once for a series or condition is carried to every
> shot in it, with the label "series value", unless the paper excludes that shot. Nothing the paper does not print is
> copied from another shot. A label never decides a value: code still applies the profile's source priority, and the
> locked plan decides whether each label's values enter a set (each label has a sensitivity set that drops it). The
> reader is still never told the claim, its direction, the plan or other papers' values, and has no say over inclusion
> or over which candidate is used.

## Figure Reader: added after the Stage A text

> **Version 2** (owner, 2026-11-28): for velocity traces the Figure Reader's reading is primary and code's pixel
> measurement is the cross-check. When the two disagree by more than the profile's threshold, the primary value is kept
> with the label "cross-check disagrees" and both readings are recorded; they are never merged or averaged. A figure
> that code cannot calibrate is read by the Figure Reader alone, with the label "by eye". For data plots code's
> measurement stays primary, as in Stage A. A spall strength or a strain rate derived from a figure reading (a pullback
> or an unloading slope) by a named formula, with inputs the paper prints or the cited reference table gives, enters the
> record with the label "derived" and its formula and inputs; code does the arithmetic. A figure point completes an
> existing record, with the label "from figure", only when the printed quantities it matches (shot label, impact
> velocity, thickness, temperature) identify exactly one record; a point that matches several records or none becomes
> a new record with the label "possible duplicate".

## What this changes against Stage A

| Stage A (stays for Stage A) | Version 2 |
|---|---|
| A quote is required for every stated value; a value without one is kept with its refusal status and not used | Kept and usable, labelled "unverified"; the plan's sensitivity set drops it |
| Code's pixel measurement primary; a reading by eye only a cross-check and a fallback, ranked below | Traces: the vision reading primary, the pixel measurement the cross-check. Plots: unchanged |
| A flagged measured trace value withheld (owner, 2026-11-27) | Kept, labelled "cross-check disagrees" |
| Formulas from figure inputs kept apart ("figure_plain_formula", decision 3) | Enter the record, labelled "derived" |
| A figure point matched only through a stated quantity or an exact sample ID | Also by any printed quantity, when what it matches identifies exactly one record; otherwise (several or none) a new record, "possible duplicate" |
