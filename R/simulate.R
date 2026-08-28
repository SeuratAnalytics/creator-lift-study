# Synthetic series with known injected effects, for validating the estimation
# and pooling layers before any outcome data exists.
#
# Simulated data is a better test than real data here because the right answer
# is known. A runner that recovers an injected 8% lift and reports nothing on a
# null series has been shown to work; one that agrees with real data has only
# been shown to agree.

set.seed_study <- function(s) set.seed(s)

# One brand's daily search index plus its donor pool.
#
# Structure mirrors what plan 5.2 assumes donors provide: a shared category
# level that moves both brand and donors, weekly seasonality, and independent
# noise. Donors correlate with the brand through the shared component only, and
# by construction do NOT respond to the intervention -- which is the assumption
# CausalImpact leans on hardest and the one the placebo battery tests.
simulate_event <- function(pre_days = 90, post_days = 14, n_donors = 5,
                           effect = 0.08, donor_rho = 0.7, noise_sd = 3,
                           level = 50, seed = NULL) {
  if (!is.null(seed)) set.seed(seed)
  n <- pre_days + post_days
  # shared category demand: random walk, the thing donors are for
  shared <- cumsum(rnorm(n, 0, 1.2))
  weekly <- 4 * sin(2 * pi * (seq_len(n)) / 7)

  donors <- sapply(seq_len(n_donors), function(i) {
    level + shared * donor_rho + weekly * runif(1, 0.5, 1.2) +
      rnorm(n, 0, noise_sd)
  })
  colnames(donors) <- paste0("donor", seq_len(n_donors))

  y <- level + shared + weekly + rnorm(n, 0, noise_sd)
  # multiplicative lift applied only inside the outcome window
  idx <- (pre_days + 1):n
  true_abs <- sum(y[idx] * effect)
  y[idx] <- y[idx] * (1 + effect)

  list(y = y, donors = donors, pre = c(1, pre_days),
       post = c(pre_days + 1, n),
       true_effect_rel = effect, true_effect_abs = true_abs)
}

# A panel of events with a known dose-response, for the pooling and threshold
# layers. Effect rises with log reach above a threshold and is flat below it.
simulate_panel <- function(n_events = 60, threshold_log_views = log(3e5),
                           slope = 0.05, base = 0.0, seed = 42) {
  set.seed(seed)
  lv <- runif(n_events, log(1e4), log(5e6))
  eff <- base + ifelse(lv > threshold_log_views,
                       slope * (lv - threshold_log_views), 0)
  data.frame(
    event = seq_len(n_events),
    brand = paste0("brand", sample(seq_len(max(2, n_events %/% 2)), n_events, TRUE)),
    creator = paste0("creator", sample(seq_len(max(2, n_events %/% 3)), n_events, TRUE)),
    log_views = lv,
    video_age_days = runif(n_events, 90, 120),
    true_effect = eff
  )
}
