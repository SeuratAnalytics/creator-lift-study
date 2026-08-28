# Pool adequacy gate, plan section 5.2a.
#
# Admission at correlation 0.3 governs which series may enter a pool. Whether
# the resulting pool can predict the outcome well enough for the estimator's
# intervals to mean anything is a different question, and simulation showed
# they come apart: a pool of donors all correlating 0.3-0.5 is fully compliant
# and sits in the regime where half of null events are called significant.
#
# Held out rather than in-sample, deliberately. In-sample fit across ten donors
# can be driven high by overfitting, which is the precise failure this gate
# exists to catch. A held-out prediction is the same operation the estimator
# performs on the post-period, and uses only pre-period data, so it is
# computable before any outcome exists.

suppressPackageStartupMessages({library(CausalImpact); library(zoo)})

HOLDOUT_DAYS <- 14

# THRESHOLD, derived by simulation before registration, not chosen afterward.
#
# 152 replicates across 14 donor-quality regimes, recording held-out pool
# accuracy against realised coverage and null rejection rate:
#
#   accuracy bin     n   coverage   null rejection
#   (-Inf, 0]       45      0.733       0.148
#   (0,   0.3]      15      0.667       0.200
#   (0.3, 0.5]      32      0.875       0.067
#   (0.5, 0.6]      13      0.769       0.000
#   (0.6, 0.65]     11      1.000       0.000
#   (0.65,0.7]       6      1.000       0.000
#   (0.7,  Inf]     30      0.867       0.000
#
# Cumulative, retaining everything above each candidate:
#
#   thr    n   coverage   null rejection
#   0.30  92     0.880       0.023
#   0.50  60     0.883       0.000
#   0.55  53     0.906       0.000
#   0.60  47     0.915       0.000     <- chosen
#   0.70  30     0.867       0.000
#
# Chosen at 0.60: coverage is maximised there, and null rejection is zero at
# every threshold from 0.50 up. The rate that drives the 8.2 interpretation
# rule is the null rejection rate, and the gate drives it to zero.
#
# Reported honestly: coverage plateaus around 0.92 and does NOT reach the
# nominal 0.95 at any threshold. The gate removes the regime where the
# estimator calls half of nulls significant; it does not make the intervals
# exactly nominal. That residual belongs in the published limitations rather
# than in a threshold tuned until the number looks right.
MIN_POOL_ACCURACY <- 0.60

# Out-of-sample R-squared on the held-out tail of the pre-period.
# Scale-free, so comparable across brands whose indices differ in level, and
# negative when the pool predicts worse than the held-out mean.
pool_adequacy <- function(y, donors, pre, niter = 500, holdout = HOLDOUT_DAYS,
                          seed = NULL) {
  if (!is.null(seed)) set.seed(seed)
  pre_end <- pre[2]
  fit_end <- pre_end - holdout
  if (fit_end - pre[1] < 30) return(list(oos_r2 = NA_real_, n_holdout = 0))

  dat <- cbind(y = y, donors)[pre[1]:pre_end, , drop = FALSE]
  imp <- CausalImpact(
    zoo::zoo(dat),
    pre.period  = c(1, fit_end - pre[1] + 1),
    post.period = c(fit_end - pre[1] + 2, pre_end - pre[1] + 1),
    model.args = list(niter = niter, nseasons = 7, season.duration = 1,
                      dynamic.regression = FALSE, standardize.data = TRUE)
  )
  idx <- (fit_end + 1):pre_end
  obs <- y[idx]
  pred <- as.numeric(imp$series$point.pred)[(fit_end - pre[1] + 2):(pre_end - pre[1] + 1)]
  sse <- sum((obs - pred)^2)
  sst <- sum((obs - mean(obs))^2)
  r2 <- 1 - sse / sst
  list(oos_r2 = r2, n_holdout = length(idx),
       rmse = sqrt(mean((obs - pred)^2)),
       passes_gate = isTRUE(r2 >= MIN_POOL_ACCURACY),
       threshold = MIN_POOL_ACCURACY)
}
