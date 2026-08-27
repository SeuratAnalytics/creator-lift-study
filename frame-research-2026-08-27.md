# Frame research — queue item 1

Plan 3.1 names Social Blade as the source for "the top 150 US-based channels by
subscriber count in each of" Technology, Lifestyle, Food, Fitness, Gaming and
Finance. Research and prototype are the agent's; the decision is the founder's.

---

## 1. The problem, confirmed

Social Blade's YouTube top-channel rankings are organised by **YouTube's own
video category taxonomy**, which has fifteen assignable categories: Film &
Animation, Autos & Vehicles, Music, Pets & Animals, Sports, Travel & Events,
Gaming, People & Blogs, Comedy, Entertainment, News & Politics, Howto & Style,
Education, Science & Technology, Nonprofits & Activism.

Mapped against the six the plan needs:

| Plan category | YouTube taxonomy | Verdict |
|---|---|---|
| Gaming | Gaming | direct |
| Technology | Science & Technology | direct enough |
| Food | — | **absent** (cooking sits inside Howto & Style) |
| Lifestyle | — | **absent** (spread across Howto & Style and People & Blogs) |
| Fitness | — | **absent** (Sports is not fitness) |
| Finance | — | **absent** (no equivalent at all) |

Four of six cannot be sourced. This is a property of the taxonomy, not of
Social Blade's coverage, so no amount of paging their rankings produces a
Finance list.

## 2. Prototype: `channels.list` `topicDetails`

Run against the seven probe channels. **1 unit per 50 channels**, so 18 units
for a 900-channel universe — free in practice.

    @JoshuaWeissman   Food        -> Food, Lifestyle (sociology)
    @JeffNippard      Fitness     -> Health, Physical fitness, Lifestyle (sociology)
    @mkbhd            Technology  -> Technology, Lifestyle (sociology)
    @LinusTechTips    Technology  -> Technology, Lifestyle (sociology)
    @Ludwig           Gaming      -> Role-playing video game, Video game culture,
                                     Action game, Entertainment
    @aliabdaal        Lifestyle   -> Knowledge
    @GrahamStephan    Finance     -> Knowledge, Lifestyle (sociology), Society,
                                     Entertainment

**Two findings, and the second is decisive.**

**It classifies well for four categories and not at all for two.** Food,
Fitness, Technology and Gaming come back clean and specific. Finance does not:
a pure personal-finance channel returned Knowledge, Society and Entertainment
with nothing financial. Lifestyle does not either: @aliabdaal returned only
Knowledge, while "Lifestyle (sociology)" appeared on four of seven channels
spanning four different assigned categories, so it is noise rather than a
Lifestyle signal. The two categories `topicDetails` fails are two of the four
Social Blade cannot supply.

**It is lookup, not enumeration.** `channels.list` requires channel IDs. It
answers "what is this channel about" and cannot answer "which are the top 150
US Finance channels". It can verify a frame; it cannot build one.

## 3. Enumeration sources

An enumeration source must filter by niche AND country, sort or filter by
subscribers, and page through results returning channel IDs.

**ChannelCrawler** — `/v1/channels/search`. Filters on category (300+
AI-assigned topics), country, language, subscriber range, growth and activity.
Returns channel ID, name, URL, subscriber count, view count and category in one
call. Cursor pagination, 100 per page. Free preview endpoint for testing a
query before spending credits. Pricing: Starter $59/month billed annually or
$99 monthly, 2,000 search credits; Power $117/$195, 10,000 credits;
Enterprise from $500. A 900-channel frame needs roughly 900 to 3,000 credits
depending on whether a credit is a result or a query, so Starter is likely
sufficient and Power certainly is. **One month is enough — the frame is
captured once and frozen.**

**Apify "YouTube Niche Channel Finder"** — keyword-driven, capped around 100
results per run, no country filter surfaced. Cheap but does not produce a
ranked national top-150 per niche.

**Aggregator sites** (Statly, CheckTheWorth and similar) publish niche
rankings as web pages with no API and unstated methodology.

## 4. Recommendation: enumerate paid, verify free, publish both

**Stage 1, enumeration.** ChannelCrawler API, filtered `country=US` and one
category per plan category, sorted by subscribers, cursor-paginated to 150.
Record the exact query parameters for every category and publish them with the
snapshot. Cost: one month of Starter, $59 annually billed or $99 monthly.

**Stage 2, verification.** `channels.list` with `part=topicDetails,snippet,
statistics` over the enumerated IDs. 18 units. Record each channel's returned
topics, subscriber count and country **into the snapshot itself**, as published
evidence for its category assignment.

**Why a proprietary classifier is acceptable here when a proprietary Trends
index was not.** The study rejected `dataforseo_trends` because a reader must
be able to re-retrieve the outcome series and check the number. The frame is
different in kind: plan 3.1 already commits to publishing the channel snapshot
in full, hashed and frozen. A reader does not need to re-run the enumeration,
because they are handed its complete output and can inspect all 900 rows. Add
stage 2 and each row carries independent public evidence of what the channel
is. The vendor chooses the candidates; the published record lets anyone judge
the choice.

**The limitation that survives, and it is real.** `topicDetails` cannot
corroborate Finance or Lifestyle. For those two categories, assignment rests on
the vendor's classifier alone, checkable only by a reader's own inspection of
the channel list. Technology, Food, Fitness and Gaming carry machine-checkable
corroboration; Finance and Lifestyle do not.

## 5. What the founder decides

1. Accept the two-stage route and buy one month of ChannelCrawler, or name
   another source.
2. Accept that Finance and Lifestyle assignments carry no public corroboration,
   or redefine those two categories against something that does. Note that
   Finance was already the exposed category in donor mapping section 9, drawing
   tier A donors from itself alone, and it was one of only two categories to
   produce attributable events in the probe.
3. Confirm 150 per category survives contact with the source: if
   ChannelCrawler cannot return 150 US channels in a category, plan 3.1's
   shortfall rule already covers it — take all available above 50, exclude the
   category below 50 — and `src/snapshot.py` implements that today.

## 6. Separate finding: the estimation and pooling layers need R, which
neither machine has

Plan 5.3 names CausalImpact, 6.1 names `brms`, 6.2 names `metafor::rma.mv`
with `clubSandwich`. All are R.

    device VM        R not installed, no root, apt unavailable  -> cannot install
    cloud container  R not installed, root available            -> r-base installable
    device VM        pip works; numpy/pandas/scipy installed cleanly

So queue items 2, 5 and 6 cannot run where the repository lives. Two routes:
run the R layers in an environment that has R and stage data across, or
substitute Python implementations, which is a plan change to named
implementations and needs founder sign-off.

Not blocking yet: item 2's estimation runner can be written and unit-tested
against synthetic series with the interface R will call, and the plan's
specification of it is complete. Recorded now because it bears on the
environment the published study tells a reader to reproduce.

---

Sources: ChannelCrawler API and pricing pages; the YouTube video category ID
list; the `channels.list` prototype above, run 2026-08-27 for 1 quota unit.
