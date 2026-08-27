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
