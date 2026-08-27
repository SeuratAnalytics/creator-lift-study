# YouTube probe findings, run 2 — 27 Aug 2026

`tests/test_sponsorship.py`: **20/20 pass**, including the token-list pin, the
bounded `thanks to [brand] for sponsoring` pattern, blocklist/map disjointness,
and one-domain-one-brand.

Re-run on the **same seven channels, same band, same 160 cached videos**. The
per-channel cache meant zero additional quota, so this is the same corpus
re-scored under the corrected rules rather than a fresh retrieval. Ledger
unchanged at 843 units / 8 search calls.

---

## The four numbers

| | run 1 | run 2 | |
|---|---|---|---|
| S3 fire rate | 89/160 (55.6%) | **43/160 (26.9%)** | fell, as predicted |
| qualifying | 34/160 (21.2%) | **20/160 (12.5%)** | fell, as predicted |
| brands resolved | 6 | **12** | doubled, as predicted |
| distinct brands | 5 | **5** | **did not move** |

S2 also fell, 28 -> 24, which is the token fix landing.

Both fixes worked exactly as you called them. S3 is no longer "has any
outbound link", and every mechanically-missed brand I reported now resolves —
Proton VPN via `proton.me`, DeleteMe via `joindeleteme.com`, Private Internet
Access via `piavpn.com`. The map is doing its job.

**The one that matters did not move, and the reason is not the map.**

---

## Why distinct brands is stuck at 5

**Concentration.** The 12 resolved events are not spread across 12 sponsors:

     7  Private Internet Access
     2  SoFi
     1  Surfshark
     1  Rocket Money
     1  Incogni

Seven of twelve are one brand on one channel. Adding channels adds events far
faster than it adds brands.

**Three of six categories produced zero attributable events.**

    Technology     7 resolved / 42 videos
    Finance        5 resolved / 35 videos
    Gaming         0 resolved / 62 videos
    Lifestyle      0 resolved / 16 videos
    Food           0 resolved /  5 videos

Gaming is the sharp case: 62 videos, nothing. Ludwig's sponsors are indie game
promos and streaming tools — `offbrand.games`, `rivals2.gg`, `aethermancer.gg`,
`frogtime.gg`, `stretchmancer.gg`, `streamelements.com`, `tts.monster`. The
Gaming tier A pool is mobile RPGs and peripherals: Raid Shadow Legends, Rise of
Kingdoms, Secretlab, Razer, Elgato. The pool is a plausible list of gaming
brands; it is not a list of what gaming creators are actually paid to promote.

**68 distinct unmapped domains fired across the corpus.** The most frequent:

     27  lmg.gg              (creator-owned)
     26  dbrand.com          <- major tech-creator sponsor, not in the pool
     23  linustechtips.com   (creator-owned)
     23  lttstore.com        (creator-owned)
     23  affilimate.com      (affiliate infrastructure)
     13  webull.com          <- finance advertiser, not in the pool

## The structural question this raises

`brand_domains.py` is built from the tier A pools, and `detect()` now uses it
to decide whether a treated brand is identifiable. That makes **the donor pool
an eligibility whitelist for treated brands.**

The tier A pools were written for a different job. Donor mapping section 3
defines them as competitor series used to build a counterfactual — chosen for
being correlated with a brand's demand while not responding to its campaign.
Nothing in that selection criterion makes them an inventory of who buys creator
advertising.

Plan 3.1 defines candidate events as **every** video from the channel set in
the band carrying a sponsorship signal. It does not restrict treated brands to
the donor pool. The only brand-identity exclusion is 3.3.3, which is a
different test: common English word, or no Trends topic entity.

So the current implementation samples a narrower universe than plan 3.1
describes, and it does so unevenly by category — Technology and Finance pools
happen to overlap real sponsor rosters, Gaming and Lifestyle pools do not. A
dbrand campaign is a real creator campaign with real reach and it is invisible
to the study, not because it fails any registered rule but because dbrand was
never a candidate donor.

**Not changed.** Whether treated-brand eligibility should be pool-bounded is a
sample-definition question under plan 3.1/3.3, which is [LOCK].

Two directions, both amendments:

1. **Keep it pool-bounded** and say so in 3.1 — the study measures lift for a
   named, frozen roster of 100 brands. Honest and defensible, but it is a
   different and smaller claim than the one currently drafted, and Gaming and
   Lifestyle may not clear their share of the floor.
2. **Widen attribution beyond the donor pool** — attribute any single
   identifiable sponsor domain, and resolve the brand term through 3.3.3 as
   the plan already provides. This restores the 3.1 universe. It needs a
   brand-term resolution route that does not depend on the pool, and Q5 from
   the Trends smoke test is still open on exactly that point: the explore
   endpoint returns no entity metadata, so 3.3.3's entity test has no
   implementation yet either.

## Against plan 3.4

Events extrapolate fine: ~12 resolved per 6 channels per 30-day band scales to
roughly 1,000 for a 500-channel universe, well past the floor of 40. I had this
in the run-1 write-up as reachable and it still is.

**Distinct brands does not extrapolate.** It saturates. It is bounded above by
the 100 brands in the map, and in practice by how many pool brands actually buy
creator advertising in the band — which this probe puts at 5 for 6 channels,
with 58% of events on a single brand. The floor of 20 is the binding
constraint, exactly as you said, and it is a question about pool composition
rather than about sample size.

Worth noting for section 6: heavy per-brand concentration also stresses the
crossed random-effects structure. Seven events on one brand and one event each
on three others gives the brand random intercept very little to estimate from.

## Housekeeping

- `sponsorship.py`, `brand_domains.py` and `test_sponsorship.py` again arrived
  at the repo root and were moved into `src/` and `tests/`. The stale copies
  in those directories were overwritten by the move.
- `probe_yt.py` gained the two brand metrics you asked for. I also removed an
  extrapolation line of my own that multiplied distinct brands by channel
  count; it implied 417 brands, which is not how that quantity behaves.
- `pre-analysis-plan-v1.md` still carries `**Version:** 1.0` in its header.
  The donor mapping is correctly at 1.2. The plan file is the one that gets
  hashed into the OSF registration.

Nothing registered. No Trends retrieval. No event dataset built.
