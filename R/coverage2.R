source("/tmp/R/simulate.R"); source("/tmp/R/estimate.R")
run <- function(rho, noise, N=16, label="") {
  cov <- logical(0); pos <- logical(0); effs <- rep(c(0,0,0.05,0.10), length.out=N)
  for (i in seq_len(N)) {
    d <- simulate_event(seed=900+i, effect=effs[i], donor_rho=rho, noise_sd=noise)
    r <- estimate_event(d$y, d$donors, d$pre, d$post, niter=800, seed=900+i)
    cov <- c(cov, d$true_effect_abs >= r$abs_lo && d$true_effect_abs <= r$abs_hi)
    pos <- c(pos, r$p_positive > 0.975)
  }
  cat(sprintf("  %-28s coverage %3.0f%%   nulls positive %3.0f%%\n",
              label, 100*mean(cov), 100*mean(pos[effs==0])))
}
cat("\n=== does donor quality explain the under-coverage? ===\n")
run(0.95, 1.5, 16, "strong donors, low noise")
run(0.70, 3.0, 16, "as in the main run")
run(0.40, 5.0, 16, "weak donors, high noise")
