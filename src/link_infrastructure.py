"""Affiliate networks, link shorteners, and streaming tooling. Frozen list.

Why this is separate from the social blocklist in `sponsorship.py`.

A social link is not a sponsor and never was. These fail differently: a
shortener **conceals** a sponsor. `geni.us/abc` redirects to a real advertiser,
and resolving it needs a network call whose destination can change after the
fact, so the sponsor is not recoverable from the metadata the study commits to.
Under tier-2 attribution a single shortener domain would otherwise be the one
unmapped domain on the video and would attribute as the brand `geni`, putting a
link-shortening company into the sample as an advertiser.

They also break the discriminator the roster reconnaissance depends on. That
pass separates sponsors from creator-owned merch by cross-channel frequency: a
real sponsor appears across many channels, a merch store on one. Affiliate and
streaming infrastructure appears on more channels than any sponsor, so it
dominates the top of that ranking and would be read as the strongest sponsor
signal in the corpus. In the seven-channel probe the ONLY multi-channel
unmapped domain was `geni.us`, at 12 videos across 3 channels, and it is not a
sponsor.

Effect on the sample: a video whose sole outbound link is infrastructure has no
attributable sponsor, fails signal 3, and is logged. That is the correct
outcome — the sponsor genuinely is not identifiable from the description — but
it is a real exclusion and is recorded as one rather than being attributed to
a made-up brand.

PROVISIONAL. Seeded from domains directly observed in the seven-channel probe
plus the widely-used shorteners in the same families. The reconnaissance pass
over the full channel set will surface more, and the list is completed from
that output before the roster is frozen.
"""

from __future__ import annotations

# Link shorteners and redirectors. These conceal the destination.
SHORTENERS = {
    "geni.us", "bit.ly", "amzn.to", "tinyurl.com", "ow.ly", "buff.ly",
    "rb.gy", "t.co", "shorturl.at", "cutt.ly", "lnk.to", "fanlink.to",
    "smarturl.it", "trib.al", "shop.link", "linkto.hn",
    # From reconnaissance. yt.link topped the cross-channel ranking at 40
    # channels, which under tier-2 attribution would have entered the sample
    # as the brand "yt".
    "yt.link", "goo.gl", "apple.co", "a.co", "onelink.me", "magik.ly",
    "cnb.cx", "ter.li", "bit.do", "spoti.fi", "nbcnews.to",
    # from the pre-freeze check: family variants of already-listed
    # infrastructure. urlgeni.us is geni.us; shopltk.com is the LTK affiliate
    # storefront alongside ltk.app.
    "urlgeni.us", "shopltk.com",
}

# Affiliate networks and link-monetisation platforms. The destination is a
# merchant chosen per click, not a sponsor of the video.
AFFILIATE = {
    "affilimate.com", "howl.link", "shopmy.us", "ltk.app", "liketoknow.it",
    "rstyle.me", "shareasale.com", "impact.com", "awin1.com", "cj.com",
    "rakuten.com", "skimresources.com", "viglink.com", "magiclinks.com",
    "genius.link", "pxf.io", "sjv.io", "prf.hn",
}

# Streaming and creator tooling. Appears on many channels, sponsors none of them.
CREATOR_TOOLING = {
    "streamelements.com", "tts.monster", "streamlabs.com", "nightbot.tv",
    "restream.io", "throne.com", "streamloots.com", "muxy.io",
}

LINK_INFRASTRUCTURE = SHORTENERS | AFFILIATE | CREATOR_TOOLING


def is_infrastructure(domain: str) -> bool:
    return domain in LINK_INFRASTRUCTURE


def check_against_roster(roster_domains: set[str]) -> list[str]:
    """No domain may be both a sponsor and infrastructure.

    The same integrity condition the roster enforces against the social
    blocklist: a domain in both lists makes the brand unreachable while leaving
    it in the pools, which is how Cash App became structurally invisible.
    """
    return sorted(LINK_INFRASTRUCTURE & roster_domains)
