# Donor Term Mapping

**Companion to:** Pre-Analysis Plan v1.0, section 5.2
**Status:** DRAFT. Must be frozen and published before any outcome data is retrieved.
**Version:** 1.8

---

## 1. What this document is

Section 5.2 of the pre-analysis plan requires that the candidate donor pool for every event come from a mapping written and frozen before any data pull. This is that mapping.

It exists because donor selection is the largest single researcher degree of freedom in a synthetic-counterfactual design. An analyst who can choose control series after seeing the outcome can produce almost any lift number and justify each choice. Freezing the candidate set in advance, publicly, removes that lever.

At runtime the pipeline does not choose donors. It draws candidates from this file, applies the mechanical selection rule in section 4, and records what was selected.

---

## 2. The design tension

Donors have to satisfy two requirements that pull against each other.

**They must be correlated with the brand's search series in the pre-period.** A donor that does not track the brand contributes nothing to the counterfactual forecast, and a model built from uncorrelated donors will produce a flat, uninformative prediction with wide intervals.

**They must not respond to the intervention.** This is the assumption the CausalImpact method depends on most, and the one its own documentation flags as most often violated. A donor that rises because of the campaign gets absorbed into the counterfactual, which then rises too, and the estimated lift shrinks toward zero.

The problem is that these requirements are inversely related. The series most correlated with a brand's demand is the category term, and the category term is the single most likely thing to be contaminated. If a creator promotes a mattress brand and some viewers respond by searching "best mattress" rather than the brand name, the category series carries part of the treatment effect.

This mapping resolves the tension by tiering candidates by contamination risk and biasing the pool toward the tier that is well correlated for structural reasons rather than behavioral ones.

---

## 3. Donor tiers

**Tier A. Competitor brand terms. Primary donor class.**

Other brands in the same category share seasonality, share category-level demand cycles, and share macro shopping patterns. That gives real correlation. But a viewer who watches a sponsored segment for brand X does not typically respond by searching for competitor Y, so the contamination path is weak.

This is the preferred tier and the pool is weighted toward it.

The exception is competitive spillover in categories where the creator segment prompts comparison shopping. This is why tier A candidates are excluded when the competitor has its own overlapping candidate event, per plan section 5.2.

**Tier B. Category demand terms. Included, capped at three, founder-ratified.**

Generic category searches. Strong correlation, meaningful contamination risk. Retained because excluding them entirely would leave some categories with too few viable donors, but they are capped: **no more than three tier B terms may enter any single event's final donor set**, even if more clear the correlation threshold.

The placebo-in-units test in plan section 8.2 is the check on whether this cap is sufficient. If tier B terms show systematic lift across events, the cap is too loose and the study reports that.

**The cap of three is ratified rather than merely inherited.** Loosening it was considered and declined. The tradeoff runs in both directions: a looser cap admits more of the tier most likely to carry part of the campaign's own effect, which biases estimates toward zero as the counterfactual absorbs lift, while a tighter cap starves pools that must then clear the adequacy gate in plan section 5.2a at 0.60 out-of-sample R². Three is retained because the bias it guards against operates on the estimate itself, where the starvation it risks operates on sample size, which the frame extension in plan section 3.1 addresses by other means.

**Tier C. General control series. Diagnostic, not primarily donors.**

Five fixed high-volume utility searches, included in every event's candidate set regardless of category. They have realistic time-series structure and no plausible exposure to any consumer campaign. They will rarely clear the correlation threshold and so will rarely be selected as donors. Their purpose is the placebo-in-units test.

---

## 4. Selection rule (restated from plan section 5.2)

For each event:

1. Assemble candidates: the tier A pools for the brand's own category **and all categories adjacent to it per section 5.2**, minus the brand itself, minus any competitor with an overlapping candidate event; plus the tier B terms for the brand's own category only; plus all five tier C series.
2. Compute correlation with the brand series **on pre-period data only**.
3. Retain all candidates with correlation above 0.3.
4. Cap tier B at three.
5. Take the ten highest-correlated remaining candidates.
6. If fewer than three donors qualify, exclude the event and record the exclusion.

No donor is selected, dropped, or substituted by inspection at any point.

---

## 5. Category assignment and adjacency

Two different things are being decided here and they were conflated in v1.0. They are now separate.

### 5.1 Outcome-side assignment (exclusive)

Every brand is assigned to exactly one category. This assignment is what plan section 4.4 records as a covariate, and each event is one row, so it has to be single-valued. Assignments are fixed in this file and do not vary by event.

Where a brand plausibly fits two categories, the assignment is recorded in section 6 with a one-line reason.

### 5.2 Donor-side pools (non-exclusive, adjacency-based)

Nothing about a donor requires it to come from the treated brand's own category. A donor is a series that tracks the brand's demand in the pre-period without responding to the campaign, and the categories consumer brands fall into are not clean partitions of demand.

Electrolyte powders, protein products, and functional beverages sit across the Food and Fitness line by their nature. A fitness supplement brand's search demand plausibly co-moves with both supplement competitors and beverage competitors. Forcing a single-category donor pool discards half the useful controls for no methodological gain.

Each category therefore declares its adjacent categories, and an event's tier A candidate pool is drawn from **its own category plus all adjacent ones.**

**Adjacency graph:**

| Category | Draws tier A candidates from |
|---|---|
| Technology | Technology, Gaming |
| Gaming | Gaming, Technology |
| Food | Food, Fitness, Fashion |
| Fitness | Fitness, Food |
| Fashion | Fashion, Food |
| Finance | Finance only |

Technology and Gaming share peripherals, audio, and privacy software, which are advertised through creators in near-identical form. Food, Fitness, and Fashion share the direct-to-consumer consumables and apparel overlap. Finance stands alone: fintech search demand is driven by rate cycles, tax season, and market events that have no counterpart in the other categories, and a finance brand is poorly served by donors drawn from consumer goods.

Tier B category terms remain **own-category only.** They are the contaminated tier and widening them would compound the risk the tier B cap exists to contain.

### 5.3 Why widening is safe

Two mechanisms already in the selection rule contain the added candidates.

The correlation threshold filters. An adjacent-category donor that does not actually track the brand in the pre-period never enters the final set, so widening the pool adds options rather than noise.

The overlapping-campaign exclusion applies across the widened pool exactly as it does within a category. Drawing Food brands into a Fitness event's candidates does not draw in Food brands running their own campaigns in the same window.

The cost is that more candidates are screened per event, which means more retrieval. Given the cost sizing this is immaterial.

Widening also directly mitigates the tier A pool-collapse risk described in section 9, which was the most likely way this mapping would have needed rebuilding after the smoke test.

---

## 6. The mapping

### 6.1 Technology

**Tier B category terms:** vpn, password manager, noise cancelling headphones, mechanical keyboard, data removal service

**Tier A competitor pool:** NordVPN, ExpressVPN, Surfshark, Proton VPN, Private Internet Access, 1Password, Dashlane, Keeper Security, Incogni, Aura, DeleteMe, Anker, Soundcore, Raycon, Skullcandy, Setapp, Notion, Squarespace, Shopify

### 6.2 Fashion

**Tier B category terms:** travel backpack, mens shorts, minimalist wallet, subscription box, sunglasses

**Tier A competitor pool:** Vuori, Quince, Rhone, Public Rec, Cuts Clothing, True Classic, Ridge Wallet, Bespoke Post, Away Luggage, Nomatic, Tecovas, Allbirds, Bombas, Mack Weldon, Huckberry, Article, Brooklinen, Helix Sleep, Purple Mattress, Casper

### 6.3 Food

**Tier B category terms:** meal kit delivery, protein bar, prebiotic soda, coffee subscription, energy drink

**Tier A competitor pool:** HelloFresh, Factor Meals, Blue Apron, Home Chef, Green Chef, Olipop, Poppi, Magic Spoon, Javy Coffee, Trade Coffee, Liquid IV, Element Electrolytes, Fly By Jing, Omsom, David Protein, Chomps, Graza, Kettle and Fire

### 6.4 Fitness

**Tier B category terms:** creatine monohydrate, whey protein powder, home gym equipment, workout app, electrolyte powder

**Tier A competitor pool:** AG1, Legion Athletics, Transparent Labs, Ryse Supplements, Gorilla Mind, Bucked Up, Ladder Sport, Whoop, Oura Ring, Hydrow, Tonal, Tempo Fitness, Future Fitness, Caliber, Momentous

*AG1 outcome-side assignment: Fitness, on the basis that its search demand tracks supplement rather than beverage cycles. Under section 5.2 this affects only the recorded covariate. Its donor candidates are drawn from Fitness and Food together, so the assignment does not cost it beverage-side controls.*

### 6.5 Gaming

**Tier B category terms:** gaming mouse, gaming chair, mobile rpg, game capture card, stream deck

**Tier A competitor pool:** Raid Shadow Legends, Rise of Kingdoms, State of Survival, Call of Dragons, Opera GX, Secretlab, Razer, Logitech G, Elgato, Displate, G Fuel, Gamer Supps, Backbone

### 6.6 Finance

**Tier B category terms:** budgeting app, high yield savings account, tax filing software, credit score check, brokerage account

**Tier A competitor pool:** Chime, Cash App, SoFi, Robinhood, Public Investing, M1 Finance, Acorns, Stash, Rocket Money, Credit Karma, Wealthfront, Betterment, Empower Personal Dashboard, Copilot Money, Monarch Money

---

## 7. Tier C general control series (fixed, all events)

1. weather forecast
2. sudoku
3. crossword puzzle
4. dmv hours
5. post office near me

High volume, real seasonal and weekday structure, no plausible exposure to creator advertising in any category.

---

## 8. Considered and rejected

**Same brand, non-US geography.** A standard synthetic-control move is to use the treated unit in an unexposed region as its own control. Rejected because YouTube creator audiences are distributed by interest rather than geography, so a US-targeted sponsorship still reaches viewers abroad. Exposure is not cleanly separable by region, which is the same reason geo-holdouts do not work in this channel.

**Retail and marketplace terms** such as "amazon mattress." Rejected as tier B rather than added as a separate tier, because they carry the same contamination path as category terms without adding independent information.

**Brand plus modifier terms** such as "brand review" or "brand discount code." Rejected as donors and noted here because they are part of the treatment response, not controls. They would absorb lift directly.

**Google Trends related-queries output as a donor source.** Rejected because it is generated per query at runtime and would make the donor pool data-dependent, reintroducing exactly the degree of freedom this document exists to remove.

---

## 9. Known weaknesses

**The confounder donors cannot fix.** If the advertiser was simultaneously running television, podcast, or paid social campaigns, the brand's search series carries those effects too, and no donor drawn from other brands will absorb them. This is unobserved confounding at the event level. The defenses are indirect: the placebo-in-time test will reveal whether the brand's series routinely jumps for reasons unrelated to creator uploads, and pooling across many brands means a confounder would have to be correlated with creator upload timing across the whole sample to survive. Neither defense is complete and the published study should say so.

**Category concentration.** Several categories are dominated by a handful of brands that all advertise heavily through creators. If most tier A candidates for an event are excluded for having overlapping campaigns, the pool collapses toward tier B and contamination risk rises. Adjacency pooling under section 5.2 is the primary mitigation and materially widens every category except Finance. **This remains the first thing to measure in the trial-credit smoke test.** Finance is the exposed case, since it draws from itself alone: if Finance tier A pools routinely fall below three viable candidates, either Finance is dropped from the study or its pool is widened before freezing, and the choice is recorded here.

**Brand term ambiguity.** Several pool entries are common words in other contexts, including Public, Stash, Article, Future, and Purple. Plan section 3.3.3 excludes ambiguous terms for treated brands. The same judgment must be applied to donors, using Trends topic entities where available rather than raw strings. Where no entity exists and the string is ambiguous, the donor is dropped from the pool and the drop is recorded.

---

## 9a. Brand-to-domain map (added v1.2)

Signal 3 of plan section 3.2 requires a link attributable to a single
identifiable brand. Attribution was originally performed by comparing a
domain's first label against the brand name with spaces removed. Roughly half
the tier A entries in this mapping are multi-word, and domains rarely spell
brands that way, so the miss rate was structural.

The consequence is a biased sample rather than a small one. A brand whose
domain equals its name is retained; a brand marketing under a different domain
is dropped. That distinction correlates with brand type, single-word direct-to-
consumer names surviving where multi-word and rebranded companies do not, and
it is a property of the matcher rather than of the campaigns being measured.

`src/brand_domains.py` therefore holds an explicit brand-to-domain map, frozen
with this document and published alongside it. It covers 100 brands and 124
domains, including alternates where a brand routes sponsor links through a
campaign domain. Adding an entry once the outcome window is open is an
amendment under section 10.

Two integrity conditions are enforced in code and tested. No domain may be
claimed by two brands, or attribution is ambiguous. And no domain in the map
may also appear in the sponsor-link blocklist: `cash.app` sat in both, which
made Cash App unreachable as either a treated brand or a donor while remaining
in the Finance tier A pool.

## 9c. Roster construction rule (added v1.5)

Reconnaissance surfaces far more sponsor domains than the roster was seeded
with, and admitting them one batch at a time by judgment would make the
sample depend on who reviewed which list. The procedure below is mechanical
and is applied without further approval.

**Why an entry matters.** Adding a domain to the roster moves it from tier-2
label attribution to tier-1 brand attribution, and the difference is the term
sent to Trends. A derived label such as `epidemicsound` is not a string anyone
searches, so it fails the volume and missingness floors in plan section 3.3.5
and the event is excluded as too small to measure. The brand's actual name is
the query people type. The roster entry is therefore the difference between a
real campaign entering the sample and being discarded for a reason that is an
artifact of how its domain is spelled.

**The cross-channel threshold.** A domain observed on **six or more distinct
channels** in the reconnaissance corpus is a sponsor candidate. The
discriminator works because creator-owned property is single-channel by
construction: at 857 channels, 83% of observed domains appeared on exactly one
channel and only 27 crossed six. The threshold is fixed here rather than tuned
per batch. Domains below it remain tier-2 and are attributed by label.

**The canonical name is taken from the corpus, not supplied.** For each
candidate, the brand name is extracted from the disclosure text adjacent to
the link in the video descriptions where it appears, which is where creators
render the name as the advertiser presents it. Where the corpus yields more
than one rendering, the most frequent is used and the alternatives are
recorded. A name that cannot be sourced from the corpus is not invented: the
domain stays tier-2 and the failure is logged.

**Order.** Blocklist membership is decided before roster candidacy. A domain
that is social, affiliate, shortener, streaming infrastructure or
channel-owned is never a sponsor candidate however many channels carry it.
The reconnaissance corpus made this concrete: `yt.link` appeared on 40
channels, more than any genuine sponsor, and would otherwise have entered the
sample as the brand `yt`.

**Publication.** The roster, the reconnaissance domain ranking that produced
it, and the name-extraction evidence for every entry are published together,
so a reader can see which domains cleared the threshold and how each name was
derived.

## 9b. Affiliate and shortener exclusions (added v1.3)

A second frozen list sits alongside the sponsor roster, held separately from
the social blocklist because its entries fail for a different reason. A social
link is not a sponsor; a link shortener conceals one. `geni.us` resolves to a
real advertiser only by following the redirect, which metadata alone cannot do,
so under tier-2 attribution it would be written into the sample as the brand
"geni" and then measured as one.

Reconnaissance also found that affiliate and streaming infrastructure dominates
the cross-channel frequency ranking, which is otherwise the only mechanical
discriminator between a genuine sponsor and creator-owned merch. Excluding
these is what allows that signal to function at scale.

The list lives in `src/sponsorship.py` as `AFFILIATE_AND_SHORTENER_DOMAINS`,
is frozen with this document, and is tested to be disjoint from both the social
blocklist and the sponsor roster. A video whose only outbound link is a
shortener is recorded as non-attributable with the reason stated, not dropped
silently.

## 10. Freeze

Once registered alongside the pre-analysis plan, this file does not change for the duration of the study. Any change is a plan amendment under section 12 of the pre-analysis plan and must be documented in the published deviations section.

**Pre-freeze checklist:**

- [x] Smoke test run against trial credit; volume floor and cross-pull variance confirmed on real terms
- [x] Trends entity resolution: withdrawn in plan v1.2 as unimplementable through the retrieval route. The work it was meant to do is done by the frozen word list in 3.3.3 and the volume and missingness floors in 3.3.5.
- [x] Tier B cap of three ratified (section 3)
- [x] Both founders reviewed and accepted the adjacency graph in section 5.2 (2026-08-28)
- [x] Finance tier A pool viability confirmed against the live sample
- [x] Sponsor roster reviewed and extended under section 9c to 109 brands across 133 domains, disjoint from both blocklists
- [x] File hashed; hash recorded in the registration alongside the plan, snapshot and word list
