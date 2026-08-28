source("/tmp/R/simulate.R"); source("/tmp/R/estimate.R")
N <- 30
effs <- rep(c(0, 0, 0.05, 0.10), length.out = N)
cov <- fp <- rel_err <- numeric(0); pos <- logical(0)
for (i in seq_len(N)) {
  d <- simulate_event(seed = 500 + i, effect = effs[i])
  r <- estimate_event(d$y, d$donors, d$pre, d$post, niter = 800, seed = 500 + i)
  cov <- c(cov, d$true_effect_abs >= r$abs_lo && d$true_effect_abs <= r$abs_hi)
  pos <- c(pos, r$p_positive > 0.975)
  if (effs[i] > 0) rel_err <- c(rel_err, (r$abs_mean - d$true_effect_abs) / d$true_effect_abs)
}
nulls <- effs == 0
cat("\n=== estimator calibration,", N, "replicates ===\n")
cat(sprintf("  95%% interval coverage        %.0f%%  (%d/%d)   nominal 95%%\n",
            100*mean(cov), sum(cov), N))
cat(sprintf("  null events called positive  %.0f%%  (%d/%d)   nominal 2.5%%\n",
            100*mean(pos[nulls]), sum(pos[nulls]), sum(nulls)))
cat(sprintf("  true effects detected        %.0f%%  (%d/%d)\n",
            100*mean(pos[!nulls]), sum(pos[!nulls]), sum(!nulls)))
cat(sprintf("  mean relative error on effect %+.1f%%\n", 100*mean(rel_err)))
