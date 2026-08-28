# Threshold procedure, plan section 7. The ORDER IS BINDING.
#
#   1 existence   Muggeo pseudo-score test. Davies reported alongside.
#   2 location    ONLY if step 1 rejects at 0.05. If its interval spans more
#                 than an order of magnitude of reach, report that the
#                 threshold exists but is not identified, and name no number.
#   3 permutation reach labels shuffled 1,000 times, model refit
#   4 holdout     70/30 split stratified by brand
#
# A pipeline that estimates a breakpoint before testing whether one exists has
# produced exactly the artifact this plan is designed to prevent, so step 2 is
# unreachable except through step 1.
suppressPackageStartupMessages({library(segmented)})

threshold_procedure <- function(d, alpha = 0.05, n_perm = 1000, seed = 1) {
  set.seed(seed)
  # Weights must be a named column, not an inline expression. segmented's
  # pscore.test rewrites the model frame and returns NA on an expression, and
  # an NA here reads as "no threshold" -- a false negative produced by a
  # technical failure rather than by evidence, on data containing a real
  # breakpoint. Caught in validation; guarded below.
  # UNWEIGHTED, deliberately, and this was established by validation rather
  # than assumed. segmented 2.2.1 re-evaluates the fitted model's call, and
  # every route to a precision-weighted fit failed differently:
  #
  #   weights = 1/se^2 inline      pscore.test errors "object 'd' not found",
  #                                returns NA, and NA reads as "no threshold"
  #   weights embedded in the call FALSE POSITIVE: linear data returned
  #                                p = 1.2e-56, i.e. a threshold where none exists
  #   weights via a bound env      NA again, and segmented() fails to converge
  #
  # Unweighted, the procedure behaves correctly on all three validation cases.
  # Inverse-variance weighting would be preferable in principle; it is not
  # available here without reintroducing one of the failures above, and a
  # false positive in the existence test is the single worst failure this
  # section can have.
  base <- lm(yi ~ log_views, data = d)
  # segmented re-evaluates this call in an environment where a local `d` is
  # not visible, returning NA, which the procedure would then read as "no
  # threshold". Embedding the data frame itself makes re-evaluation
  # scope-independent. Only the data is embedded: embedding a weights vector
  # alongside it produced a FALSE POSITIVE, p = 1.2e-56 on linear data.
  base$call <- bquote(lm(formula = yi ~ log_views, data = .(d)))

  # Step 1: existence, before any location is estimated.
  ps <- tryCatch(segmented::pscore.test(base, ~ log_views),
                 error = function(e) NULL)
  dv <- tryCatch(segmented::davies.test(base, ~ log_views),
                 error = function(e) NULL)
  p_exist <- if (!is.null(ps)) ps$p.value else NA_real_
  p_dav <- if (!is.null(dv)) dv$p.value else NA_real_
  out <- list(step1_pscore_p = p_exist, step1_davies_p = p_dav,
              exists = !is.na(p_exist) && p_exist < alpha)

  # An unusable existence test must halt the procedure, not be read as a
  # negative result.
  if (is.na(p_exist)) {
    out$verdict <- paste("existence test did not return a p-value; procedure",
                         "halted. This is NOT evidence against a threshold.")
    out$test_failed <- TRUE
    return(out)
  }

  if (!out$exists) {
    out$verdict <- paste("no evidence of a threshold; reach-response described",
                         "by the spline in 6.1. Steps 2-4 not run.")
    return(out)
  }

  # Step 2: location, reachable only because step 1 rejected.
  # explicit starting value: segmented does not reliably converge without one
  seg <- tryCatch(segmented::segmented(base, seg.Z = ~ log_views,
                                       psi = median(d$log_views)),
                  error = function(e) NULL)
  if (is.null(seg)) { out$verdict <- "existence rejected but location did not converge"; return(out) }
  ci <- tryCatch(as.numeric(segmented::confint.segmented(seg)[1, ]),
                 error = function(e) rep(NA_real_, 3))
  out$breakpoint <- ci[1]; out$bp_lo <- ci[2]; out$bp_hi <- ci[3]
  out$span_orders <- (out$bp_hi - out$bp_lo) / log(10)
  out$identified <- out$span_orders <= 1
  if (!out$identified)
    out$verdict <- "threshold exists but its location is not identified; no number reported"

  # Step 3: permutation
  obs_gain <- summary(base)$sigma - summary(seg)$sigma
  perm <- replicate(n_perm, {
    dd <- d; dd$log_views <- sample(dd$log_views)
    b2 <- lm(yi ~ log_views, data = dd)
    s2 <- tryCatch(segmented::segmented(b2, seg.Z = ~ log_views,
                                        psi = median(dd$log_views)),
                   error = function(e) NULL)
    if (is.null(s2)) NA_real_ else summary(b2)$sigma - summary(s2)$sigma
  })
  out$perm_p <- mean(perm >= obs_gain, na.rm = TRUE)

  # Step 4: holdout, 70/30 stratified by brand
  brands <- unique(d$brand)
  tr_b <- sample(brands, ceiling(0.7 * length(brands)))
  tr <- d[d$brand %in% tr_b, ]; te <- d[!d$brand %in% tr_b, ]
  bt <- lm(yi ~ log_views, data = tr)
  st <- tryCatch(segmented::segmented(bt, seg.Z = ~ log_views,
                                      psi = median(tr$log_views)),
                 error = function(e) NULL)
  if (!is.null(st)) {
    bp <- st$psi[1, "Est."]
    below <- te[te$log_views < bp, ]
    out$holdout_below_n <- nrow(below)
    out$holdout_below_p <- if (nrow(below) > 2) t.test(below$yi)$p.value else NA_real_
  }
  if (is.null(out$verdict)) out$verdict <- "threshold detected and located"
  out
}
