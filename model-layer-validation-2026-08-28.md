# Estimation, pooling and threshold validated on simulated data — 28 Aug 2026

Queue items 2, 3, 5, 6. Item 4 held: section 5.5 was absent from v1.15 and
arrived in v1.16 after this run; it is next.

R 4.3.3, CausalImpact 1.3.0 over bsts 0.9.10 / BoomSpikeSlab 1.2.6 / Boom
0.9.15, BH pinned 1.78.0-0, metafor 5.0.1, clubSandwich 0.7.0, segmented 2.2.1.

---

## 5.2a pool adequacy gate: threshold derived, not chosen

152 replicates across 14 donor-quality regimes. Each records held-out pool
accuracy (out-of-sample R-squared on the final 14 pre-period days) against
realised interval coverage and null rejection rate.

    accuracy bin     n   coverage   null rejection
    (-Inf, 0]       45      0.733       0.148
    (0,   0.3]      15      0.667       0.200
    (0.3, 0.5]      32      0.875       0.067
    (0.5, 0.6]      13      0.769       0.000
    (0.6, 0.65]     11      1.000       0.000
    (0.65,0.7]       6      1.000       0.000
    (0.7,  Inf]     30      0.867       0.000

Cumulative, retaining everything above each candidate threshold:

    thr    n   coverage   null rejection   retained
    0.30  92     0.880       0.023           61%
    0.50  60     0.883       0.000           39%
    0.55  53     0.906       0.000           35%
    0.60  47     0.915       0.000           31%    <- chosen
    0.70  30     0.867       0.000           20%

**Threshold: out-of-sample R-squared >= 0.60.** Coverage is maximised there,
and null rejection is zero from 0.50 upward. The quantity that drives the 8.2
interpretation rule is the null rejection rate, and the gate takes it to zero
from 15% in the worst regime.

**Reported honestly: coverage plateaus near 0.92 and does not reach the
nominal 0.95 at any threshold.** The gate removes the regime where the
estimator calls half of null events significant. It does not make the
intervals exactly nominal, and that residual belongs in the published
limitations rather than in a threshold tuned until the number looks right.
Retention percentages are against a grid that deliberately over-samples poor
regimes and are not a prediction of how many real events pass.

## Item 2, estimation

Point estimates unbiased: -1.0% mean relative error over 30 replicates, single
event 75.75 recovered against a true 74.75, 981 draws retained. The runner
raises rather than substituting a point estimate if draws are ever absent.

## Item 3, falsification battery

Implemented: placebo in time on five pre-period pseudo-dates per event,
placebo in units on the tier C controls, and `interpret_battery` returning the
8.2 verdict mechanically — "materially above nominal" is fixed at twice the
nominal rate rather than judged at reporting time. Stratification by pool
quality is carried by the diagnostics recorded in item 2.

## Item 5, pooling — and a conflict in 6.2 that cannot be implemented as written

Confirmatory model recovers the truth: reach coefficient p=0.007 on a panel
with a real dose-response, p=0.83 on a null panel.

**6.2 asks for crossed brand and creator random effects AND cluster-robust
errors via clubSandwich with the Tipton correction. Those are not jointly
available.** clubSandwich requires random effects nested within the clustering
variable, and crossed effects are nested in neither. Verified:

    crossed brand+creator, cluster=brand      FAILS
    crossed brand+creator, cluster=creator    FAILS
    brand only,            cluster=brand      OK   reach p=0.0092, df=8.5
    creator only,          cluster=creator    OK   reach p=0.0232, df=10.7

This is a property of the estimator, not a bug to route around. HKSJ on a
single pooled coefficient works and is unaffected. The choice — crossed
effects with model-based standard errors, or one random effect with the robust
errors 6.2 specifies — is a founder decision. Both are computed so it can be
made against numbers rather than in the abstract.

## Item 6, threshold procedure: finds one where there is one, and not otherwise

    data                    step 1 p      detected   location
    with a threshold        1.96e-09      yes        285,786 views
    linear, no threshold    0.796         no         steps 2-4 not run
    flat, no reach effect   0.127         no         steps 2-4 not run

True threshold was 300,000 views. Recovered at 285,786, confidence interval
spanning 0.29 orders of magnitude, so identified under the section 7 rule.
Permutation p=0.000. Steps 2 through 4 are unreachable except through step 1,
which is what section 7 requires.

**Three failures were found and fixed in getting there, all of which would
have produced wrong published results silently.**

1. `pscore.test` returned NA because it re-evaluates the fitted model's call
   in an environment where a local data frame is not visible. The procedure
   read NA as "no threshold" — a false negative from a technical failure, on
   data containing a real breakpoint. Now the data frame is embedded in the
   call, and an unusable existence test halts the procedure with an explicit
   verdict rather than reporting a negative.
2. Embedding a **weights** vector alongside the data produced the opposite
   failure: **p = 1.2e-56 on purely linear data**, a threshold where none
   exists. Every route to a precision-weighted fit failed in one of these two
   ways, so step 1 runs unweighted, where all three validation cases behave
   correctly. Inverse-variance weighting would be preferable in principle and
   is not available here without reintroducing a false positive in the one
   test section 7 is built around.
3. `segmented` does not reliably converge without an explicit starting value,
   which read as "existence rejected but location did not converge". A median
   start fixes it.

None of these are visible without simulated data where the answer is known.
