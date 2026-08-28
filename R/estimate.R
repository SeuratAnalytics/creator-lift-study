# Per-event estimation, plan section 5.3.
#
# Bayesian structural time-series per Brodersen et al. (2015) as implemented in
# CausalImpact. State: local level, weekly seasonality (period 7), static
# regression on the donor pool. Default package priors. Fit on the pre-period,
# forecast through the outcome window, effect taken as the posterior
# distribution of the cumulative difference between observed and predicted.
#
# FULL POSTERIOR DRAWS ARE RETAINED. Plan 5.3 and 6.1 both require it: the
# pooling layer carries per-event uncertainty forward, and collapsing to a mean
# and standard error here throws away what the multilevel model needs. This is
# the single easiest place to silently degrade the study, because a point
# estimate looks like a result.

suppressPackageStartupMessages({
  library(CausalImpact)
  library(bsts)
})

NITER <- 2000        # posterior draws retained per event
BURN_FRACTION <- 0.1

# Returns the cumulative-effect posterior draws and a summary, never only the
# summary.
estimate_event <- function(y, donors, pre, post, niter = NITER, seed = NULL) {
  if (!is.null(seed)) set.seed(seed)
  dat <- cbind(y = y, donors)

  impact <- CausalImpact(
    data = zoo::zoo(dat),
    pre.period = pre, post.period = post,
    model.args = list(
      niter = niter,
      nseasons = 7,             # weekly seasonality, plan 5.3
      season.duration = 1,
      dynamic.regression = FALSE,   # STATIC regression, plan 5.3
      standardize.data = TRUE
    )
  )

  # Posterior draws of the counterfactual, [draw, time], original scale.
  cf <- impact$model$posterior.samples
  post_idx <- post[1]:post[2]
  observed_sum <- sum(y[post_idx])

  if (is.null(cf)) {
    # Refuse rather than fall back to a point estimate, which would silently
    # defeat the whole purpose of this function.
    stop("impact$model$posterior.samples absent: cannot retain draws")
  }

  # Donor-pool quality, recorded with every estimate.
  #
  # Simulation shows this estimator's calibration is a function of donor
  # quality and nothing else: with donors at rho 0.95 the 95% interval covers
  # 100% of the time and no null is called positive; at rho 0.70 coverage
  # falls to 75% and 12% of nulls are called positive; at rho 0.40 coverage is
  # 44% and HALF of nulls are called positive. Plan 5.2 admits any donor
  # correlating above 0.3, so a pool can legitimately consist of donors in the
  # range where the estimator is not trustworthy. The number is therefore
  # carried forward with the estimate rather than discarded, so that the
  # published results can be read against it.
  pre_idx <- pre[1]:pre[2]
  donor_cors <- suppressWarnings(
    apply(donors[pre_idx, , drop = FALSE], 2, function(d) cor(d, y[pre_idx])))
  donor_cors <- donor_cors[is.finite(donor_cors)]
  pre_fit <- suppressWarnings(
    stats::lm(y[pre_idx] ~ donors[pre_idx, , drop = FALSE]))
  pre_r2 <- summary(pre_fit)$r.squared

  cf_sum <- rowSums(cf[, post_idx, drop = FALSE])
  draws_abs <- observed_sum - cf_sum          # cumulative absolute effect
  draws_rel <- draws_abs / cf_sum             # cumulative relative effect

  list(
    draws_abs = draws_abs,
    draws_rel = draws_rel,
    n_draws = length(draws_abs),
    # summaries are derived FROM the draws and never replace them
    abs_mean = mean(draws_abs),
    abs_lo = unname(quantile(draws_abs, 0.025)),
    abs_hi = unname(quantile(draws_abs, 0.975)),
    rel_mean = mean(draws_rel),
    rel_lo = unname(quantile(draws_rel, 0.025)),
    rel_hi = unname(quantile(draws_rel, 0.975)),
    p_positive = mean(draws_abs > 0),
    # donor quality diagnostics, published beside the estimate
    donor_cor_mean = mean(donor_cors),
    donor_cor_min = min(donor_cors),
    donor_cor_max = max(donor_cors),
    n_donors = length(donor_cors),
    pre_period_r2 = pre_r2,
    impact = impact
  )
}

# Persist draws per event. One file per event, so a re-run of one event cannot
# corrupt another, and so the pooling layer reads what was actually fitted.
persist_event <- function(res, event_id, dir = "data/posteriors") {
  dir.create(dir, showWarnings = FALSE, recursive = TRUE)
  saveRDS(list(event_id = event_id,
               draws_abs = res$draws_abs,
               draws_rel = res$draws_rel),
          file.path(dir, paste0(event_id, ".rds")))
}
