# Reconnaissance findings — 27 Aug 2026

Plan 3.3.2a: the roster is built by reconnaissance over the channel set before
registration. Sponsor identity is independent of the outcome data, so studying
the sampling frame is not peeking.

**857 channels walked, 59,034 videos in band, 1,939 unmapped domains.**
Band 2026-05-27 to 2026-08-27. Cost 4,661 of 10,000 daily units, no
`search.list`. Output: `data/recon_unmapped_domains.json`.

Of 898 snapshot channels, 30 had no resolvable uploads playlist and 9 errored,
leaving 857. Those 39 are candidates for plan 3.3.4 at event-build time.

---

## The cross-channel discriminator works

| domains appearing on | count | share |
|---|---|---|
| 1 channel | 1,605 | 83% |
| 2 channels | 197 | 10% |
| 3-5 channels | 110 | 6% |
| 6-19 channels | 22 | 1% |
| 20+ channels | 5 | 0.3% |

The seven-channel probe could not separate a sponsor from creator merch
because almost everything appeared once. At 857 channels the tail collapses:
only 27 domains appear on six or more channels, and they sort cleanly into
three kinds. This is what the roster pass was for.

## What the top of the ranking actually contained

Not sponsors. **The strongest signals were missing blocklist entries.**

    snapchat.com   1,722 videos / 23 channels
    t.me             880 / 32
    yt.link          121 / 40
    google.com       341 / 25
    goo.gl           709 / 19

`snapchat.com` led the entire unmapped ranking. `yt.link` appeared on more
channels than any other domain in the corpus. Under tier-2 attribution that
would have entered the sample as the brand **"yt"**, on 40 channels.

Three kinds, triaged:

**Platform and social** — added to `NON_SPONSOR_DOMAINS` (now 42):
snapchat, t.me, telegram, whatsapp, pinterest, google, roblox, steampowered,
creativecommons, curseforge, epicgames, playstation, xbox, nintendo.

**Shorteners and infrastructure** — added to `LINK_INFRASTRUCTURE` (now 53):
yt.link, goo.gl, apple.co, a.co, onelink.me, magik.ly, cnb.cx, ter.li,
bit.do, spoti.fi, nbcnews.to.

Both changes only ever *remove* an attribution, so both are conservative.
Integrity re-checked in all three directions: no domain now sits in two of
{roster, social blocklist, infrastructure}.

**Genuine cross-channel sponsors** — roster candidates, listed below.

## Roster candidates

Domains on six or more channels that are neither platform nor infrastructure:

    epidemicsound.com   906 videos / 21 channels
    skool.com           520 / 9
    betterhelp.com      225 / 9
    steampowered.com     -- reclassified as platform
    webull.com          151 / 7
    whatnot.com          37 / 15
    zocdoc.com           22 / 10
    saily.com            17 / 10
    capcut.com           18 / 8
    accio.com             9 / 7

These are recognisable creator sponsors and the pattern fits: many channels,
moderate video counts, no relationship to the channels' own properties.
`webull.com` was already flagged in the probe as a real sponsor absent from
the pools.

**Not merged into the roster yet.** Adding a domain changes it from a tier-2
attribution judged by its label to a tier-1 attribution judged by its brand
name, which changes whether the 3.3.3 word screen removes it. That is a change
to which events enter the sample, so it is staged here for the pre-registration
review rather than applied silently.

## Single-channel domains stay ambiguous, as expected

`bloomberg.com` at 3,175 videos across 3 channels is a news publisher citing
itself. `ramsey.solutions`, `zander.com`, `churchillmortgage.com` and
`chministries.org` all appear on exactly 2 channels at exactly 528 videos,
which is the signature of one media operation's own family of properties
rather than four independent sponsors.

No mechanical rule separates these from a genuine single-channel sponsorship,
and the plan does not ask for one: an unrecognised single domain still
attributes at tier 2 and is then screened by the word list and the 3.3.5
floors. The 1,605 single-channel domains are left alone deliberately.
