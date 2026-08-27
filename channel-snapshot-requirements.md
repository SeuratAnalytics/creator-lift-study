# Channel snapshot: what the reconnaissance pass needs

Pre-freeze item under plan 3.1 and the section 13 checklist. This file states
what the snapshot must contain and what is still undecided.

---

## 0. Confirmed

- CSV committed to the repo, hashed with the other frozen artifacts.
- **Nothing in the pipeline calls Social Blade at runtime.** A live call
  would let the sampling frame differ between runs, which makes the hash
  meaningless. The snapshot is a static input, read from disk, verified.
- Acquisition is via their API, purchased, with query parameters published.
  No scraping code exists in this repo and none will be written.

## 1. Schema

The minimal format you sent is:

    category,rank,channel_name,channel_handle,subscribers,captured_at,source_url
    Technology,1,Marques Brownlee,@mkbhd,20100000,2026-08-27,https://socialblade.com/...

It is two columns short of doing what you have already asked it to do, and
both gaps bite at load time rather than at export time.

**`channel_handle` alone costs a unit per channel and can drop channels
silently.** `resolve_handles()` is not batchable: 1 unit each, 3,000 units at
the larger universe reading, versus zero if ids are present, since
`uploads_playlists()` batches 50 ids per call. Worse than the cost, a renamed
or vanity handle resolves to nothing and the channel leaves the universe with
no record of why — an exclusion path that appears in no registered rule.
Social Blade exposes the id in the channel URL already in `source_url`.

**A single `category` column cannot record dual membership.** Your previous
message asked that the CSV record both memberships so the deduplication is
visible rather than implied. One row per channel with one category field
cannot express "ranked in Technology and Lifestyle, assigned Technology" — it
can only show the winner, which is the implied version you asked to avoid.

Your columns work with two additions: `channel_id`, and an explicit
representation of dual-category membership.

**One row per (channel, category) membership**, with the winning assignment
repeated on every row for that channel:

    category,rank,channel_name,channel_handle,channel_id,subscribers,assigned_category,captured_at,source_url
    Technology,1,Marques Brownlee,@mkbhd,UCBJycsmduvYEL83R_U4JriQ,20100000,Technology,2026-08-27,https://socialblade.com/...
    Lifestyle,40,Marques Brownlee,@mkbhd,UCBJycsmduvYEL83R_U4JriQ,20100000,Technology,2026-08-27,https://socialblade.com/...

A channel enters the universe exactly once, through the row where `category`
equals `assigned_category`. Both memberships stay on the record, so the
deduplication is auditable from the file rather than implied by it — a reader
can see that MKBHD was also ranked in Lifestyle and that Technology won.

Two details the §3.1 replacement text should pin down, because otherwise they
are analyst discretion at load time:

- **"Highest-ranking" means the lowest rank number.** Rank 1 beats rank 40.
  Obvious, but it is the kind of thing that reads backwards to someone
  re-running this later.
- **Ties need a deterministic rule.** If a channel holds the same rank in two
  categories, something has to break it without a person choosing. Alphabetical
  by category name is arbitrary but reproducible, which is the property that
  matters.

Note also that this is the **channel's** category and it is a different
quantity from the **brand's** category in donor mapping §5.1. The channel
category defines universe membership under 3.1; the brand category drives
donor pools and the 4.4 covariate. A creator in Technology can sponsor a Food
brand. Worth keeping the two named distinctly in the schema and the code so
they are never joined by accident.

**`channel_id` (the `UC...` string) is the addition, and it is worth insisting
on.** Everything downstream keys on it:

- `uploads_playlists()` takes channel ids and batches **50 per call**, 1 unit.
- `resolve_handles()` takes handles, is **not batchable**, and costs **1 unit
  per channel**. It also silently returns nothing for a renamed or vanity
  handle, which would drop channels from the universe for a reason that is not
  in any registered rule.

At 3,000 channels that is 3,000 units spent, plus an unrecorded dropout path.
With ids present, resolution is free and total.

Social Blade exposes the id in the channel URL, so it should come out of the
same export rather than needing a second pass.

## 2. Undecided and blocking: what "top 500" means

Plan 3.1: "the top 500 US-based channels by subscriber count in the categories
Technology, Lifestyle, Food, Fitness, Gaming, and Finance."

  (a) **500 per category, 3,000 total.** Every category has depth.
  (b) **Top 500 US overall, then filtered to the six.** Reads more literally,
      but top-500 US is roughly 10M+ subscribers and is dominated by music,
      kids and entertainment. Graham Stephan (~5M) and Jeff Nippard (~4M) are
      both excluded. Finance and Fitness likely empty. Five of the seven
      channels in the probe would not survive it.

Your sample row has `rank` = 1 for Marques Brownlee **within** Technology,
which implies per-category ranking and therefore reading (a). That is
suggestive, not decisive, and 3.1 is [LOCK]. **Not assumed.**

This is the single largest open decision: it sets the universe, the quota
plan, and whether the 20-distinct-brand floor in 3.4 is reachable at all.

## 2a. Acquisition: API, not a scrape

Agreed, and nothing in this repo fetches Social Blade. I have written no
scraping code and will not.

Buying the API is the right call for the reason you give: the study's claim is
reproducibility from public sources, and a documented query with published
parameters is reproducible in a way a scrape of paginated HTML is not, quite
apart from their terms restricting it.

What I need once you have access: the endpoint, the exact query parameters
used, and the response shape. The parameters get published alongside the
snapshot so a reader can reissue the same query. I can write the loader
against the response format at that point.

## 3. Category taxonomy

Confirm Social Blade actually publishes rankings for all six names. If it has
no Finance or Fitness category, 3.1 currently points at a source that cannot
produce the sample it defines, and the category list or the source has to
change before registration. Where its taxonomy differs, the mapping from its
category names to the plan's six must be written down and frozen with the
snapshot, since it is a sample-definition decision.

## 4. Capture date, archival, and hash enforcement

One fixed date for the whole file, in `captured_at`, identical on every row.
The file is checked into the repo and archived as-is. It must not be
regenerated later: a re-pull on a different date is a different universe.

**The hash check needs building and does not exist yet.** The mechanic you
described — SHA-256 recorded in the registration alongside the plan and
mapping hashes, pipeline loads the file and fails loudly on mismatch — is what
converts "we froze it" into something a reader can verify rather than take on
trust. It is a small module (`src/snapshot.py`): load the CSV, compute the
digest, compare against a recorded constant, raise on mismatch, and expose the
parsed universe. It should refuse to run rather than warn, and the same
treatment is worth extending to the plan and donor mapping files, since all
three are hashed into the registration and all three are equally capable of
being edited after the fact.

Say the word and I will write it; it needs the real CSV or its exact column
order to be worth pinning.

## 5. Band for the reconnaissance walk

Still coupled to an unfixed decision. Plan 3.1 sets the upload band as 30 days
closing 90 days before the first outcome pull, and the pull date is not fixed.

Reconnaissance can run before that is settled, and should run on a window at
least as wide as the eventual band — wider is better, because a roster built
from more videos leaves fewer sponsors falling to tier-2 derived terms. It is
still not peeking: sponsor identity is independent of the search series.

Either fix the pull date now, which fixes the band and lets recon run on
exactly the study window, or give me a recon window and accept that the roster
is built from a superset.

## 6. Quota: recon is much cheaper than the event build

**The reconnaissance pass does not need `search.list`.** It needs outbound
domains from video descriptions, which come from the uploads walk and
`videos.list`. The paid-promotion filter is only needed for signal 1 in the
event build.

Per channel, recon costs roughly:

    uploads_playlists   0.02 units  (50 ids per call)
    walk_uploads         2-5 units  (pages from newest back to the band;
                                     more for high-volume channels)
    videos.list          ~1 unit
                        ----------
                         ~4-6 units

    500 channels    ~2,000-3,000 units   comfortably one day
    3,000 channels ~12,000-18,000 units  two days

The six-day figure applies to the event build, where 100 units and one of 100
daily search calls per channel makes the two ceilings collide. Recon is not
subject to that.

## 7. Two things the recon output will need beyond the report

Run against the 160 cached probe videos, `unmapped_domain_report` returned 68
unmapped domains. Two problems are already visible.

**The channel-count discriminator needs scale, and its first hit is a false
positive.** 67 of 68 domains appeared on exactly one channel. The only
multi-channel domain was `geni.us`, at 12 videos across 3 channels — an
affiliate link shortener, not a sponsor. At 500+ channels a real cross-channel
sponsor separates from creator-owned merch, but the top of that list will be
affiliate and streaming infrastructure. A second curated category is needed
alongside the roster: affiliate networks, link shorteners, and stream tooling
(`geni.us`, `affilimate.com`, `streamelements.com`, `tts.monster`), excluded
like the social blocklist rather than admitted as brands.

**Link shorteners mask the sponsor.** A `geni.us` or `bit.ly` link resolves to
the real advertiser only by following the redirect. Twelve videos in the probe
carry shortener links whose sponsor is unresolvable from metadata alone. Under
tier-2 attribution a shortener domain is a single unmapped domain and would
attribute as the brand "geni". That needs to be a recorded exclusion reason
rather than a silent miswrite, and the blocklist above is what prevents it.

Also note `dbrand.com` (26 videos, 1 channel) and `lttstore.com` (23 videos, 1
channel) are indistinguishable at this scale: one is a major sponsor, the other
is creator merch. Scale separates them. A sponsor exclusive to a single channel
never separates, and will need human review.

## 8. Covariate note, plan 4.4

4.4 records "creator subscriber count **at upload**". The snapshot gives
subscribers at the capture date, and the YouTube API returns only the current
count, with no history. This is the same class of limitation as the view-count
approximation in 4.3 and has no public fix. It should be stated in 4.4 the way
4.3 states its own, rather than left to be noticed later. For a 30-day band
measured 90-120 days out, snapshot subscribers are a close proxy, but the
approximation should be on the record.

---

Nothing registered. No Trends retrieval. No event dataset built.
