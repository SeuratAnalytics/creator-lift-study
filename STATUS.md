# STATUS

Running state. Agent-owned per GOVERNANCE §6.
Last updated: 2026-08-27.

---

## Blocking

**Nothing blocking the agent's queue.** Reconnaissance is ready and waits only
on `channels.csv`, which is founder-owned.

### Resolved: the stale handoff brief

`cowork-handoff-brief.md` has been replaced with a superseding stub pointing
at `GOVERNANCE.md`, the plan, the mapping, and this file. The v1 body — which
instructed "do not use `search.list`", described `videos.list` as returning the
paid-promotion indicator, specified window stitching, and sized cost at five
keywords per request — is gone. Verified that nothing load-bearing lived only
there: posterior-draw retention, the placebo battery, `brms`, `metafor::rma.mv`,
`pscore.test` and `clubSandwich` are all in the plan; the uploads-walk
mechanics are in `src/youtube.py`; the DataForSEO decisions are in the
GOVERNANCE decision log with reasons attached.

## New finding: the repo is not under version control

There is no `.git` directory. This is not a nit for this particular study.

- Plan 3.1 says the snapshot "is committed and is not regenerated". There is
  nothing to commit to.
- Plan section 10 publishes the retrieval code, the mapping, the snapshot and
  per-event posteriors so a stranger can re-run the analysis. Without history,
  a reader sees only the final state and cannot check that the specification
  preceded the outcomes — which is the single claim the pre-registration
  exists to support. The OSF timestamp proves when the plan was registered,
  not that the code was not rewritten afterwards.
- The superseded brief is the immediate illustration: its original text now
  exists nowhere. That was a deliberate and defensible call, but it was
  irreversible only because there is no history.
- `record_hashes()` freezes three files at one instant. Version control is
  what makes everything else auditable between instants.

Recommended before registration: `git init`, commit the current state, and
commit each frozen artifact at the moment its hash is recorded, so the
registration hash and a commit refer to the same object. Agent can do this on
instruction; it is not in the GOVERNANCE §5 lists either way.

## Done

- Trends smoke test, two runs. Endpoint verified as real Google Trends.
  Volume floor re-run one-keyword-per-request: 17/17 clear. Cache probe
  passed: three separate submissions of an identical request differ on 77% of
  days, mean absolute difference ~2 index points, three-pull CV 1.17% against
  a 15% bound. $0.0675 spent, balance $0.9190.
- YouTube probe, two runs, 7 channels, 160 videos. Paid-promotion search
  filter **accepted and functional** for API-key requests; 18 flagged videos
  across 6 of 7 channels. Signal 1 is available. 843 of 10,000 units used,
  8 of 100 search calls.
- Post-corrections re-score on the same cached corpus: S3 fire rate 55.6% →
  26.9%, qualifying 21.2% → 12.5%, brand-resolved 6 → 12, distinct brands 5 → 5.
- `src/snapshot.py` and `tests/test_snapshot.py`: schema validation,
  assignment-rule recomputation, capture-date and channel_id checks,
  per-category completeness, SHA-256 freeze and verification.
- **43 tests passing**: 22 sponsorship, 12 snapshot, 9 offline retrieval.
  GOVERNANCE §6 records 26; that line is stale.

## Open, agent-owned, not blocked

- Reconnaissance pass — blocked only on `channels.csv` existing.
- Sponsor roster construction from the recon output, for founder review.
- Affiliate/shortener frozen list, to be built alongside the roster.
- Event build and the count against plan 3.4 floors.
- Pre-freeze checklist, donor mapping section 10.

## Open, founder-owned

Per GOVERNANCE §5: confirm Social Blade covers all six categories, purchase
API access and supply endpoint and parameters, fix the first outcome pull
date, rule on amendments, register.

**One to watch.** `load_snapshot` raises if any category supplies fewer than
150 ranked rows, because plan 3.1 states 150 in each of six. If Social Blade
cannot produce 150 US Finance or Fitness channels, 3.1 is unsatisfiable as
written and needs an amendment before the snapshot is captured, not after.

## Standing risk

Distinct brands, not event count, is the binding constraint in plan 3.4.
Events extrapolate with channel count; distinct brands saturates. Seven
channels produced five, with 7 of 12 resolved events on a single sponsor.

---

Nothing registered. No Trends retrieval. No event dataset built.
