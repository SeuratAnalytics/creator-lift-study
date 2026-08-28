# Focused replication around the candidate threshold. The value becomes a
# registered parameter, so it should not rest on fourteen replicates.
source("/tmp/R/simulate.R"); source("/tmp/R/estimate.R"); source("/tmp/R/gate.R")
REGIMES <- list(list(rho=0.85,sd=2.2), list(rho=0.88,sd=2.0), list(rho=0.92,sd=1.8),
                list(rho=0.95,sd=1.6), list(rho=0.97,sd=1.3), list(rho=0.78,sd=2.6))
REPS <- 12
rows <- list(); k <- 0
for (g in seq_along(REGIMES)) {
  r <- REGIMES[[g]]
  for (i in seq_len(REPS)) {
    eff <- if (i %% 2 == 1) 0 else 0.08
    d <- simulate_event(seed=7000+g*100+i, effect=eff, donor_rho=r$rho, noise_sd=r$sd)
    a <- tryCatch(pool_adequacy(d$y,d$donors,d$pre,niter=400,seed=7000+g*100+i),
                  error=function(e) list(oos_r2=NA_real_))
    e <- tryCatch(estimate_event(d$y,d$donors,d$pre,d$post,niter=400,seed=7000+g*100+i),
                  error=function(e) NULL)
    if (is.null(e) || is.na(a$oos_r2)) next
    k <- k+1
    rows[[k]] <- data.frame(regime=g+100, rho=r$rho, sd=r$sd, effect=eff,
      oos_r2=a$oos_r2,
      covered=d$true_effect_abs>=e$abs_lo && d$true_effect_abs<=e$abs_hi,
      called_pos=e$p_positive>0.975)
  }
  cat("regime2", g, "done\n", file="/tmp/grid2_progress.txt", append=TRUE)
}
write.csv(do.call(rbind, rows), "/tmp/grid2.csv", row.names=FALSE)
cat("GRID2 DONE\n")
