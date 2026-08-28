# Threshold derivation for the 5.2a gate.
#
# Grid of donor-quality regimes. For each replicate: held-out pool accuracy,
# and whether the estimator's 95% interval covered the truth / called a null
# significant. The threshold is set where coverage reaches nominal. Derived by
# simulation rather than judgement so it cannot become a number tuned until the
# sample looks right.
source("/tmp/R/simulate.R"); source("/tmp/R/estimate.R"); source("/tmp/R/gate.R")

REGIMES <- list(
  list(rho=0.95, sd=1.5), list(rho=0.90, sd=2.0), list(rho=0.80, sd=2.5),
  list(rho=0.70, sd=3.0), list(rho=0.60, sd=3.5), list(rho=0.50, sd=4.0),
  list(rho=0.40, sd=5.0), list(rho=0.25, sd=6.0)
)
REPS <- 10
rows <- list(); k <- 0
for (g in seq_along(REGIMES)) {
  r <- REGIMES[[g]]
  for (i in seq_len(REPS)) {
    eff <- if (i %% 2 == 1) 0 else 0.08
    d <- simulate_event(seed = 2000 + g*100 + i, effect = eff,
                        donor_rho = r$rho, noise_sd = r$sd)
    a <- tryCatch(pool_adequacy(d$y, d$donors, d$pre, niter = 400,
                                seed = 2000 + g*100 + i),
                  error = function(e) list(oos_r2 = NA_real_))
    e <- tryCatch(estimate_event(d$y, d$donors, d$pre, d$post, niter = 400,
                                 seed = 2000 + g*100 + i),
                  error = function(e) NULL)
    if (is.null(e) || is.na(a$oos_r2)) next
    k <- k + 1
    rows[[k]] <- data.frame(
      regime = g, rho = r$rho, sd = r$sd, effect = eff,
      oos_r2 = a$oos_r2,
      covered = d$true_effect_abs >= e$abs_lo && d$true_effect_abs <= e$abs_hi,
      called_pos = e$p_positive > 0.975
    )
  }
  cat("regime", g, "done\n", file = "/tmp/grid_progress.txt", append = TRUE)
}
df <- do.call(rbind, rows)
saveRDS(df, "/tmp/grid.rds")
write.csv(df, "/tmp/grid.csv", row.names = FALSE)
cat("GRID DONE rows:", nrow(df), "\n")
