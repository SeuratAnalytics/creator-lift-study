source("/tmp/R/simulate.R"); source("/tmp/R/pool.R"); source("/tmp/R/threshold.R")

# Panel with per-event noise standing in for posterior SDs.
make_panel <- function(n, thr, slope, seed) {
  p <- simulate_panel(n_events=n, threshold_log_views=thr, slope=slope, seed=seed)
  p$se <- runif(n, 0.01, 0.03)
  p$yi <- p$true_effect + rnorm(n, 0, p$se)
  p
}

cat("=== 6.2 confirmatory pooling, metafor rma.mv ===\n")
p <- make_panel(60, log(3e5), 0.05, 11)
r <- pool_confirmatory(p)
cat(sprintf("  reach coefficient %+.4f  p=%.4g   tau2=%.5f\n",
            r$reach_coef, r$reach_p, r$tau2))
cat(sprintf("  crossed fit (model-based) reach p=%.4g\n", r$reach_p))
cat(sprintf("  brand-only fit + CR2/Tipton robust reach p=%.4g (df=%.1f)\n",
            r$reach_p_robust, r$robust_df))
p0 <- make_panel(60, log(3e5), 0.0, 12)   # no dose-response at all
r0 <- pool_confirmatory(p0)
cat(sprintf("  null panel: reach coefficient %+.4f  p=%.4g\n",
            r0$reach_coef, r0$reach_p))

cat("\n=== 7 threshold procedure, order binding ===\n")
cat("  -- data WITH a threshold --\n")
t1 <- threshold_procedure(make_panel(80, log(3e5), 0.06, 21), n_perm=200)
cat(sprintf("     step1 pscore p=%.4g  davies p=%.4g  exists=%s\n",
            t1$step1_pscore_p, t1$step1_davies_p, t1$exists))
if (t1$exists && is.numeric(t1$breakpoint)) cat(sprintf(
     "     breakpoint log=%.2f (views %.0f) CI span %.2f orders  perm p=%.3f  identified=%s\n",
     t1$breakpoint, exp(t1$breakpoint), t1$span_orders, t1$perm_p, t1$identified))
cat("     verdict:", t1$verdict, "\n")

cat("  -- data WITHOUT a threshold (pure linear) --\n")
pl <- make_panel(80, log(1), 0.05, 22)    # threshold below all data = linear
t2 <- threshold_procedure(pl, n_perm=200)
cat(sprintf("     step1 pscore p=%.4g  exists=%s\n", t2$step1_pscore_p, t2$exists))
cat("     verdict:", t2$verdict, "\n")
cat("     steps 2-4 run:", !is.null(t2$breakpoint), "\n")

cat("  -- data WITHOUT any reach effect (flat) --\n")
t3 <- threshold_procedure(make_panel(80, log(3e5), 0.0, 23), n_perm=200)
cat(sprintf("     step1 pscore p=%.4g  exists=%s\n", t3$step1_pscore_p, t3$exists))
cat("     verdict:", t3$verdict, "\n")
