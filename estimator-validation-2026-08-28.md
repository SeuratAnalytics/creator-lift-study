# Estimator validation on simulated series — 28 Aug 2026

Queue item 2. Validated against synthetic series with known injected effects,
which is a better test than real data because the right answer is known.

Environment: R 4.3.3 in the cloud container, CausalImpact 1.3.0 over bsts
0.9.10, BoomSpikeSlab 1.2.6, Boom 0.9.15, BH pinned 1.78.0-0.

---

## The estimator works and retains what section 6 needs

`impact$model$posterior.samples` exists and is [draws x time] on the original
scale, so the cumulative-effect posterior is recoverable per event. Plan 5.3
and 6.1 both require draws rather than a point estimate, and `estimate_event`
now raises rather than falling back if they are ever absent — a silent
fallback to a mean and standard error is the easiest way to degrade this study
without anyone noticing, because a point estimate looks like a result.

Recovery on a single event: injected 74.75, estimated 75.75, 981 draws.
Across 30 replicates the point estimate is essentially unbiased, mean relative
error **-1.0%**.

## But calibration is not automatic, and it depends on one thing

    30 replicates, mixed null and non-null
      95% interval coverage        80%   (24/30)   nominal 95%
      null events called positive   6%   (1/16)    nominal 2.5%
      true effects detected        86%   (12/14)

Under-coverage of that size is not noise. Varying donor quality alone, holding
everything else fixed:

    donor correlation / noise      coverage   nulls called positive
      rho 0.95, sd 1.5               100%            0%
      rho 0.70, sd 3.0                75%           12%
      rho 0.40, sd 5.0                44%           50%

**With weak donors the estimator calls half of null events significant.**

## Why this matters before registration rather than after

Plan 5.2 retains any donor correlating above **0.3** in the pre-period, capped
at the ten highest. A pool consisting entirely of donors in the 0.3-0.5 range
is fully compliant with the rule, and that is the region where the simulation
says the estimator is not trustworthy.

Plan 8.2 is designed to catch exactly this: it runs placebos for every event
and pre-commits that "if placebo runs are called significant at a rate
materially above the nominal level, the estimator is not fit for this data and
the study reports that finding rather than the lift estimates." This
simulation predicts that clause has a real chance of firing, and the mechanism
would be donor quality rather than anything about creator advertising.

That is worth knowing now because the 0.3 threshold is a **registered
parameter**. Discovering after registration that the placebo battery fires,
when a defensible threshold could have been set beforehand, converts a
fixable design choice into a published null result about the estimator.

**Not changed.** The threshold decides which events enter the sample, so it is
the founder's under GOVERNANCE section 2.

## What has been implemented

`estimate_event` now records donor-pool quality with every estimate: mean, min
and max pre-period donor correlation, the donor count, and the pre-period
regression R-squared. These travel with the draws so published results can be
read against the thing that determines whether they are trustworthy. This is a
reporting addition and changes no exclusion.

## Options, none of which are mine to take

1. Leave 5.2 at 0.3 and rely on 8.2 to detect the problem after retrieval.
   Honest, and the study is built to survive it, but it risks spending the
   whole retrieval to conclude the estimator was unfit.
2. Raise the correlation threshold. Fewer events, better calibrated, and the
   floor arithmetic in 3.4 tightens again.
3. Keep 0.3 for donor admission but add a pre-registered **pool-level** gate,
   for example a minimum pre-period R-squared, which is what actually predicts
   calibration rather than any single donor's correlation.
4. Pre-commit to reporting estimates stratified by donor quality, which needs
   no exclusion change and is already supported by the diagnostic above.

Option 3 or 4 look strongest to me: the simulation shows pool-level predictive
power is the operative quantity, and individual correlations are a proxy for
it. But this is a sample-definition decision.
