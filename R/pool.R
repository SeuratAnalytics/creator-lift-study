# Pooling, plan sections 6.1 and 6.2.
#
# Primary: Bayesian multilevel meta-regression in brms. Event effects enter
# with their per-event posterior uncertainty -- which is why 5.3 retains draws
# rather than a point estimate. Crossed random intercepts for brand and
# creator, NOT nested: a creator promotes many brands and a brand uses many
# creators. Reach enters as a restricted cubic spline with knots at the 10th,
# 50th and 90th percentiles, which lets the shape be non-linear without
# assuming a threshold. Weakly-informative half-Normal on heterogeneity.
#
# Confirmatory: metafor::rma.mv, REML, same random structure, cluster-robust
# errors via clubSandwich with the Tipton small-sample correction.
#
# Both are reported. If they disagree materially both are published; we do not
# choose the one we prefer.
suppressPackageStartupMessages({library(metafor); library(clubSandwich)})

# Restricted cubic spline basis, knots at the 10th/50th/90th percentiles.
rcs_basis <- function(x, knots = quantile(x, c(0.1, 0.5, 0.9))) {
  k <- as.numeric(knots); kn <- length(k)
  pos <- function(u) ifelse(u > 0, u^3, 0)
  denom <- (k[kn] - k[1])^2
  s <- pos(x - k[1]) - pos(x - k[kn - 1]) * (k[kn] - k[1]) / (k[kn] - k[kn - 1]) +
       pos(x - k[kn]) * (k[kn - 1] - k[1]) / (k[kn] - k[kn - 1])
  cbind(x = x, s1 = s / denom)
}

# CONFLICT IN PLAN 6.2, unresolved and reported rather than papered over.
#
# 6.2 asks for crossed brand and creator random effects AND cluster-robust
# standard errors via clubSandwich with the Tipton correction. Those two are
# not jointly available: clubSandwich requires random effects nested within the
# clustering variable, and crossed effects are by definition nested in neither.
# Both cluster=brand and cluster=creator fail on a crossed fit. Verified:
#
#   crossed brand+creator, cluster=brand      FAILED
#   crossed brand+creator, cluster=creator    FAILED
#   brand only,            cluster=brand      OK  reach p=0.0092, df=8.5
#   creator only,          cluster=creator    OK  reach p=0.0232, df=10.7
#
# This is a property of the estimator, not a bug to work around. The choice is
# the founder's: crossed effects with model-based standard errors, or a single
# random effect with the robust errors 6.2 specifies. Both are computed below
# so the decision can be made against numbers.
pool_confirmatory <- function(d) {
  b <- rcs_basis(d$log_views)
  d$rcs_x <- b[, "x"]; d$rcs_s1 <- b[, "s1"]
  d$vi <- d$se^2
  m <- metafor::rma.mv(
    yi = d$yi, V = d$vi,
    mods = ~ rcs_x + rcs_s1 + video_age_days,
    random = list(~ 1 | brand, ~ 1 | creator),   # crossed, not nested
    method = "REML", data = d, sparse = TRUE
  )
  # crossed fit: model-based inference only, robust unavailable
  crossed_p <- m$pval[which(names(coef(m)) == "rcs_x")]

  # single-random-effect fit: robust errors as 6.2 specifies them
  m_b <- metafor::rma.mv(yi = d$yi, V = d$vi,
                         mods = ~ rcs_x + rcs_s1 + video_age_days,
                         random = list(~ 1 | brand), method = "REML",
                         data = d, sparse = TRUE)
  rob <- tryCatch(metafor::robust(m_b, cluster = d$brand, clubSandwich = TRUE),
                  error = function(e) NULL)

  list(model = m, model_brand_only = m_b, robust = rob,
       reach_coef = unname(coef(m)["rcs_x"]),
       reach_p = crossed_p,
       reach_p_robust = if (!is.null(rob)) rob$pval[2] else NA_real_,
       robust_df = if (!is.null(rob)) rob$ddf[2] else NA_real_,
       robust_available_on_crossed = FALSE,
       tau2 = sum(m$sigma2))
}

# Primary model. Requires brms/Stan; skipped where unavailable, and its absence
# is reported rather than silently substituted by the confirmatory model.
pool_primary <- function(d, iter = 2000, chains = 2) {
  if (!requireNamespace("brms", quietly = TRUE)) {
    return(list(available = FALSE,
                reason = "brms not installed; primary model not run"))
  }
  b <- rcs_basis(d$log_views)
  d$rcs_x <- b[, "x"]; d$rcs_s1 <- b[, "s1"]
  f <- brms::bf(yi | se(se) ~ rcs_x + rcs_s1 + video_age_days +
                  (1 | brand) + (1 | creator))
  pri <- c(brms::prior(normal(0, 1), class = "b"),
           brms::prior(normal(0, 0.5), class = "sd"))   # weakly-informative half-Normal
  fit <- brms::brm(f, data = d, prior = pri, iter = iter, chains = chains,
                   refresh = 0, silent = 2)
  list(available = TRUE, model = fit)
}
