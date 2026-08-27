# Proposed amendments

Per GOVERNANCE §2, as loosened on 27 August. The agent may now amend both
documents directly, **except** anything touching the sample definition
(sections 3.1 through 3.4: the universe, the exclusions, the floors) and
registration, which remain the founder's. Direct edits are logged here as
`APPLIED` with the same fields, so the reasoning survives even though no one
ruled on it.

Format:

    ## <short title>
    Current text:   <quote the passage>
    Problem:        <what is wrong, with evidence>
    Proposed text:  <the replacement>
    Effect:         <what this does to the sample, quantified where possible>
    Status:         ACCEPTED, applied by founder in plan v1.7. The ruling added
                the five-pull requirement: all repeated pulls of each series are
                committed, not only the pointwise mean, because the cross-pull CV
                driving 3.3.5 cannot be recomputed from an averaged series.
                Implemented: data/raw/youtube/ untracked, digests recorded in
                data/response_manifest.json by src/manifest.py.

---

## Section 10 does not mention raw retrieval responses

Current text:   Section 10: "The event dataset, the frozen category-to-donor-term
                mapping, the channel-set snapshot, all retrieval code, all model
                code, and per-event posterior summaries are published in a public
                repository at the time the results are released."

Problem:        The raw API responses are not in that list. They were described
                in conversation as published under section 10, but the section
                does not say so. They are the thing that lets a reader verify the
                analysis against what the vendors actually returned rather than
                against our parse of it, and the whole retrieval design turns on
                them: raw JSON is persisted before parsing precisely so a parsing
                bug cannot cost a re-pull, and the cross-pull CV published as
                measurement error is only checkable against them.

                Size makes this a real decision rather than a formality.
                Measured from the smoke and probe runs:

                  trends task_get      31 KB mean per 104-day daily series
                  trends task_post    847 B  mean
                  youtube playlistItems  132 KB mean per call
                  youtube videos         85 KB mean per call

                At full scale, one keyword per request and five pulls per series:
                roughly 1,200-1,700 Trends responses, about 40-55 MB. The YouTube
                side is far larger, roughly 375 KB per channel across the uploads
                walk and video fetches, so about 340-500 MB for 900 channels.

Proposed text:  Add to the section 10 list: "and the raw API responses from every
                retrieval call." Then: "Raw Trends responses are committed to the
                repository, being the outcome evidence and modest in size. Raw
                YouTube responses are published as an OSF attachment rather than
                committed, because they are sampling-frame provenance rather than
                outcome evidence, they run to several hundred megabytes, and the
                event dataset derived from them, including the per-video signal
                evidence, is committed. Both are covered by the section 10
                availability commitment; only their location differs."

Effect:         No change to the sample, the specification, or any estimate.
                Keeps the repository clonable while leaving every retrieval
                response publicly checkable. Without it the repository either
                omits the raw evidence or carries roughly half a gigabyte of
                YouTube metadata that no analysis step reads.

Status:         ACCEPTED, applied by founder in plan v1.7. The ruling added
                the five-pull requirement: all repeated pulls of each series are
                committed, not only the pointwise mean, because the cross-pull CV
                driving 3.3.5 cannot be recomputed from an averaged series.
                Implemented: data/raw/youtube/ untracked, digests recorded in
                data/response_manifest.json by src/manifest.py.

---

*Interim behaviour pending a ruling: `data/raw/` is no longer gitignored and
all 111 responses from the smoke and probe runs, 4.4 MB, are committed. At this
size the question does not bite. It bites at full retrieval, which is after
registration, so a ruling is wanted before then rather than now.*

Resolved without needing this file, listed so the trail is visible:
disclosure token list, signal 3 attribution clause, roster-as-whitelist,
one keyword per request, window stitching removal, missingness bound,
entity-clause withdrawal, concentration reporting, universe size and the
snapshot schema.


---

## PROVISIONAL: link infrastructure is a frozen list separate from social links

Current text:   GOVERNANCE decision log, "Shorteners and affiliate infrastructure
                are a separate frozen list."
Problem:        The decision was settled but unimplemented. `detect()` filtered
                only the social blocklist, so a video whose sole outbound link
                was `geni.us` had one unmapped domain and tier-2 attribution
                entered it in the sample as the brand "geni".
Implemented:    `src/link_infrastructure.py`, 42 domains across shorteners,
                affiliate networks, and creator tooling, wired into `detect()`.
                `amzn.to` and `bit.ly` moved out of the social blocklist so one
                domain belongs to exactly one list. Integrity checked both ways:
                no domain is both infrastructure and roster.
Effect:         A video whose only link is infrastructure has no attributable
                sponsor, fails signal 3, and is logged. Correct — the sponsor
                genuinely is not identifiable from the description.
Status:         PROVISIONAL. The membership of the list is seeded from the
                seven-channel probe plus well-known members of the same
                families. Reconnaissance over the full channel set will surface
                more; completed from that output before the roster freezes.
                Alternative considered: resolve shortener redirects at build
                time. Rejected — it needs a network call whose destination can
                change after the fact, so the sponsor would not be recoverable
                from the metadata the study commits to.

## PROVISIONAL: a channel's own domain is not a sponsor

Current text:   Plan 3.3.2a, tier 2: "a single unmapped non-blocklisted domain
                is attributed with its brand term derived from the domain's
                first label."
Problem:        Tier 2 admits a creator's own property as a sponsor of their own
                video. Re-scoring the probe corpus, `ludwig.gg` on @Ludwig
                produced 8 of 21 resolved events — 38% of the sample — from a
                domain nobody paid for. That is the concentration risk in 3.4
                arriving as an artifact rather than as a fact about advertising.
Implemented:    `sponsorship.is_creator_owned`. The domain's label must equal
                the channel handle or channel name with non-alphanumerics
                removed. Deliberately narrow: `lttstore.com` on @LinusTechTips
                is NOT caught, because a substring rule would start removing
                real sponsors whose names resemble creators', and the roster is
                the mechanism meant to resolve those.
Effect:         Probe corpus: brand-resolved events 21 -> 13, distinct brands
                7 -> 6, and the largest single "brand" is no longer a creator's
                own store. Strictly removes non-sponsorships; adds nothing.
Status:         PROVISIONAL. This changes which events enter the sample, which
                is founder territory, so it is flagged rather than settled.
                Alternatives: (a) leave it, and accept creator merch as events;
                (b) a broader substring or channel-title match, which catches
                lttstore.com but risks real sponsors; (c) handle it purely
                through the roster by listing creator-owned domains as
                infrastructure. (c) is probably the cleanest long-run answer and
                the reconnaissance output is what would populate it.

## Known defect, not fixed: domain hacks yield truncated brand terms

Current text:   Plan 3.3.2a tier 2, term "derived from the domain's first label".
Problem:        Where the brand name spans the dot, the label is a fragment.
                `clau.de` is a genuine `#ad` for Claude on @aliabdaal, and the
                derived term is "clau", which is not a searchable brand. The
                event survives every pre-outcome exclusion and reaches Trends
                carrying a term that will fail the 3.3.5 volume and missingness
                floors, costing five pulls and a real event.
Why not fixed:  Recovering "claude" from "clau.de" means joining the label to
                the TLD, which is a guess that works here and misfires broadly.
                Any rule that rewrites derived terms changes which events enter
                the sample on the basis of inference rather than evidence.
Correct fix:    The roster. `clau.de -> Claude` as a tier-1 entry resolves it
                properly, and reconnaissance is what surfaces such domains.
                Recommend the recon report flag short labels and domain-hack
                TLDs for roster attention.
Status:         PROVISIONAL, no code change. Recorded so the 3.3.5 exclusions it
                causes are not later read as evidence that those brands were
                too small to measure.

## BLOCKING: the 3.3.3 word list cannot be retrieved from this session

Current text:   Plan 3.3.3: "The list is `data/frozen/common_words_5000.txt`,
                being the first 5,000 entries of the `google-10000-english` word
                list ... retrieved on a recorded date and committed."
Problem:        The retrieval tooling available here converts fetched pages
                through a summarising model rather than returning bytes; it
                reported a line count for the upstream file that does not match
                it, so it cannot produce 5,000 lines faithfully. Other fetch
                routes are not available to this session.
Not improvised: Substituting a different frequency list was rejected. The list
                decides which brand terms are excluded as common words, so a
                different corpus is a different sample.
Effect:         `load_word_list` raises, so the 3.3.3 screen cannot run and the
                event build cannot complete. Everything upstream of it works.
Needed:         `head -5000 google-10000-english.txt > data/frozen/common_words_5000.txt`
                plus the retrieval date. Spec and command are in
                `data/frozen/README.md`. Already wired into the frozen-artifact
                hash set.
Status:         BLOCKING, founder action.
