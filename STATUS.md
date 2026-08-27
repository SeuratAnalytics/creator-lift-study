# STATUS

Running state. Agent-owned per GOVERNANCE §6.
Last updated: 2026-08-27.

---

## Blocking

**Queue item 1 needs a founder decision; items 2-6 do not and continue.**
See `frame-research-2026-08-27.md`. Reconnaissance is ready and waits only
on `channels.csv`, which is founder-owned.

### Resolved: the 3.3.3 word list

`data/frozen/common_words_5000.txt` arrived (at the repo root; moved into
`data/frozen/`). Verified on receipt: 5,000 non-empty lines, all lowercase, no
whitespace inside terms, no duplicates, LF endings, sha256
`6d0652ca22d84a8b9a1c54f77b28edbb5ea6c330cfa46272e01d4ab4d6133b11`. All eight
roster terms plan 3.3.3 names — public, article, future, purple, square, ridge,
element, factor — are present. Provenance in `data/frozen/RETRIEVED.json`,
file added to the frozen-artifact hash set. The 3.3.3 screen now runs.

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

- Trends smoke test, two runs. Endpoint verified. Volume floor one-keyword-per-
  request: 17/17 clear. Cache probe passed; three-pull CV 1.17% against a 15%
  bound. $0.0675 spent, balance $0.9190.
- YouTube probe, two runs, 7 channels, 160 videos. Paid-promotion filter
  accepted and functional for API-key requests. 843 of 10,000 units, 8 of 100
  search calls.
- **Version control established.** `git init`, anchor-eligible history begun.
  Credentials verified absent from every staged blob before the first commit;
  `.env` and `env-template.txt` are gitignored and keep their real values on
  disk. `env-example.txt` is the tracked placeholder and `setup.sh` now points
  at it, so a fresh clone no longer fails without explanation.
- **Section 10 split implemented.** 60 Trends responses committed, including
  every repeated pull rather than the pointwise mean. 51 YouTube responses
  untracked and digested into `data/response_manifest.json` by `src/manifest.py`.
  **Those 51 files now exist only on this machine until the OSF attachment is
  made. Do not prune `data/raw/youtube/`.**
- `src/snapshot.py`: schema, assignment-rule recomputation, capture-date and
  channel_id checks, the 3.1 shortfall bands, SHA-256 freeze and verification.
- `src/events.py`: candidate construction per 3.2 and the pre-outcome
  exclusions 3.3.1, 3.3.2, 3.3.2a, 3.3.3, 3.3.4, with the published exclusion
  log and the 3.4 concentration summary.
- **61 tests passing**: 22 sponsorship, 15 snapshot, 15 events, 9 retrieval.

## Finding: multi-sponsor videos are not visible in the exclusion log

Since S3 requires attribution, a video naming two roster sponsors fails S3.
With only a disclosure token it carries one signal, so it never becomes a
candidate under 3.2 and never reaches 3.3. Exclusion 3.3.1 can therefore only
fire where the paid flag and a token together supply two signals without S3.

Both behaviours are correct as specified — 3.2 is candidacy, 3.3 is exclusion,
and a non-candidate is not an excluded event. The consequence is one of
observability rather than correctness: the exclusion log is a published
artifact, and a reader cannot see from it how many videos named more than one
sponsor, because most were filtered a stage earlier and silently.

Sections 3.2 and 3.3 are founder-owned, so nothing has been changed. If it is
worth closing, the cheap fix is to log 3.2 non-candidates that carried any
signal at all, alongside the exclusion log rather than inside it.

## Blocked on the word list

`src/events.py` implements the 3.3.3 screen but refuses to run without the
frozen top-5,000 English words list the plan says is published with it. That
file does not exist yet, and choosing its source sets an exclusion, which is
sample definition and therefore the founder's. `load_word_list` raises rather
than improvising, since running the screen against whichever list came to hand
would let the exclusion depend on that choice.

## Queue (GOVERNANCE §6)

1. **Frame research — DONE, decision pending.** Confirmed Social Blade ranks by
   YouTube's 15-category taxonomy, which has no Food, Lifestyle, Fitness or
   Finance. Prototyped `topicDetails`: 1 unit per 50 channels, classifies
   Technology/Food/Fitness/Gaming cleanly, returns nothing usable for Finance
   or Lifestyle, and is lookup rather than enumeration so it cannot build a
   frame. Recommended a two-stage route, ChannelCrawler for enumeration plus
   `topicDetails` for published per-channel verification, ~$59-99 for one
   month plus 18 quota units.
2. **Per-event estimation** — next.
3. Falsification battery. 4. Detection floor. 5. Pooling. 6. Threshold.
7. Reconnaissance and roster — blocked on the frame decision and `channels.csv`.
8. Pre-freeze checklist.

**Environment finding affecting items 2, 5, 6.** The plan names CausalImpact,
`brms` and `metafor::rma.mv`, all R. R is absent from the device VM and cannot
be installed there (no root). It is installable in the cloud container. Either
the R layers run somewhere other than where the repo lives, or the named
implementations change, which is founder sign-off. Not blocking item 2's
runner, which can be written and tested against synthetic series.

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
