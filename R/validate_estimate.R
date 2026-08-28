# Validation of the per-event estimator against known injected effects.
source("/tmp/R/simulate.R"); source("/tmp/R/estimate.R")

cat(sprintf("%-8s %8s %9s %9s %9s %7s %6s\n",
            "case", "true", "est", "lo95", "hi95", "covers", "p>0"))
res <- list()
for (i in 1:6) {
  eff <- c(0.00, 0.00, 0.03, 0.08, 0.08, 0.15)[i]
  d <- simulate_event(seed = 100 + i, effect = eff)
  r <- estimate_event(d$y, d$donors, d$pre, d$post, niter = 1000, seed = 100 + i)
  covers <- d$true_effect_abs >= r$abs_lo && d$true_effect_abs <= r$abs_hi
  res[[i]] <- list(eff = eff, covers = covers, p = r$p_positive,
                   draws = r$n_draws)
  cat(sprintf("%-8s %8.1f %9.1f %9.1f %9.1f %7s %6.2f\n",
              paste0("eff=", eff), d$true_effect_abs, r$abs_mean,
              r$abs_lo, r$abs_hi, covers, r$p_positive))
}
nulls <- Filter(function(x) x$eff == 0, res)
cat("\n  draws retained per event:", res[[1]]$draws, "\n")
cat("  95% interval coverage:", sum(sapply(res, function(x) x$covers)), "/", length(res), "\n")
cat("  null events called positive at 95%:",
    sum(sapply(nulls, function(x) x$p > 0.975)), "/", length(nulls), "\n")
