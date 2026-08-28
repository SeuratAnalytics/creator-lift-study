# Pre-Analysis Plan

## Incremental branded-search demand from YouTube creator advertising: a multi-campaign study

**Authors:** Matt Pereira, Laura Simon (Seurat Analytics)
**Version:** 1.23, ready for registration
**Registry:** Open Science Framework (osf.io), public, time-locked
**Status:** NOT YET REGISTERED. No outcome data has been retrieved.

---

## 0. Purpose of this document and why it is public

This plan states, in advance, what we will measure, which campaigns will enter the sample, how each will be estimated, how the estimates will be pooled, and what result would count as a failure. It is registered publicly and time-stamped before any outcome series is retrieved.

The reason is specific. In an observational design the analyst controls the pre-period length, the control series, the outcome window, and the sample. Each of those choices moves the answer. In our own prior work on a single campaign, changing the pre-period from 90 days to 60 days moved the estimate by three percentage points without any other change. A study that fixes those choices after seeing outcomes can produce almost any number and defend each step. Fixing them beforehand, in public, is the only way we know to make the result checkable.

Everything in sections 3 through 9 is binding. Section 12 governs what happens if we depart from it.

**Sections requiring founder sign-off before registration are marked [LOCK].** Once registered, these cannot change without a documented amendment.

---

## 1. Research questions

**Q1.** Across many independently-run YouTube creator advertising campaigns, what is the average incremental effect on branded search demand for the advertised brand?

**Q2.** Does the size of that effect scale with the reach the campaign actually achieved?

**Q3.** Is there a reach level below which the effect is not distinguishable from zero?

Q2 is the primary question. Q1 is reported for benchmarking and is expected to be small and heterogeneous. Q3 is exploratory and is subject to the existence test in section 7.

## 2. Hypotheses

**H1.** The pooled average effect is positive.

**H2.** The effect increases with campaign reach (positive coefficient on log reach in meta-regression).

**H3.** The reach-response relationship is non-linear, with a region at low reach where the effect is not distinguishable from zero.

We pre-commit to the following benchmark: the published short-run advertising elasticity is approximately 0.12 (Sethuraman, Tellis & Briesch 2011) and the published elasticity of branded search with respect to television advertising is 0.17 (Joo, Wilbur, Cowgill & Zhu 2014). Per-event estimates that exceed these by a large multiple will be treated as a diagnostic warning of donor-pool contamination or anticipation, not as a finding. See section 8.4.

**We state in advance that H1, H2, and H3 may all fail.** A null pooled effect, a flat reach-response, or no detectable threshold are all publishable outcomes of this study and will be published.

---

## 3. Sample [LOCK]

### 3.1 Universe

The universe is defined mechanically and without reference to any outcome.

- **Channel set.** The top **300 US-based channels by subscriber count in each of** six categories, captured on a single fixed date and archived as a static file alongside this plan. **Eighteen hundred channels.**

  The depth was raised from 150 after the first event build returned fewer surviving events than the section 3.4 floors can absorb once post-retrieval exclusions are applied. Two levers were available and they are not equivalent. Widening the upload band buys events at the cost of the video-age spread on which the dose argument in section 4.3 rests, and the dose is the regressor for hypotheses H2 and H3. Extending the frame buys events by going deeper into the subscriber ranking, which adds **smaller channels and therefore lower-reach campaigns**. That is where a threshold hypothesis is otherwise starved, since it needs observations below the breakpoint as much as above it. The first lever degrades the regressor; the second improves its coverage. The band stays at 60 days.

  The categories are named in the source's own taxonomy and are used verbatim as `ai_category` filter values, so that the query is reissuable exactly as run:

  | Study category | Source category |
  |---|---|
  | Technology | `Tech, AI & Software` |
  | Fashion | `Fashion` |
  | Food | `Food, Drink & Cooking` |
  | Fitness | `Fitness` |
  | Gaming | `Gaming` |
  | Finance | `Finance & Cryptocurrency` |

  **The source is ChannelCrawler's channel search API**, not Social Blade. An earlier draft named Social Blade, whose rankings are organised by YouTube's own video-category taxonomy: Gaming and Technology have counterparts there and Finance, Fitness, Food and Fashion do not, so no query against it could produce four of the six. This is a property of that taxonomy rather than of its coverage, and no mapping table resolves it.

  **Fashion replaces Lifestyle**, which had no counterpart in any available taxonomy and was spread across several. The substitution is not arbitrary: a category exists to be served by a donor pool, and the pool assembled for Lifestyle in donor mapping section 6.2 is majority apparel. Fashion is the category that pool actually serves. Where Fashion cannot supply 150 US channels, Home & DIY is the pre-committed alternate, and the substitution is recorded.

  **Query construction.** Country is filtered to the United States, results ordered by subscriber count descending, and the first 150 taken. Email enrichment is not requested: it is billed separately, and the study needs no contact data. The full request body for each category is published with the snapshot.

  **Cost discipline.** The free `search:preview` endpoint returns exact result counts and costs without spending credits. Every category filter is validated through preview first, including confirmation that 150 US channels exist, before any paid search is issued. A paid search is run once per category.

  An earlier draft read "the top 500 US-based channels ... in the categories", which parses two ways. Ranking all six together and taking 500 would let YouTube's subscriber distribution set the sample composition: Gaming and Lifestyle channels are far larger than Finance ones, so a merged list would load the sample toward some categories and empty others, and reconnaissance found that the categories producing attributable events are not the ones with the largest channels. Per-category selection guarantees coverage in every category, which is what the distinct-brand floor in section 3.4 actually depends on, since that quantity saturates within a category rather than scaling with sample size.

  The count is 150 rather than 500 because the event build spends 100 quota units and one of 100 daily search calls per channel to obtain signal 1, so the two daily ceilings collide at roughly 95 channels per day. Nine hundred channels is about ten days of retrieval; three thousand would be over a month. Reconnaissance is not subject to this, costing roughly five units per channel, and **may be run over a wider frame than the universe**: the sponsor roster is a lookup table rather than a sample, so building it from more channels improves attribution without altering what is studied.

- **Category assignment is enumerated from one source and corroborated from two others, all three published.**

  Enumeration requires a source that can filter channels by category, country and subscriber range and return a ranked list. The YouTube API cannot do this: `channels.list` takes channel identifiers, so it can verify a frame but cannot build one. A commercial channel-search service supplies the enumeration, and its query parameters are published so the request can be reissued.

  Relying on a vendor's classifier for the frame is acceptable where relying on a vendor's index for an outcome is not, and the difference is not one of degree. An outcome series must be re-retrievable, because the reader's check is to recompute the number. The frame is published in full: all rows of the snapshot are committed, hashed and frozen, so the reader is handed the sample frame itself and inspects it rather than reissuing a query. The vendor proposes candidates; the published record is what allows the proposal to be judged.

  Two corroborating signals are recorded for every channel in the snapshot, and neither overrides the assignment:

  **Topic classification.** `channels.list` `topicDetails` returns Wikipedia topic associations, at one quota unit per fifty channels. Prototyping found it classifies Technology, Food, Fitness and Gaming reliably and fails for Finance and Lifestyle: a pure personal-finance channel returned no financial topic, and the topic that looks like a Lifestyle signal fires across categories indiscriminately. The topics are recorded as returned, including where they are uninformative.

  **Content vocabulary.** For every channel in the reconnaissance walk, the count of matches against a frozen per-category vocabulary is computed over the titles and descriptions already retrieved, and recorded per category. This costs no additional retrieval, and it covers precisely the two categories the topic signal fails, since a personal-finance channel's own uploads are dense with financial vocabulary whatever the topic classifier says.

  **Neither signal excludes anything.** They are published beside the assignment so a reader can see which assignments are corroborated and which rest on the vendor alone. Where a category's assignments are systematically uncorroborated, that is reported as a limitation of that category rather than resolved by a rule invented after the fact. Finance is the category most exposed to this and is also the category drawing donors from itself alone under donor mapping section 5.2.

- **If a category cannot supply the target depth.** Where a category supplies fewer than 300 ranked US channels, **all available ranked channels in that category are taken**, and the actual count is recorded in the snapshot and published. Where a category supplies fewer than **50**, the category is **excluded from the study entirely** and its exclusion is reported alongside the results.

  The 50-channel floor is absolute and does not scale with the target depth: it exists because a category represented by a handful of channels contributes too few brands to support its term in section 6 while still appearing in the results as though it had been measured. A category short of the target but well above the floor is simply taken in full, and the shortfall is a published fact about the frame rather than a defect.

  Both thresholds are fixed here rather than decided at capture, because a shortfall discovered during capture would otherwise be resolved by whoever was running the capture. The 50-channel floor exists because a category represented by a handful of channels contributes too few brands to support the category term in section 6 while still appearing in the results as though it had been measured.

- **Channel category is not brand category.** The category recorded here determines universe membership. The category recorded in donor mapping section 5.1 determines donor pools and the section 4.4 covariate. A creator ranked in Technology may sponsor a Food brand. The two are named distinctly in the snapshot schema and in code and are never joined.

- **Snapshot schema.** One row per (channel, category) membership, so that dual membership is visible in the file rather than implied by it:

  `category, rank, channel_name, channel_handle, channel_id, subscribers, assigned_category, captured_at, source_url`

  A channel enters the universe exactly once, through the row where `category` equals `assigned_category`. `channel_id` is required rather than derived: resolving handles at load time costs a quota unit per channel, and a renamed or vanity handle resolves to nothing, dropping the channel from the universe through an exclusion path that appears in no rule in this plan.

  **Assignment rule.** Where a channel is ranked in more than one category, it is assigned to the category in which it ranks highest, meaning the **lowest rank number**. Where ranks are equal, the tie is broken by category name in alphabetical order. Both are stated so that assignment is not an analyst decision made at load time.

- **Snapshot integrity.** `captured_at` is one fixed date, identical on every row. The file is committed and is not regenerated: a re-pull on a different date is a different universe. Its SHA-256 is recorded in the registration alongside the hashes of this plan and the donor mapping, and the pipeline verifies all three at load and refuses to run on a mismatch rather than warning.
- **Upload band.** Videos published in a **fixed 60-day window whose close falls 90 days before the first outcome data pull.**

  **The first outcome pull date is 15 October 2026. The upload band is therefore 19 May 2026 to 17 July 2026 inclusive, which is 60 days.** Both are fixed here and neither changes.

  The date was chosen for margin rather than for any property of the results. It places every event's 90-day pre-period well inside the reconnaissance walk, which verifies uploads from 1 February, so the contamination check required by exclusion 3.3.2 is verifiable rather than marginal for every event in the sample. It also leaves the band's close comfortably inside the walked window, which ends 28 August; a materially later pull would push the band's later half past what has been walked and require the event dataset to be rebuilt on fresh retrieval. The earliest pre-period in the sample begins 18 February, roughly two and a half weeks clear of the walk's start on 1 February.

  **The date was not selected by reference to any outcome.** No outcome series has been retrieved for any candidate band, and no comparison of results across candidate dates was made or could have been made. Selecting a band position by the results it produces is specification search conducted one step earlier than usual, and it would void the guarantee this document exists to give.

  The width is set at 60 days because it is the narrowest that clears the section 3.4 floors **at the point those floors are evaluated**. A sweep over the reconnaissance corpus returned 31 events at 30 days, 41 at 45 and 47 at 60, but those counts survive only the exclusions computable before retrieval. Exclusion 3.3.5 runs after outcome series are retrieved and removes further events on zero fraction, missingness and cross-pull variance; pilot measurement put that attrition in the region of one event in eight. Forty-one events with one event of margin therefore lands below the floor after retrieval, at a point when the band is registered and cannot be changed. Sixty days absorbs that attrition.

  The width is not set wider than necessary. Section 4.3 justifies cumulative views as the dose measure on the grounds that a narrow band holds video age within a narrow range, and the dose is the regressor on which hypotheses H2 and H3 rest. Every additional day of band width widens that spread and weakens the argument, so the width is chosen as the minimum that clears rather than the one that maximises events. The widened spread relative to a 30-day band is stated as a limitation in section 4.3.

  **The band's pre-period must lie inside the observed window.** Reconnaissance walked uploads from 2026-02-01, so band starts from 2026-05-02 onward have verifiable pre-periods. A pull date that places the band earlier requires the walk to be extended first.
- **Candidate events.** Every video from the channel set, published in the upload band, that carries a sponsorship signal per section 3.2.

We do not select campaigns. We define a universe and apply exclusions. Every exclusion below is computable without looking at the outcome series.

**Why a narrow band rather than a long date range.** This study is retrospective, and the YouTube Data API returns cumulative view counts as of the moment of the call with no history. It is therefore impossible to recover what a video's view count was at the open and close of an outcome window that has already passed. Section 4.3 explains how we handle this. The consequence for sampling is that every event must be of similar age at measurement, so that the same approximation applies equally across the sample rather than varying with how long ago each video was posted. A 30-day band, measured 90 to 120 days after upload, holds video age within a narrow range while leaving outcome windows long complete.

### 3.2 Sponsorship identification

A video enters as a candidate event if **at least two** of the following hold:

1. YouTube's creator-declared paid-promotion flag is set on the video.
2. The video description or title contains a disclosure token from a fixed list: `#ad`, `#sponsored`, `#paidpartnership`, `paid promotion`, `sponsored by`, `thanks to [brand] for sponsoring`.
3. The description contains a branded tracking link or discount code attributable to a single identifiable brand.

The brand is the advertiser named in the disclosure. Videos naming more than one sponsoring brand are handled per 3.3.

**A channel's own domain is not a sponsor.** Where the first label of an outbound domain equals the channel's handle or its name, the domain is treated as channel-owned and does not fire signal 3. Reconnaissance found a single creator-owned domain producing 38% of all resolved events in the probe corpus, which would have entered the results as brand concentration rather than as an artifact of a link nobody paid for. The rule is deliberately narrow, requiring equality rather than containment: a substring test would remove genuine sponsors whose names overlap a creator's, and the merchandise domains of large channels do not match their handle and are caught instead by the infrastructure list.

**Non-candidates carrying at least one signal are logged.** A video naming two sponsors fails signal 3, which requires attribution to a single brand, and with only a disclosure token it holds one signal and is filtered here as a non-candidate rather than reaching the exclusions in section 3.3. That is correct, since a non-candidate is not an excluded event, but it means the number of videos naming more than one sponsor would appear nowhere in the published record. A separate non-candidate log records every video that carried at least one signal without qualifying, with the signals that fired and the attribution reason. It is published alongside the exclusion log and is not part of it.

Requiring two signals is a deliberate trade. It lowers the count and raises the proportion of events that are genuinely sponsored. We prefer a smaller, cleaner sample because a false-positive event contributes a true null and dilutes any real effect toward zero.

### 3.3 Exclusions

An event is excluded if any of the following apply. All are evaluated before the outcome series is retrieved, except 3.3.5 which is evaluated on pre-period data only.

1. **Multiple sponsors.** The video names more than one sponsoring brand, making the intervention non-attributable.
2. **Contaminated window.** An event is excluded where **its own pre-period or outcome window contains another qualifying event for the same brand.** Where several events for one brand fall in a chain, the earliest has a clean pre-period and is retained; the later ones are excluded. Ordering by upload date is mechanical and uses no outcome data, so retaining the earliest is a rule rather than a choice.

   An earlier draft excluded **both** events of any overlapping pair, on the reasoning that keeping one would be an analyst decision. That was wrong in a way that took a full event build to surface. With a 90-day pre-period and a 14-day outcome window the span is 104 days, so any two campaigns by one brand inside a plausible band necessarily overlap, and under the old rule a brand with two or more campaigns contributed **nothing at all**. The surviving sample was exactly the set of brands that ran precisely one creator campaign in the window, which selects against heavy creator advertisers, who are the advertisers the study's question is about. Roughly half of all candidate events were being discarded this way, and the loss was not random.

   **Two events inside each other's outcome window exclude each other, and that is correct rather than an inconsistency with the rule above.** Where a brand's second campaign falls within the first campaign's outcome window, the first campaign's measurement is contaminated by the second exactly as the second's pre-period is contaminated by the first. Neither has a clean read, so neither is retained. The earliest-survives rule applies where spacing exceeds the outcome window: beyond that, the earlier event's measurement completes before the later begins. This reaches only pairs closer together than the outcome window, where the superseded rule reached pairs up to the full 104-day span.

   **The pre-period must lie inside the observed window.** An event is excluded where its pre-period extends before the start of the reconnaissance walk, because contamination by an earlier campaign could not then be checked. This makes the retained events' clean pre-periods verifiable rather than assumed. The residual limitation is stated in the published results: a brand's campaign history before the walk is unobserved, so a first-in-window event may follow an unobserved campaign outside it.
2a. **Non-attributable sponsor.** The video's description carries no sponsor link that can be resolved to a single brand. Resolution proceeds in two tiers: a hit on the frozen sponsor roster published with this plan takes precedence even when other unmapped domains are present, because creator descriptions routinely carry merch stores, job boards, and affiliate infrastructure alongside the sponsor; failing that, a single unmapped non-blocklisted domain is attributed with its brand term derived from the domain's first label.

   **The roster does not bound eligibility.** Section 3.1 defines candidate events as every signalled video from the channel set, and an earlier implementation instead admitted only videos whose sponsor appeared on a brand list that had been assembled to supply competitor series for the counterfactual. Those two purposes are unrelated, and the list overlapped real sponsor rosters heavily in some categories and barely at all in others, so it sampled the universe unevenly for reasons no registered rule contains. The roster's role is to resolve brands whose domain does not spell their name, and to identify the sponsor among unrelated links. It is not a whitelist.

   **The roster is built by reconnaissance over the channel set before registration.** Sponsor identity is independent of the outcome data this study measures, so studying the sampling frame is not peeking; a pre-registration constrains what may be learned from outcomes before freezing. The order is fixed and is not negotiable: reconnaissance over the channel set, freeze the roster, register, then retrieve outcome series. The reconnaissance output, listing every observed sponsor domain with its video and channel counts, is published with the study.

3. **Ambiguous brand term.** The brand name is a common English word, a person's name, or otherwise cannot be isolated as a search query. Judged against a fixed, computable rule: **the brand term must not appear in a frozen top-5,000 English words list**, published with this plan.

   **The list is `data/frozen/common_words_5000.txt`**, being the first 5,000 entries of the `google-10000-english` word list derived from the Google Web Trillion Word Corpus, retrieved on a recorded date and committed to the repository. It is hashed alongside the plan, the mapping, and the snapshot, and verified at load. The list is committed rather than fetched at runtime so that a reader needs no external resource, and so that a later change to the upstream source cannot silently alter which brands the study excluded.

   **What this screen costs, measured against the frozen list.** Of the brands on the sponsor roster, the following brand terms appear in the list and are therefore excluded where they arrive as a bare term: `public`, `article`, `future`, `purple`, `square`, `ridge`, `element`, `factor`. These are real advertisers, and the loss is non-random: brands named for common nouns cluster by category, so the exclusion carries a category signature unrelated to advertising effectiveness.

   **The screen bites tier-2 attributions much harder than roster hits**, and that asymmetry is worth understanding rather than treating as incidental. A roster hit supplies the brand's canonical name, so Purple Mattress, Ridge Wallet, Element Electrolytes and Factor Meals reach Trends as multi-word terms that no single-word list contains and that are unambiguous as queries. A tier-2 attribution supplies only the domain's first label, so the same companies arriving through an unrostered domain would be reduced to `purple` or `ridge` and excluded. The roster therefore does more than resolve names: it protects a brand from a screen that would otherwise remove it for being spelled like a word. This is a further reason to build the roster broadly during reconnaissance.

   The screen is retained because the alternative is worse and worse in a way that is hard to detect. A Trends series for a bare common word measures the word rather than the brand, and it would pass every falsification test in section 8.2 cleanly, because the series is genuinely well-behaved. It is simply not measuring the advertiser. The excluded terms are published so the loss is visible rather than silent.

   An earlier draft additionally required that Google Trends return a brand-specific topic entity. That requirement is withdrawn because it is not satisfiable through the retrieval route: the Google Trends explore endpoint accepts keyword strings only, returns no entity, topic, or machine-id metadata, and offers no way to query an entity rather than a string. A criterion that can only be checked by hand in a web interface is not reproducible by a reader, which is the property this study is built on. The word-list screen is retained because it is mechanical, auditable, and catches the same cases. Where a brand term survives the word-list screen but is still plausibly ambiguous, the related-topics list Trends returns for that term is recorded as a published diagnostic and is not used to exclude.
4. **Insufficient reach data.** The video is unavailable, private, or deleted at measurement time, or `statistics.viewCount` is hidden by the creator, making the reach measure uncomputable per section 4.3.
5. **Insufficient search volume.** Evaluated on the pre-period only. The event is excluded if **any** of the following hold:

   a. The brand's Trends series contains zero values on more than 10% of pre-period days.

   b. **More than 10% of pre-period days are absent from the returned series.** Google Trends returns no value, rather than a zero, for a term whose volume falls below its reporting threshold on a given day. Missingness is therefore itself a volume signal, and a series can be mostly absent while showing no zeros at all among the days that did return. Without this clause a series missing most of its window would enter the study and be fitted as a 90-day pre-period containing a small fraction of that many observations. Missing and zero days are counted separately and both are published.

   c. The mean coefficient of variation across repeated pulls (section 4.2) exceeds 15%.

   The 15% bound in (c) is taken from the documented upper range of Trends cross-extraction variance in the literature. Pilot measurement on a healthy high-volume series returned a mean cross-pull CV of about 1% and a maximum of about 7%, so the bound does not fire on a well-resolved series. It is retained at 15% rather than tightened toward the observed value because the bound exists to catch thin series, whose dispersion is expected to be far higher, and because tightening it against series drawn from the study sample would let the exclusion threshold be chosen after seeing which brands it removes. Any revision must be fixed before registration and justified from series outside the sample.

### 3.4 Target size and stopping rule

We apply the universe definition and exclusions and analyze **every event that survives.** There is no target N and no stopping rule based on results.

The distribution of events across brands and across creators is reported alongside the counts. Under the superseded form of exclusion 3.3.2 this reporting was vacuous, since exactly one event survived per brand by construction and concentration was structurally impossible. It is retained and is no longer vacuous: brands may now contribute more than one event where their campaigns are far enough apart, so concentration is again something the data can exhibit and the published tables must show. Concentration matters independently of totals: a sample in which a majority of events belong to one brand gives the brand random intercept very little to estimate from, and the same holds for creators. Reconnaissance on a small channel subset found a majority of resolved events attaching to a single sponsor, so this is a live risk rather than a formality.

If fewer than 40 events survive, or fewer than 20 distinct brands, or fewer than 20 distinct creators, the crossed random-effects structure in section 6 is not supportable. In that case we pre-commit to the reduced model in section 6.4 and to reporting the study as underpowered rather than expanding the universe to reach a target. **Expanding the universe after seeing results is prohibited.**

---

## 4. Variables

### 4.1 Outcome

Daily Google Trends search interest for the brand entity, United States, retrieved for a window spanning the pre-period and outcome window.

Where Google Trends offers a topic entity for the brand, the entity is used in preference to the raw search string. This decision is made per brand before any outcome inspection and recorded.

### 4.2 Outcome retrieval protocol [LOCK]

Google Trends returns a sample, and repeated identical queries return different values. Our protocol:

- Each series is pulled **at least five times**, on separate calls, separated by at least one hour.
- The analyzed series is the **pointwise mean across pulls**.
- The **cross-pull coefficient of variation is computed, recorded, and published** for every series. It feeds the exclusion in 3.3.5 and is reported as measurement error.
- **Pulls must be separated by more than the caching interval.** Google Trends caches results per requesting address for approximately 24 hours, and the retrieval path runs through a reseller which may cache independently. If pulls fall inside a cache window they return identical values, the coefficient of variation is zero by construction, and the exclusion in 3.3.5 would pass every series while appearing to have tested them. The separation interval is therefore fixed after empirical confirmation that repeated pulls differ, and the confirming test is published alongside the study. Pilot testing posted an identical request as three separate submissions and found values differing on about 77% of days, mean absolute difference roughly 2 index points, confirming that no caching layer collapses repeated pulls on this retrieval route. **The separation interval is set at one hour** and does not need to exceed a 24-hour cache lifetime. The confirming probe is re-run at the start of the full retrieval, and a null result there halts the run.
- **Every series is retrieved one keyword per request, outcome and donor alike.** Google Trends normalizes the 0 to 100 scale across the keywords within a single request, so the largest-volume keyword in a request sets the scale and the others are expressed relative to it. Batching a low-volume brand with a high-volume one compresses the former toward zero, which would make the exclusion in section 3.3.5 a function of which brands happened to be requested together rather than of whether each brand's own series resolves. Nothing is lost by retrieving singly: series are standardized within brand before modeling, and the correlation used for donor selection in section 5.2 is scale-invariant.

  Donor series are included in this rule for a separate reason. Scale-invariance means batching would not bias donor selection, but a donor compressed against a large co-requested term is returned as a coarsely quantized integer series spanning only a few distinct values, and correlation computed on a quantized series is degraded as an estimate of the underlying relationship. Retrieving donors singly preserves the resolution the selection rule depends on.
- **No window stitching is required and none is performed.** Google Trends returns daily granularity for request windows within approximately nine months. The primary specification spans 104 days and the widest sensitivity specification in section 8.1 spans 118 days, both inside that range. The frequency-consistent stitching procedure of Eichenauer, Indergand, Martínez & Sax (2022) is therefore not invoked anywhere in this study. Should any future specification exceed the daily-granularity range, that procedure is the pre-committed method and its use would be recorded as a deviation under section 12.
- Series are standardized within brand before modeling. Raw 0 to 100 indices are never compared across brands.

### 4.3 Dose (reach)

The treatment dose is **cumulative view count at the time of measurement**, retrieved once per event from `videos.list` `statistics.viewCount`, entered into models as log(cumulative views).

This is an approximation of the quantity we want, and we state the approximation and its justification rather than concealing it.

**What we would prefer.** The dose that matches the outcome is views accrued during the 14-day outcome window. Views outside that window cannot have caused search behavior inside it.

**Why we cannot have it here.** The YouTube Data API returns only the current cumulative count. It holds no history and offers no endpoint for views-as-of-a-past-date. For videos already published, the window-open and window-close snapshots do not exist and cannot be reconstructed from public sources. Obtaining them requires either prospective tracking from before upload or purchase of third-party historical data, the latter of which would also break the all-public-data property this study depends on.

**Why the approximation is defensible.** YouTube view accumulation is heavily front-loaded, with the large majority of a typical video's lifetime views arriving in the first weeks. For videos measured 90 to 120 days after upload, cumulative views are therefore dominated by views that occurred at or near the outcome window. The upload band in section 3.1 holds video age within a 30-day range across the entire sample, so the ratio of window views to cumulative views, while unknown, is approximately constant across events rather than varying systematically with age.

**What it costs.** Cumulative views overstate window reach, and by an amount that varies with each video's decay profile. This is classical measurement error in a moderator, and it attenuates the dose-response slope in section 6 toward zero. The direction of the bias is therefore **against** hypotheses H2 and H3: this approximation makes a reach effect harder to detect, not easier. A threshold detected under this measure is more likely to be real than an artifact, while a failure to detect one is genuinely ambiguous between "no effect" and "measure too noisy." We pre-commit to stating that asymmetry in the published result.

**Controls.** Video age in days at measurement is recorded for every event and included as a covariate in the primary model, notwithstanding section 6.5, because it directly conditions the dose measure. Section 8.5 specifies an errors-in-variables sensitivity analysis quantifying how far the dose-response slope would move under plausible degrees of view-decay heterogeneity.

**Successor study.** A prospective version of this design, freezing a channel set and snapshotting view counts daily from upload forward, would measure window views directly and remove this approximation entirely. We note it here as the intended follow-up so that the limitation is on the record as a known one rather than discovered later.

### 4.4 Pre-registered covariates

Recorded for every event and available as moderators only where section 6.5 permits: brand category, creator subscriber count, video duration, whether the sponsorship appears in the first 25% of the video, and calendar month.

**Subscriber count is estimated at upload from banded historical data.** The snapshot retrieval returns, for every channel and at no additional cost, banded historical subscriber counts covering the preceding 365 days. Where those bands span the upload band, the subscriber figure recorded for an event is linearly interpolated between the bracketing observations rather than taken from the capture date.

An earlier draft of this section recorded the capture-date figure and stated that no historical source existed. That was wrong: the value is present in data already retrieved for the frame.

**What remains approximate.** The bands are coarse rather than daily, so interpolation assumes growth is locally linear between observations, which understates the effect of a channel growing in bursts. Where a channel's bands do not bracket the upload band, the nearest available observation is used and the event is flagged in the published dataset as having an unbracketed subscriber estimate. Daily resolution is purchasable from the same vendor at a per-channel cost; it is not purchased, because the covariate is not load-bearing for any hypothesis and the banded estimate is materially better than the capture-date figure it replaces.

---

## 5. Per-event estimation [LOCK]

### 5.1 Windows

- **Pre-period: 90 days** ending the day before upload.
- **Outcome window: 14 days** beginning on the upload date.

Both are pre-committed as primary. Section 8.1 specifies the sensitivity analyses at 60-day pre-period and 28-day outcome window. **The primary result is the 90/14 specification regardless of how the sensitivity analyses come out.**

### 5.2 Donor pool construction

Donor pool selection is the largest single researcher degree of freedom in this class of model. It is therefore fully mechanized.

For each event, the candidate donor set is:

1. Three to five fixed category-level search terms for the brand's category, from a category-to-terms mapping written and frozen before any data pull and published with this plan.
2. Competitor brand terms for the same category from the same frozen mapping, **excluding any competitor with a candidate event whose windows overlap this event's windows**.
3. A fixed set of five general control series unrelated to any category in the study, included in every event's candidate set as a diagnostic.

From the candidate set, donors are selected by **pre-period correlation with the outcome series, computed on pre-period data only**, retaining all series with correlation above 0.3, capped at the ten highest-correlated. If fewer than three donors qualify, the event is excluded and the exclusion is recorded.

No donor is ever selected, dropped, or substituted by inspection.

### 5.2a Pool adequacy gate

Admission at a correlation of 0.3 governs which series may enter a pool. It does not establish that the resulting pool can predict the outcome series well enough for the estimator's intervals to mean anything, and simulation shows those are different questions.

**What the simulation found.** Across replicates with injected effects of known size, the point estimate is unbiased, at roughly minus one percent mean relative error. Interval coverage is not. Holding everything else fixed and varying only donor quality, a pool of strong donors returned 95% intervals covering the truth in every replicate and called no null event significant, while a pool of weak donors covered the truth in fewer than half and **called half of all null events significant**. A pool composed entirely of donors correlating between 0.3 and 0.5 is fully compliant with the admission rule above and sits squarely in that second regime.

That matters because the falsification battery in section 8.2 pre-commits to reporting the estimator unfit if placebos are called significant materially above the nominal rate. Left unaddressed, this design would have a substantial chance of triggering that clause for a reason having nothing to do with creator advertising.

**The gate.** For each event, after donor selection and before any outcome window is retrieved, the final fourteen days of the pre-period are held out. The model is fit on the remaining pre-period and used to predict the held-out days, and the pool's out-of-sample predictive accuracy over those days is recorded. **An event whose pool fails to reach a pre-specified accuracy threshold is excluded, and the exclusion is published with its measured value.**

The check is held out rather than in-sample deliberately. In-sample fit across ten donors can be driven high by overfitting, which is the precise failure the gate exists to catch, and a held-out prediction is the same operation the estimator performs on the post-period. It uses only pre-period data and is therefore computable without seeing any outcome.

**The threshold is derived by simulation before registration, not chosen afterward.** The simulator is run across a grid of donor-quality regimes, recording pool predictive accuracy against realised interval coverage and null rejection rate. The threshold is set at the accuracy above which coverage reaches its nominal level, and the grid, the resulting curve, and the chosen value are published with this plan. Fixing it by simulation rather than by judgment is what keeps it from becoming a parameter tuned until the sample looks right.

**The threshold is 0.60 out-of-sample R².** Derived from 152 replicates across 14 donor-quality regimes: null rejection falls to zero at 0.50 and above, and coverage is maximised at 0.60. **Coverage plateaus near 0.92 and does not reach the nominal 0.95 at any threshold.** The gate removes the regime in which the estimator calls half of null events significant; it does not make the intervals exactly nominal, and the residual shortfall is reported as a limitation rather than tuned away. Retention rates observed on the grid do not predict how many real events will pass, because the grid deliberately over-samples poor pools.

**Donor-pool quality is recorded for every event regardless of whether it passes:** donor count, mean, minimum and maximum donor correlation, and the held-out predictive accuracy. Results are additionally reported stratified by pool quality, so a reader can see whether estimates concentrate in the well-predicted stratum. This reporting is not conditional on the gate and continues even if the gate excludes nothing.

### 5.3 Model

Bayesian structural time-series, per Brodersen et al. (2015), as implemented in the CausalImpact package. State specification: local level, weekly seasonality (period 7), and static regression on the donor pool. Default priors as published in the package. Fit on the pre-period, forecast through the outcome window, effect taken as the posterior distribution of the cumulative difference between observed and predicted.

**Full posterior draws are retained for every event.** They are not collapsed to a point estimate and standard error at this stage. Section 6 depends on this.

---

### 5.5 Detection floor

Every estimate is published alongside **the smallest effect the design could have distinguished from noise for that event**. This section was missing from earlier drafts of this plan; the concept appeared in the study's supporting material and in the governance queue but was never specified here.

**Why it is required.** A null result has two possible causes that are not the same finding. The campaign may have produced no effect, or it may have produced an effect smaller than this design could see. Reporting a null without stating which one is on offer invites the reader to assume the first, and for a small campaign against a noisy series the second is frequently the truth. Since section 9 pre-commits to publishing nulls, and section 11 concedes that a positive finding is commercially convenient for the authors, a null that cannot be interpreted is the outcome most likely to be misread in the direction that favours us.

**How it is computed.** For each event, after the model is fit on the pre-period and the counterfactual is forecast, synthetic effects of increasing size are injected onto that forecast and the estimator is re-run against each. The detection floor is the smallest injected effect the design recovers with 80% probability at the 95% credible level, estimated over repeated injections. This uses the fitted pre-period model and the forecast counterfactual only. **It requires no post-intervention data and is computed before the outcome window is retrieved.**

The floor is a property of the event rather than of the study: it depends on the campaign's reach, the variance of that brand's series, the length of the pre-period, and the predictive power of the donor pool. Two events with identical estimates may have very different floors, and the published table reports the floor beside every estimate whether the estimate is null or not.

**Interpretation, pre-committed.** An event whose estimate is not distinguishable from zero and whose detection floor exceeds the campaign's plausible effect size is reported as **below detection**, not as no effect. The two are tabulated separately and are never pooled into a single count of null results.

**Relation to the adequacy gate.** Section 5.2a excludes events whose donor pool cannot predict the series well enough for intervals to be trustworthy. The detection floor is a different quantity and does not exclude anything: an event may pass the gate and still have a floor above any effect it could plausibly have produced. That combination is informative and is published rather than removed, because a design that only reports events it was capable of measuring would overstate what it measured.

## 6. Pooling [LOCK]

### 6.1 Primary model

Bayesian multilevel meta-regression, fit in `brms`.

Event-level effect estimates enter with their per-event posterior uncertainty. Structure:

```
effect ~ 1 + s(log_cumulative_views) + video_age_days + (1 | brand) + (1 | creator)
```

Brand and creator random intercepts are **crossed, not nested**: a creator promotes many brands and a brand uses many creators. The reach term is fitted as a restricted cubic spline with knots at the 10th, 50th, and 90th percentiles of log reach, which allows the shape to be non-linear without assuming a threshold.

Prior on the between-event heterogeneity standard deviation: weakly-informative half-Normal. A prior sensitivity analysis is reported (section 8.3).

### 6.2 Confirmatory model

Frequentist multilevel meta-regression in `metafor`, `rma.mv` with REML, a **creator** random effect, and cluster-robust standard errors via `clubSandwich` clustered on creator with the Tipton small-sample correction. Hartung-Knapp-Sidik-Jonkman intervals are reported for any single pooled coefficient.

**Why not crossed effects here.** Earlier drafts specified crossed brand and creator effects alongside cluster-robust errors. Those cannot be combined: robust variance estimation requires the random effects to be nested within the clustering variable, and crossed effects are nested in neither.

The conflict does not need resolving by preference, because **this sample contains no within-brand clustering to model.** Exclusion 3.3.2 retains at most one event per brand for any spacing closer than the 104-day window span, and no admissible band width permits a brand to contribute twice. Every event therefore belongs to a distinct brand. A random intercept with one observation per level has a variance component confounded with residual error and estimates nothing, and clustering on a variable that uniquely identifies each observation is not clustering. Creators do repeat, at roughly one and a half events each, so creator is where the dependence actually lives and is what the robust errors address.

**This is conditional on the sample, and the condition is checked and published.** Before fitting, the number of events per brand is tabulated. If any brand contributes more than one event, a brand random effect is included and the clustering structure is revisited, with the change recorded. If none does, the brand effect is omitted and the tabulation is published as the evidence for omitting it. Brand category remains a covariate throughout and is a different quantity from brand identity.

The Bayesian model in 6.1 follows the same rule for the same reason. A brand random intercept over singleton levels is not made informative by having a prior over it.

Both models are reported. If they disagree materially, both are published and the disagreement is discussed. **We do not choose the one we prefer.**

### 6.3 Reported quantities

Pooled average effect with credible interval; between-event heterogeneity; the variance decomposition across brand, creator, and residual event level; and the fitted reach-response curve with uncertainty bands.

### 6.4 Reduced model, if the sample is small

If the thresholds in 3.4 are not met, the primary model drops the creator random effect and reports brand-clustered robust standard errors only, and the study is reported as underpowered for Q3.

### 6.5 Covariate use

The covariates in 4.4 are **not** included in the primary model. They may be used only in a clearly labeled exploratory section, reported after the pre-registered results, with no claims of confirmation.

---

## 7. Threshold test [LOCK]

This is the most attackable claim in the study, because a breakpoint estimated and tested on the same data will appear whether or not one exists. The sequence below is binding and its order matters.

**Step 1. Test for existence before estimating location.** Muggeo's pseudo-score test (`pscore.test`) for the existence of a breakpoint in the reach-response relationship, with Davies' test reported alongside. The null is no change in slope.

**The existence test is run unweighted.** Precision weighting of this test could not be made to behave: every route attempted either returned a missing value, which the procedure would read as "no threshold" and produce a false negative on data containing a real breakpoint, or returned overwhelming significance on data that was purely linear, a false positive in the exact test this section exists to protect. Unweighted, the test behaves correctly across data containing a threshold, data that is linear, and data that is flat. The estimation of location in step 2 additionally requires an explicit starting value, without which it reports existence rejected and location unconverged. All three behaviours were found only by running the procedure against data whose answer was known in advance, and none is visible from a single run against real data.

**Step 2. Only if step 1 rejects at the 0.05 level do we estimate a breakpoint location** using segmented regression, and we report its confidence interval. If the interval spans more than one order of magnitude of reach, we report that the threshold exists but its location is not identified, and we do not name a number.

**Step 3. Permutation test.** Reach labels are shuffled 1,000 times and the segmented model refit. We report where the real improvement in fit falls in the permuted distribution.

**Step 4. Holdout validation.** The sample is split 70/30 at random, stratified by brand. The threshold is estimated on the training split and the claim that below-threshold effects are indistinguishable from zero is tested on the held-out split.

**If step 1 does not reject, we report no evidence of a threshold and the reach-response is described by the spline from section 6.1.** We do not proceed to steps 2 through 4, and we do not report a threshold estimate in any form.

---

## 8. Falsification and robustness

### 8.1 Specification sensitivity

The primary result is re-estimated at 60-day pre-period and at 28-day outcome window. All three specifications are published in the same table. The primary remains the primary.

### 8.2 Placebo battery

Run for **every event**, with results published as a distribution across the whole sample rather than as selected examples.

- **Placebo in time.** The identical estimator is run on five randomly-selected dates in the pre-period on which no candidate event occurred for that brand. The distribution of placebo effects should be centered at zero. We pre-commit to reporting the proportion of placebo runs that would have been called significant.
- **Placebo in units.** The estimator is run with the five general control series from 5.2 item 3 as outcomes. These have no plausible exposure and should show nothing.
- **Interpretation rule, pre-committed.** If the placebo-in-time distribution is not centered near zero, or if placebo runs are called significant at a rate materially above the nominal level, **the estimator is not fit for this data and the study reports that finding rather than the lift estimates.**
- **Placebo results are additionally reported by donor-pool quality stratum.** Simulation identified pool predictive power as the mechanism driving false positives in this design, so a battery reported only in aggregate would show a rate without showing what produces it. Section 5.2a gates on that quantity before retrieval; this reports whether the gate worked.

### 8.3 Prior sensitivity

The primary Bayesian model is refit under at least two alternative priors on the heterogeneity parameter. Conclusions that change under reasonable alternative priors are reported as not robust.

### 8.4 Benchmark check

Per-event estimates are compared against the published elasticity benchmarks in section 2. Events far outside that range are examined for donor-pool contamination and anticipation effects, and any that are found to be contaminated are reported as such rather than silently dropped. **No event is dropped for being an outlier alone.**

### 8.5 Measurement-error sensitivity

An errors-in-variables sensitivity analysis on the reach measure, reporting how much the dose-response slope would move under plausible degrees of view-decay heterogeneity, given that cumulative views proxy for window views per section 4.3. Because the bias attenuates toward zero, this analysis bounds how much the reported reach effect may be understated.

### 8.6 Parallel outcome replication

For the subset of brands with a Wikipedia article, the entire analysis is repeated using Wikipedia Pageviews API data as the outcome. Wikipedia pageviews are a census rather than a sample, so concordance between the two outcomes is evidence that the result is not an artifact of Trends sampling. Discordance is reported.

### 8.7 Selection and small-study effects

Funnel plot, Egger's regression test, and a selection model per Mathur & VanderWeele (2020). We note in advance that these tools assume a selection process our mechanical sample rule is designed to prevent, so they function here as a check on that rule rather than as a correction.

### 8.8 Multiplicity

Any statement about the number or proportion of individual events showing a significant effect is reported with Benjamini-Hochberg false discovery rate control at q = 0.05. The pooled estimate is a single quantity and is not subject to this correction.

---

## 9. What would make us report a failure

Stated in advance so that a null result cannot be reframed later.

**Accepted by both authors on 2026-08-28**, before any outcome series was retrieved and before registration. The acceptance is recorded here rather than only in a checklist, because the commitment is the substance of this section: each item below is an outcome the authors have agreed to publish, and a study that reserved the right to reconsider on seeing the result would have no claim on a reader's belief.

The failure conditions:

- The placebo-in-time distribution is not centered near zero (section 8.2 interpretation rule).
- The pooled effect's credible interval includes zero. We report that, and pivot the paper's contribution to the reach-response relationship rather than to an average lift number.
- A substantial share of events return estimates below their own detection floor per section 5.5. We report the study as underpowered at the event level and publish the floor distribution, rather than presenting a count of nulls that conflates absent effects with undetectable ones.
- The reach coefficient's interval includes zero. We report that H2 was not supported.
- The threshold existence test does not reject. We report no evidence of a threshold.
- Trends and Wikipedia outcomes disagree in direction. We report the study as inconclusive on the outcome measure.

---

## 10. Data and code availability

The event dataset, the frozen category-to-donor-term mapping, the channel-set snapshot, all retrieval code, all model code, and per-event posterior summaries are published in a public repository at the time the results are released.

**Raw retrieval responses are published in full, split by location for size.**

Every unparsed response returned by the Trends endpoint is committed to the repository. This includes **all repeated pulls of each series, not only their pointwise mean**: the cross-pull coefficient of variation is a published quantity that drives the exclusion in section 3.3.5, and it cannot be recomputed from an averaged series. These responses are the outcome evidence, they are what a reader checks to confirm that a reported effect follows from the data actually retrieved, and at an estimated 40 to 55 MB they sit comfortably in version control.

Raw YouTube responses are published as an attachment to the registration rather than committed, at an estimated 340 to 500 MB. They are frame provenance rather than outcome evidence: no model reads them, and the derived event dataset carries the per-video signal evidence in the form the exclusion rules act on. Both sets remain publicly checkable and only their location differs.

Where a response is held outside the repository, the repository records its digest, so a reader can confirm the attachment matches what the analysis ran on.

**The computational environment is pinned and published, and this is load-bearing rather than a convenience.** The estimator named in section 5.3 depends on the `bsts`, `Boom` and `BoomSpikeSlab` packages, which have been removed from CRAN and cannot be installed from the current repository at all. They are installed from the CRAN archive at pinned versions, and one of them requires `BH` pinned to 1.78.0-0 because the current Boost headers break its compilation. A reader following an unpinned instruction to install CausalImpact today would fail outright. The Dockerfile is therefore the only complete statement of what this analysis ran on, and it records the archive URLs and the reason for each pin.

 The estimator, the pooling models and the threshold procedure are specified in R, and a reader cannot reproduce a result they cannot run. A Dockerfile pinning the R version and every package version is committed, and the published instructions are to build that image and run inside it. The environment is part of what is reproducible, not an assumption about the reader's machine. Implementations are not substituted to suit whatever happens to be installed: the plan names these estimators, and changing them to fit an environment would change the analysis to fit the tooling.

**The repository is under version control from before registration, and the registration anchors to it.** Recording SHA-256 digests of the plan, the mapping, and the snapshot fixes those three files at one instant. It says nothing about everything between instants, and it says nothing about the code, which is equally capable of being rewritten after the outcomes are seen. A reader handed only a final repository state cannot check the one thing this study asks to be believed on: that the specification preceded the outcomes.

Version control alone does not close that gap either. Commit dates are author-supplied, and history can be rewritten wholesale after the fact, so a repository cannot establish its own chronology.

The two together do. **The commit hash of the repository state at freezing is recorded in the registration alongside the three file digests**, and that state is pushed to a public remote before registration. The registry supplies a third-party timestamp that the repository cannot supply for itself; the commit hash binds the whole repository, not three files, to that timestamp. A reader clones, checks out the recorded commit, recomputes the digests, and confirms they match what was registered. Every subsequent commit descends from that anchor and is therefore verifiably later than it.

History is not rewritten after the anchor commit. Corrections are made as new commits.

Brand names appear in the appendix as a neutral list of the public campaigns comprising the sample. **All effect estimates are reported at the aggregate and dose-response level. No per-brand effect estimate or ranking is published.** This is a deliberate constraint, both because per-brand claims exceed what this design supports and because a published per-brand judgment about a company's advertising effectiveness carries risk that aggregate reporting does not.

---

## 11. Funding, independence, and conflicts

This study is funded internally by Seurat Analytics. No advertiser, platform, agency, or measurement vendor commissioned it, reviewed it before publication, or supplied data for it. No party had or has the right to review, alter, delay, or suppress the result.

Seurat Analytics sells independent lift measurement, and a finding that creator advertising produces measurable lift is commercially convenient for us. That is a conflict and we state it. The controls against it are the ones in this document: the sample is defined by rule rather than by selection, the specification is fixed in advance, the failure conditions in section 9 are written before the result is known, and the code and data are published so the analysis can be re-run by anyone who doubts it.

---

## 12. Deviations

Any departure from this plan will be reported in a clearly labeled deviations section of the published study, stating what changed, when, why, and what the result would have been under the original specification wherever that is computable.

Analyses not specified here may still appear, labeled exploratory, reported after the pre-registered results, with no confirmatory claims attached.

---

## 13. Sign-off checklist before registration

- [x] First outcome pull date fixed at 15 October 2026; band is 19 May to 17 July 2026, 60 days (3.1)
- [x] Frame extended to 300 per category; snapshot rebuilt at 1,797 rows / 1,744 distinct channels and re-hashed (3.1)
- [x] Channel-set snapshot captured, archived, and hash-verified at load (3.1)
- [x] Category-to-donor-term mapping written and frozen (5.2)
- [x] Trends access route decided: DataForSEO google_trends explore, endpoint verified structurally and behaviourally, cross-pull sampling confirmed live
- [x] Both founders have read section 9 and accept publishing under every listed failure condition. Accepted by Matt Pereira and Laura Simon, 2026-08-28, before any outcome series was retrieved.
- [ ] **Remaining before registration:** walk the 876 newly captured channels, rebuild the corpus, and confirm the event count clears the section 3.4 floors
- [ ] Registered on OSF with a public time-stamp and the anchor commit hash, before any outcome series is retrieved
