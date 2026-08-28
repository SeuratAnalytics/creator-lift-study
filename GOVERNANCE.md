# GOVERNANCE

How this study is run, what has already been decided, and what is not
delegable. Read this before changing anything.

---

## 1. Why this document exists

Almost every substantive error caught in this build was caught the same way:
one agent checked the code against a specification it had not written, and
found the code quietly wider than the rule. The token list, the attribution
clause, the donor-pool-as-whitelist, the request batching, and the missingness
gap were all found that way, and all but one were the code drifting from the
plan rather than the plan being wrong.

That check only works while the plan is harder to change than the code. If one
party owns both, a conflict can be resolved by editing the specification, and
nothing catches it. Everything below follows from keeping that separation.

---

## 2. Roles

**The agent doing the work** may change code freely, provided the code
implements the plan as written. Where code and plan conflict, **the plan wins
and the code changes.**

**The agent may edit both documents.** What requires the founder is not which
section is touched but what the change does. Earlier drafts of this file drew
the line at sections 3.1 through 3.4, which was wrong: those sections contain
both the universe definition, which determines what the study measures, and
matters like whether a log is published, which do not.

**The founder is required for exactly two things:**

1. A change that alters **which events enter the sample** or **what the study
   claims**. The universe, the exclusion rules, the floors in 3.4, the
   estimator, the pooling structure, the threshold procedure, the failure
   conditions in section 9.
2. Registration.

Everything else the agent decides and applies: implementation, logging, what
gets published, file layout, tooling, and any specification wording that
leaves the sample unchanged.

**When a decision is needed and no rule covers it, do not stop.** Choose the
most conservative option that is mechanical and reproducible, implement it,
record it in `PROPOSED-AMENDMENTS.md` as `PROVISIONAL` with the alternatives
considered, and continue. Nothing before registration is irreversible, so a
provisional choice costs a reversal at worst while stopping costs a round trip
every time. Conservative means the option that excludes more, claims less, and
requires less judgment to apply.

The founder reviews all `PROVISIONAL` entries in one pass before registration.
That review is the checkpoint; the individual decisions are not.

**Escalate immediately only when** the work cannot proceed at all without an
answer, or when a provisional choice would itself be irreversible. Otherwise
accumulate the questions and raise them together.

For a change that does require the founder, append to
`PROPOSED-AMENDMENTS.md` in this form:

    ## <short title>
    Current text:   <quote the passage>
    Problem:        <what is wrong, with evidence>
    Proposed text:  <the replacement>
    Effect:         <what this does to the sample, quantified where possible>
    Status:         PROPOSED

The founder rules on these in batches. The agent makes the edit once ruled.

**Only the founder registers.** Registration is a signature committing to
publish under the failure conditions in plan section 9. It is not delegable.

---

## 3. Hard gates

Two things must not happen without explicit founder instruction:

1. **No Trends outcome retrieval before registration.** Everything the
   pre-registration is worth rests on the specification being fixed before the
   outcomes are seen.
2. **No registration.** Founder only.

Everything else runs unattended: reconnaissance, roster construction, the
event build, code changes, smoke tests, and the pre-freeze checklist.

**The order is fixed:** reconnaissance over the channel set → freeze the
sponsor roster → capture and freeze the channel snapshot → register → retrieve
Trends.

Reconnaissance before registration is legitimate and is not peeking. Sponsor
identity is independent of the search data this study measures. A
pre-registration constrains what may be learned from **outcomes** before
freezing; the sampling frame may be studied as closely as you like.

---

## 4. Decision log

Settled. Do not relitigate without new evidence. Each entry states the reason,
because the reason is what tells you whether new evidence actually bears on it.

### Retrieval

| Decision | Reason |
|---|---|
| Endpoint is `keywords_data/google_trends`, never `dataforseo_trends` | The latter is a proprietary clickstream index. No reader could verify it against public Google Trends, which voids the reproducibility claim the study rests on. Verified in code at startup, structurally and behaviorally. |
| Standard queue, not live mode | Four times cheaper; latency is irrelevant to a batch job. |
| Raw REST, not an SDK | The retrieval code is published so a stranger can re-run it. A library sits between the code and the wire and its defaults can change between versions. |
| One keyword per request, outcome **and** donor | Trends normalizes 0-100 across keywords within a request. Batching let the largest brand in a batch decide whether the others cleared the volume floor: two brands were excluded in run 1 and both were artifacts. Donors are included for a different reason: a donor compressed into a 0-2 integer range gives a degraded correlation estimate. |
| No window stitching anywhere | 104-day requests return daily granularity; the widest sensitivity spec is 118 days. The Eichenauer procedure never fires. Retained in the plan only as the pre-committed method if a future spec exceeds the range. |
| Cross-pull separation of one hour | Probed: an identical request posted three times differed on 77% of days, mean absolute difference about 2 index points. No caching layer collapses repeated pulls. The probe is re-run at the start of the full retrieval and a null result halts it. |
| CV bound stays at 15%, not tightened toward the observed 1% | The bound exists to catch thin series, whose dispersion is far higher. Tightening it against series drawn from the study sample would mean choosing an exclusion threshold after seeing which brands it removes. Any revision must come from series outside the sample, before registration. |
| Persist raw JSON before parsing | A parsing bug must never cost a re-pull. |
| Deterministic, byte-identical payloads across repeated pulls | Otherwise the cross-pull variance measures our own batching rather than Google's sampling. |

### Sample definition

| Decision | Reason |
|---|---|
| Universe is 150 channels **per category**, 900 total | A merged top-500 would let YouTube's subscriber distribution set sample composition, loading toward Gaming and Lifestyle, which reconnaissance found produce zero attributable events. 150 rather than 500 because the event build's two quota ceilings collide at ~95 channels/day. |
| Reconnaissance may run over a **wider** frame than the universe | The sponsor roster is a lookup table, not a sample. Building it from more channels improves attribution without changing what is studied, and recon costs ~5 units/channel against the event build's ~105. |
| Missingness bound of 10% added to 3.3.5 | Trends returns nothing, not zero, for a term below its reporting threshold. A series missing five-sixths of its window passed the zero-fraction floor cleanly. Missingness is itself the volume signal. |
| Entity-resolution clause withdrawn from 3.3.3 | The explore endpoint returns no entity, topic, or machine-id metadata. A criterion checkable only by hand in a web UI is not reproducible. The common-word screen is mechanical, and the 3.3.5 floors do empirically what the entity test would have done. |
| Disclosure token list is exactly the plan's six | Code shipped eleven. The extras included a bare "thanks to", which fires on "thanks to everyone for watching". The sixth entry is a template with a placeholder and is implemented as a bounded regex requiring the phrase to close with "for sponsoring". A test pins the list. |
| Signal 3 requires attribution | Plan 3.2 says "attributable to a single identifiable brand". Dropping that clause made S3 fire on 56% of videos and reduced it to "has any outbound link". |
| The sponsor roster is **not** an eligibility whitelist | It was seeded from donor pools written to supply competitor series for a counterfactual. Nothing in that criterion makes it an inventory of who buys creator advertising, and it overlapped real sponsor rosters heavily in Technology and Finance and not at all in Gaming and Lifestyle. Plan 3.1 admits every signalled video. |
| Attribution is two-tier | A roster hit wins even amid unmapped domains, because creator descriptions carry merch, jobs, and affiliate links alongside the sponsor; requiring one clean domain discards exactly the largest channels. Failing that, a single unmapped domain attributes with the term derived from its label. |
| Shorteners and affiliate infrastructure are a **separate** frozen list | They fail differently from social links: a social link is not a sponsor, a shortener conceals one. Under tier-2 attribution `geni.us` would enter the sample as the brand "geni". They also dominate the cross-channel frequency ranking that otherwise discriminates sponsors from creator merch. |
| Channel category is not brand category | Channel category sets universe membership; brand category drives donor pools and the 4.4 covariate. A Technology creator may sponsor a Food brand. Named distinctly in schema and code; never joined. |
| Concentration is reported, not capped | Capping events per brand would be sample manipulation. Reconnaissance found a majority of resolved events on one sponsor, which gives a brand random intercept little to estimate from. It belongs in the published tables, not in an exclusion rule. |

### Stated approximations

Both are on the record in the plan rather than left to be found later.

| Approximation | Status |
|---|---|
| Dose is cumulative views plus a video-age covariate, not window views | No public source returns historical view counts. The 30-day band holds age within a narrow range. The bias attenuates the dose-response slope **toward zero**, so it works against the hypotheses rather than for them; a threshold found under it is more likely real, while a null is genuinely ambiguous. |
| Subscriber count is at snapshot capture, not at upload | No public source returns historical subscriber counts. Channels that grew sharply within the interval are recorded above their upload-time value. Not correctable from public data. |

---

## 5. Open items

**Founder owns:**
- Confirm Social Blade publishes rankings for all six categories. If it does
  not, plan 3.1 points at a source that cannot produce the sample it defines,
  and either the category list or the source changes before registration.
- Purchase Social Blade API access; supply endpoint, exact query parameters,
  and response shape. Parameters are published with the snapshot.
- Fix the first outcome pull date, which fixes the 30-day upload band.
- Create the public remote and confirm the anchor commit is pushed before
  registering.
- Rule on `PROPOSED-AMENDMENTS.md`.
- Register.

**Agent owns:**
- **Version control, immediately.** `git init`, commit the current state, and
  keep committing as work proceeds. The repository is pushed to a public
  remote before registration, and the commit hash at freezing is recorded in
  the registration alongside the three file digests, per plan section 10.
  Hashes fix three files at one instant; the commit anchors the whole
  repository, including the code, to the registry's third-party timestamp.
  History is not rewritten after the anchor commit.
- `src/snapshot.py`: load the CSV, compute SHA-256, compare against recorded
  constants, refuse to run on mismatch. Extend to the plan and mapping files;
  all three are hashed into the registration and all three are equally
  editable after the fact.
- Reconnaissance pass once the snapshot exists.
- Sponsor roster construction from the reconnaissance output, flagged for
  founder review before freezing.
- Event build, and the count against the plan 3.4 floors.
- The pre-freeze checklist in donor mapping section 10.

**Known unresolved risk:** distinct brands is the binding constraint in plan
3.4, not event count. Events extrapolate with channel count; distinct brands
saturates, and reconnaissance on seven channels found five. If the event build
comes in under 20 distinct brands, that is a design problem to solve before
registration, by widening the frame or the band, not after.

---

## 5a. Silent failures

Three defects in this build each produced plausible output while doing the
wrong thing, and none was visible from a passing run:

- A step-1 threshold test returned a missing value, which the procedure read
  as "no threshold". A false negative in the test section 7 exists to run.
- A quota ledger keyed its day to the wrong timezone and reported thousands
  of units of headroom that did not exist, so every plan built on it was
  wrong before it started.
- A screen accepted an argument that no caller passed. It appeared wired and
  ran in a weaker form, and the event counts computed under it were reported
  as though it were active.

They share a shape: **the failure mode is a plausible result, not an error.**
Nothing raises, nothing looks wrong, and the number is simply not measuring
what it claims. Ordinary testing does not find these, because the code under
test does exactly what it was written to do.

Two practices follow, and they apply to anything that gates, filters,
excludes, or meters:

**Validate against a known answer.** Where the correct output can be
constructed in advance, construct it. A test that a threshold procedure finds
a breakpoint in data containing one and finds none in data without is worth
more than any number of runs against real data, where no answer is available
to check against.

**Assert the mechanism fires, not merely that the code runs.** A screen needs
a case that only it can catch. The channel-owned screen's snapshot-wide match
was inert and undetected because the narrower uploader-scoped rule happened to
catch the one case present. A test built on a case the narrow rule cannot
catch would have failed immediately.

Where a defect of this class is found, record it here rather than only in the
commit, so the pattern accumulates where it will be read.

## 6. Work queue and reporting

**Work the queue in order. Do not stop at the end of an item.** When one is
blocked or done, take the next. Only surface when the whole queue is blocked
or a milestone below is reached.

Almost everything here needs no retrieved data. The plan specifies the
estimation and pooling layers completely, and they can be built and tested
against synthetic series long before any outcome exists. Being blocked on
`channels.csv` blocks reconnaissance, not the study.

1. **Frame research.** Section 3.1 names a source that cannot produce four of
   its six categories. Research what per-niche US channel ranking sources
   exist; prototype the free route through `channels.list` `topicDetails`,
   which returns Wikipedia topic URLs including Health, Physical fitness,
   Food and Finance; establish whether any of them supports enumeration
   rather than only lookup. Bring a recommendation with costs. The decision
   is the founder's, the research and prototype are not.
2. **Per-event estimation.** The CausalImpact runner to plan 5.3, persisting
   full posterior draws rather than point estimates. Testable now against
   synthetic series with known injected effects, which is a better test than
   real data because the right answer is known.
3. **The falsification battery**, plan 8.2. Placebo in time, placebo in
   units, and the full-sample distributions both produce. Include the
   interpretation rule that halts the study if placebos are not centered near
   zero.
4. **Detection floor**, plan 5.5. Computed before each read from the fitted
   pre-period model and the forecast counterfactual, by injecting synthetic
   effects and finding the smallest recovered with 80% probability. Published
   beside every estimate, null or not.
5. **Pooling**, plan 6.1 and 6.2. `brms` multilevel meta-regression with
   crossed brand and creator effects; `metafor::rma.mv` with REML and
   cluster-robust errors as the confirmatory model. Validate on simulated
   data where the true pooled effect and heterogeneity are known.
6. **Threshold procedure**, plan 7, in the order the plan fixes: existence
   test, then location, then permutation, then holdout. Validate that it
   finds a threshold in simulated data containing one and does not find one
   in data without.
7. **Reconnaissance and roster construction**, once the frame is settled.
8. The pre-freeze checklist in donor mapping section 10.

**Reporting cadence.** Write findings to dated files and keep `STATUS.md`
current as you go. Report to the founder at these points only:

- The queue is fully blocked.
- A decision is required that meets the section 2 bar and no conservative
  provisional exists.
- A milestone: frame recommendation ready, estimation and pooling validated
  on simulated data, reconnaissance complete, event count known against the
  3.4 floors.
- Something is discovered that invalidates work already done.

A completed queue item is not by itself a reason to report. Several items
finishing together warrant one report, not several.

## 7. Working files

| File | Owner | Status |
|---|---|---|
| `pre-analysis-plan-v1.md` | founder | v1.4, not registered |
| `donor-term-mapping-v1.md` | founder | v1.3, not frozen |
| `PROPOSED-AMENDMENTS.md` | agent appends, founder rules | |
| `STATUS.md` | agent | running state: done, open, blocking |
| `channels.csv` | founder captures, agent verifies | not yet captured |
| `src/`, `tests/` | agent | full suite must pass before any run |
| `src/snapshot.py`, `channels.csv` | agent verifies, founder captures | hash-enforced |
| `cowork-handoff-brief.md` | superseded | stub only; not binding |
| `data/raw/` | agent | published artifact; do not prune |

Findings go to dated files in the folder. Do not route them through the
founder unless blocked.

---

Nothing registered. No Trends retrieval. No event dataset built.
