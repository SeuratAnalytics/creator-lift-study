# Falsification battery, plan section 8.2.
#
# Runs for EVERY event, not a sample, and the distributions are published
# across the whole sample rather than as selected examples.
#
#   placebo in time   the identical estimator on five randomly-selected
#                     pre-period dates on which no candidate event occurred
#                     for that brand. Should centre on zero.
#   placebo in units  the estimator with the five tier C control series as
#                     outcomes. These have no plausible exposure.
#
# The interpretation rule is pre-committed and is the point of the whole
# exercise: if the in-time distribution is not centred near zero, or placebos
# are called significant materially above the nominal rate, the estimator is
# not fit for this data and the study reports THAT rather than the lift
# estimates.
#
# v1.15 adds stratification by pool quality: simulation identified pool
# predictive power as the mechanism driving false positives, so an aggregate
# rate shows the symptom without the cause.
source("/tmp/R/estimate.R")

N_PLACEBO_DATES <- 5

placebo_in_time <- function(y, donors, pre, post, n = N_PLACEBO_DATES,
                            niter = 400, seed = NULL) {
  if (!is.null(seed)) set.seed(seed)
  win <- post[2] - post[1] + 1
  pre_len <- pre[2] - pre[1] + 1
  # candidate pseudo-upload dates: far enough in that a full pre-period and
  # outcome window fit entirely inside the real pre-period
  lo <- pre[1] + 40
  hi <- pre[2] - win
  if (hi <= lo) return(NULL)
  dates <- sort(sample(lo:hi, min(n, hi - lo + 1)))
  out <- lapply(dates, function(d0) {
    r <- tryCatch(estimate_event(y, donors, c(pre[1], d0 - 1),
                                 c(d0, d0 + win - 1), niter = niter),
                  error = function(e) NULL)
    if (is.null(r)) return(NULL)
    data.frame(placebo_date = d0, effect = r$abs_mean,
               p_positive = r$p_positive,
               called = r$p_positive > 0.975 || r$p_positive < 0.025)
  })
  do.call(rbind, Filter(Negate(is.null), out))
}

placebo_in_units <- function(controls, donors, pre, post, niter = 400) {
  out <- lapply(seq_len(ncol(controls)), function(j) {
    r <- tryCatch(estimate_event(controls[, j], donors, pre, post, niter = niter),
                  error = function(e) NULL)
    if (is.null(r)) return(NULL)
    data.frame(control = colnames(controls)[j], effect = r$abs_mean,
               p_positive = r$p_positive,
               called = r$p_positive > 0.975 || r$p_positive < 0.025)
  })
  do.call(rbind, Filter(Negate(is.null), out))
}

# Plan 8.2 interpretation rule, applied to the pooled placebo distribution.
# Returns the verdict rather than a judgement call at reporting time.
interpret_battery <- function(placebos, nominal = 0.05, tolerance = 2) {
  rate <- mean(placebos$called)
  centred <- t.test(placebos$effect)$p.value > 0.05
  list(
    n = nrow(placebos),
    called_rate = rate,
    nominal = nominal,
    centred_near_zero = centred,
    mean_effect = mean(placebos$effect),
    # "materially above" made explicit: more than twice nominal
    estimator_unfit = (rate > nominal * tolerance) || !centred
  )
}
