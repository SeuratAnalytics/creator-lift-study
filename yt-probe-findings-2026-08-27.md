# YouTube probe findings — 27 Aug 2026

`tests/test_sponsorship.py`: 11/11 pass.
Pooled probe over 7 channels drawn from the plan 3.1 categories, 30-day band
(2026-04-01 to 2026-05-01), 160 videos.
Quota: 10,000 -> 9,157 units, 92 of 100 search calls left. Ledger persists.
Per-channel results cached in `data/yt_probe_state.json`.

Run 1 used MrBeast alone and was inconclusive: not in any study category, and
its main channel promotes owned properties rather than third-party sponsors.
It produced one signalled video in fourteen and zero flagged videos, which
could not distinguish a working filter from a broken one.

---

## 1. The paid-promotion filter — **ACCEPTED AND FUNCTIONAL**

    channel            category     in band   flagged
    @GrahamStephan     Finance           35         5
    @aliabdaal         Lifestyle         16         5
    @Ludwig            Gaming            62         4
    @LinusTechTips     Technology        35         3
    @JoshuaWeissman    Food               5         1
    @mkbhd             Technology         7         0
    @JeffNippard       Fitness            0         0
                                        ---       ---
                                        160        18

`videoPaidProductPlacement=true` is honored for API-key requests. No OAuth
required. 18 flagged videos across 6 of 7 channels settles it: run 1's zero
was MrBeast, not the filter.

**Signal 1 is available and plan 3.2 stands as written.** No amendment needed.

**But the quota shape is worse than five days.** 100 search calls is the daily
cap AND costs 100 x 100 = 10,000 units, which is the entire daily allowance,
leaving nothing for the uploads walk. At ~105 units per channel all-in, the
real ceiling is ~95 channels/day, so a 500-channel universe is **six days of
retrieval, not five**. The two ceilings collide rather than stacking.

## 2. Pooled signal table

    channel            cat          vids   S2   S3  S2&S3  qual
    @GrahamStephan     Finance        35    3   16      3     5
    @JoshuaWeissman    Food            5    0    1      0     0
    @LinusTechTips     Technology     35   12   27     12    12
    @Ludwig            Gaming         62   12   24     10    12
    @aliabdaal         Lifestyle      16    1   16      1     5
    @mkbhd             Technology      7    0    5      0     0
    POOLED                           160   28   89     26    34

    qualifying under current rule : 34/160  (21.2%)
    S2 and S3 both fire           : 26/160  (16.2%)
    S2 only 2      S3 only 63

**The gap you asked for: 8 videos, 23.5% of the qualifying set, qualify only
because S1 fired.** Since the filter works, that 23.5% is retained rather than
lost, and "two of three" does not collapse to "both of two". The contingency
is resolved in the favourable direction.

---

## 3. The finding that actually threatens the sample

**Only 6 of the 34 qualifying videos resolve to a brand.** Real event yield is
**6/160 = 3.75%**, not 21.2%.

    brands resolved:  SoFi x2, Surfshark, Rocket Money, Incogni, Squarespace

    why the other 28 failed:
       9  one unrecognized domain
      17  5 to 13 unrecognized domains, not attributable
       2  no attributable sponsor link

Some of that is plan 3.3.1 working correctly — a video naming eight outbound
domains genuinely is non-attributable. But a large part is mechanical.

**`attribute_brand` matches a domain's first label against the brand name with
spaces stripped.** Domains rarely spell the brand that way, and **49 of the
100 tier A pool brands are multi-word**, so the miss rate is structural rather
than incidental.

Confirmed misses in this run's own data:

    proton.me           x2   -> pool brand 'Proton VPN'          not matched
    square.com          x1   -> pool brand 'Squarespace'         not matched
    joindeleteme.com    x1   -> pool brand 'DeleteMe'            not matched

And by inspection of the frozen pools, these would never match either:

    Private Internet Access     piavpn.com
    AG1                         drinkag1.com
    Purple Mattress             purple.com
    Away Luggage                awaytravel.com
    Public Investing            public.com
    Element Electrolytes        drinklmnt.com
    Empower Personal Dashboard  empower.com
    Cash App                    cash.app   <-- also in NON_SPONSOR_DOMAINS,
                                               so it can never fire S3 at all

The Cash App case is a direct conflict between two frozen lists: a Finance
tier A brand sits in the domain blocklist and is therefore unreachable as
either a treated brand or a donor.

**This biases the sample non-randomly.** Brands whose domain happens to equal
their name are retained; brands that market under a different domain are
dropped. That is not a property of the campaigns, it is a property of the
matcher, and it will correlate with brand type — single-word DTC names survive,
multi-word and rebranded companies do not.

**Not fixed.** The fix is a brand-to-domain map added to the frozen donor
mapping, which is a mapping amendment under its section 10, not a code change.

## 4. S3 is loose, which matters more if S2 is ever leaned on

S3 fires on 89/160 videos (55.6%), mean 4.8 domains per firing video, across
77 distinct domains. The most common are creator-owned properties and
affiliate infrastructure, not sponsors:

    lmg.gg 27, piavpn.com 26, dbrand.com 26, linustechtips.com 23,
    lttstore.com 23, affilimate.com 23, offbrand.games 15

`NON_SPONSOR_DOMAINS` covers social and platform links but not creator-owned
merch, media, or job sites. S3 is close to "has any outbound link", which is
why S3-only is 63 videos. It carries little independent information; the
qualifying decision is effectively being made by S1 and S2.

## 5. Still open: the disclosure token list

Unchanged from my last message and still unresolved. `src/sponsorship.py`
ships 11 tokens; plan 3.2, under [LOCK], enumerates 6. Now quantified pooled:

    S2 fires, code list (11 tokens): 28/160  (17.5%)
    S2 fires, PLAN list  (6 tokens): 23/160  (14.4%)
    qualifying, code tokens        : 34/160  (21.2%)
    qualifying, PLAN tokens        : 31/160  (19.4%)

Out-of-plan tokens that fired: `thanks to` on 12 videos, `thank you to` on 3.
Net effect is 3 extra qualifying events. Smaller than I expected, but it is
still a [LOCK] deviation and the code is out of step with the registered rule
until you rule one way or the other. **No change made.**

## 6. Feasibility note against plan 3.4

Extrapolating 6 attributable events per 7 channels per 30-day band to 500
channels suggests the 40-event floor is reachable. The tighter constraint is
**20 distinct brands**: this run surfaced only 5 across 160 videos. Worth
watching, and it will improve substantially if the domain-matching gap in
section 3 is closed.

Nothing registered. No Trends retrieval run. No event dataset built.
