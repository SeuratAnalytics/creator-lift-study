# Smoke test findings, run 2 — 27 Aug 2026

Plan v1.1. 25 standard-queue tasks, one keyword per request.
Opening $0.9865 -> closing $0.9190, spent **$0.0675**.
Raw JSON in `data/raw/`, task ids in `data/smoke_state_run2.json`.
Entry point is now `smoke_runner.py`; `smoke.py` removed.

---

## Q1. Endpoint verification — PASS

`se=google_trends`, probe "christmas tree" peaked month 12. Real Google
Trends, not the proprietary index.

## Q2. Volume floor — RE-RUN CLEAN. **17/17 pass. Both prior exclusions were artifacts.**

| | run 1 (batched) | run 2 (one keyword) |
|---|---|---|
| gamer supps | 81.4% zeros, EXCLUDED | 0.0% zeros, pass |
| legion athletics | 100% zeros, EXCLUDED | 0.0% zeros, pass |
| survivors | 15/17 | **17/17** |

Amendment 1 was correct and the effect is not marginal. Batched against
Chime, two brands were driven to a 100% and an 81% zero rate; pulled singly,
neither has a single zero day. Had run 1's table been trusted, two events
would have been excluded from the study for having been in the wrong request.

`max` is now 100 for every series by construction — each is normalized
against itself — so it carries no volume signal and should not be read as
one. `uniq` (count of distinct values) replaces it as the coarseness measure.

## Q4 precondition. Cache probe — **PASS, the protocol measures something real**

Identical request, three separate submissions (floor pull, probe A, probe B).

- A vs B differ on **80 of 104 days (76.9%)**, mean absolute difference
  **1.93 index points**.
- The third submission corroborates: differs from A on 80 days.

No caching layer is collapsing repeated pulls. Plan 4.2's five-pull protocol
is measuring Google's sampling, not returning the same bytes five times, so
the CV in 3.3.5 is a real quantity. **The cache-separation interval marked
LOCK in v1.1 does not need to exceed a 24h TTL** on this evidence.

**Three-pull CV, computed with the plan's own `_pointwise` arithmetic:**

    mean CV  1.17%      max CV  6.70%      bound  15.00%

The 15% bound is not disqualifying — it is roughly 13x above observed mean
dispersion. Caveat: three pulls on one high-volume keyword. A thin series
will disperse far more, which is what the bound is there to catch, so this
does not show the bound is vacuous — only that it does not fire on a healthy
series.

## Q5. Entity resolution — **NOT ANSWERABLE FROM THIS ENDPOINT**

All five ambiguous names returned full, dense, zero-free 104-day series:

    term        pts   zero%  uniq
    public      104    0.0%    43
    article     104    0.0%    53
    future      104    0.0%    36
    purple      104    0.0%    34
    stash       104    0.0%    30

That is what a common English word looks like, and it is consistent with the
mapping section 9 concern. But it does not answer the question asked.

`keywords_data/google_trends/explore` returns **no entity or topic metadata
whatsoever** — the response echoes the raw string and nothing else. I checked
the full response body for entity, topic, mid, and /m/ keys; none are
present. The `check_url` it returns queries the raw string (`q=public`), not
an entity.

Plan 3.3.3 requires that "Google Trends must return a brand-specific topic
entity rather than only a raw search term." **No pull against this endpoint
can establish that**, for treated brands or donors. Closing Q5 needs either a
different DataForSEO endpoint that exposes topic suggestions, or manual
confirmation in the Trends UI. Check URLs for manual review are in the run
output. This is a gap in the retrieval route, not in the mapping.

## Q3. Finance pool viability — still blocked on the YouTube event build.

---

## New finding, needs a decision before registration

**Plan 3.3.5 does not exclude on missing data, and one probe brand exploits
that.**

`legion athletics` returned **18 of 104 days**, scattered rather than
truncated — first present day 2026-02-04, largest internal gap 22 days,
82.7% of the window absent. It passes the zero-fraction floor with 0.0%
zeros, because the zero fraction is computed over days that came back. Days
that never came back are not zeros and are not counted.

So a series missing five-sixths of its window enters the study clean. It
would then be fed to CausalImpact as a 90-day pre-period containing perhaps
fifteen observations.

The missingness is itself the volume signal — Trends returns nothing for a
term below its reporting threshold on a given day — so this brand is
plausibly one the floor was meant to catch, arriving in the shape the rule
does not look at.

`trends.SeriesQuality` already computes `missing_fraction`. It is not one of
the two criteria in `usable`, which checks only the CV and zero bounds. Cheap
to wire in, but 3.3.5 is [LOCK] and enumerates its exclusions, so adding a
missingness bound is a plan amendment and needs sign-off. **Not implemented.**

Suggested shape if you want it: exclude where `missing_fraction` exceeds some
bound on the pre-period, evaluated pre-outcome like the rest of 3.3.5.

---

## Code changes this run

- `config.py` was dropped at the repo root, where it was inert — everything
  imports `src.config`. Copied into `src/`. Only delta vs the old file is the
  `MAX_KEYWORDS_PER_OUTCOME_REQUEST` block.
- **`trends.retrieve_series` had no keyword guard.** The amendment 1 cap was
  described as enforced there but nothing checked it. Added the raise. It does
  not affect this run (the runner builds requests directly) but it is the only
  thing standing between the full retrieval and a repeat of run 1's confound.
- `smoke_runner.py` absorbed the three ported behaviors and Q5, and enforces
  the cache-probe ordering in code: `post-cache-b` refuses to run until A is
  collected, `post-cache-a` refuses while the main submission is outstanding.
- `smoke.py` removed. One entry point.

## Still open

- Donor terms are not covered by amendment 1 (the constant is scoped to
  outcome requests). Correlation is scale-invariant, as the config comment
  says, so donor batching does not bias selection — but a donor crushed to a
  0-2 integer range loses the resolution that correlation needs. Worth a
  decision before the full run.
- One keyword per request multiplies outcome request count by up to 5x
  against the brief's 500-1,000 estimate. Re-sizing the full-run budget.
- Credentials still live in `env-template.txt`, which `.gitignore` does not
  cover.
