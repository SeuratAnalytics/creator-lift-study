"""Sponsorship signal detection, plan section 3.2.

A video is a candidate event if at least two of three signals fire:

  S1  YouTube's creator-declared paid-promotion flag
  S2  a disclosure token in the title or description
  S3  a branded tracking link or discount code attributable to one brand

Which signals fired is recorded per video, not just the boolean. Two reasons.
The published sample needs to show how each event qualified so a reader can
audit the rule rather than trust it. And if S1 turns out to be unavailable
(see youtube.py: the flag is owner-only and the search filter may be refused
for API-key requests), the recorded per-signal detail is what lets us see how
much of the sample rested on it before deciding what to amend.

Nothing here infers a brand that is not named in the video's own metadata.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import urlparse

from .link_infrastructure import is_infrastructure

# Disclosure tokens. This list is fixed by pre-analysis plan section 3.2,
# which is under [LOCK]. It is SIX entries and must not be extended here.
# Adding tokens in code would widen the sample beyond the registered rule
# while leaving the registered document unchanged, which is the drift the
# pre-registration exists to prevent. Any change is a plan amendment.
DISCLOSURE_LITERALS = [
    "#ad",
    "#sponsored",
    "#paidpartnership",
    "paid promotion",
    "sponsored by",
]

# The plan's sixth entry is "thanks to [brand] for sponsoring". That is a
# pattern with a placeholder, not a substring, and the two are not close:
# a bare "thanks to" fires on "thanks to everyone for watching", which is
# not a disclosure of anything. The bracketed slot is implemented as a
# bounded span so the phrase must actually close with "for sponsoring".
THANKS_PATTERN = re.compile(
    r"thanks?\s+(?:you\s+)?to\s+.{1,40}?\s+for\s+sponsor", re.IGNORECASE | re.DOTALL
)

# Domains that appear in nearly every creator description and never indicate
# a sponsorship. Excluded before link-based brand attribution.
#
# Social and platform links only. Shorteners, affiliate networks and creator
# tooling live in link_infrastructure.py: they fail for a different reason (a
# shortener conceals a sponsor rather than not being one) and one domain
# belongs to exactly one list, so neither can quietly diverge from the other.
NON_SPONSOR_DOMAINS = {
    "youtube.com", "youtu.be", "instagram.com", "twitter.com", "x.com",
    "tiktok.com", "facebook.com", "patreon.com", "discord.gg", "discord.com",
    "twitch.tv", "reddit.com", "linkedin.com", "spotify.com", "apple.com",
    "podcasts.apple.com", "amazon.com", "linktr.ee", "beacons.ai",
    "github.com", "threads.net", "bsky.app", "substack.com",
    "gmail.com", "paypal.com", "venmo.com", "ko-fi.com",
    # Added from reconnaissance over 857 channels / 59,034 videos. Each
    # appeared on many channels as a creator's own social or platform link.
    # snapchat.com led the entire unmapped ranking at 1,722 videos across 23
    # channels, which is what a missing blocklist entry looks like rather than
    # what a sponsor looks like.
    "snapchat.com", "t.me", "telegram.me", "whatsapp.com", "pinterest.com",
    "google.com", "roblox.com", "steampowered.com", "creativecommons.org",
    "curseforge.com", "epicgames.com", "playstation.com", "xbox.com",
    "nintendo.com", "twitter.com", "vm.tiktok.com",
    # from the pre-freeze check: discord.com and discord.gg were blocked but
    # the app domain was not, so Discord entered as the brand "discordapp"
    "discordapp.com",
}

# The trigger phrase is matched case-insensitively; the code itself is matched
# case-SENSITIVELY against the original text and must be uppercase.
#
# This is deliberate. Uppercasing the description first would make "use code
# below" capture BELOW, and "check the code section" capture SECTION, firing
# signal 3 on videos with no sponsorship at all. Real promo codes are written
# in caps, and requiring that in the original text is what separates them from
# ordinary prose following the word "code".
DISCOUNT_CODE = re.compile(
    r"\b(?i:(?:use\s+)?(?:promo\s+|discount\s+|coupon\s+)?code)\s+[\"']?"
    r"([A-Z0-9][A-Z0-9\-]{2,20})\b"
)
URL = re.compile(r"https?://[^\s<>\"')\]]+", re.IGNORECASE)


@dataclass
class SignalEvidence:
    """What actually fired, kept for the published audit trail."""

    s1_paid_flag: bool = False
    s2_tokens: list[str] = field(default_factory=list)
    s3_domains: list[str] = field(default_factory=list)
    s3_codes: list[str] = field(default_factory=list)
    s3_brand: str | None = None
    s3_term: str | None = None
    s3_source: str = ""
    s3_reason: str = ""

    @property
    def s2(self) -> bool:
        return bool(self.s2_tokens)

    @property
    def s3(self) -> bool:
        """Plan 3.2 signal 3: "a branded tracking link or discount code
        ATTRIBUTABLE TO A SINGLE IDENTIFIABLE BRAND".

        The attribution clause is part of the signal, not a later stage. An
        earlier implementation fired this on any non-social outbound domain,
        which made it fire on more than half of all videos and reduced it to
        "has any outbound link" -- creator merch stores, affiliate
        infrastructure, and job boards all qualified. It carried almost no
        independent information, so the qualifying decision was effectively
        being made by signals 1 and 2 alone.

        Requiring attribution restores the signal the plan describes. A
        discount code alone still fires it, since a code is by construction
        specific to one advertiser."""
        return bool(self.s3_brand or self.s3_codes)

    @property
    def count(self) -> int:
        return sum([self.s1_paid_flag, self.s2, self.s3])

    @property
    def qualifies(self) -> bool:
        return self.count >= 2

    def as_dict(self) -> dict:
        return {
            "s1_paid_flag": self.s1_paid_flag,
            "s2_tokens": self.s2_tokens,
            "s3_domains": self.s3_domains,
            "s3_codes": self.s3_codes,
            "s3_brand": self.s3_brand,
            "s3_term": self.s3_term,
            "s3_source": self.s3_source,
            "s3_reason": self.s3_reason,
            "signal_count": self.count,
            "qualifies": self.qualifies,
        }


def registrable_domain(url: str) -> str | None:
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return None
    if not host:
        return None
    host = host.removeprefix("www.")
    parts = host.split(".")
    if len(parts) >= 3 and parts[-2] in {"co", "com", "org", "net", "ac"}:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def normalise_identity(s: str) -> str:
    return "".join(c for c in (s or "").lower() if c.isalnum())


def is_creator_owned(domain: str, channel_handle: str, channel_name: str = "",
                     snapshot_identities: set[str] | None = None) -> bool:
    """Is this domain the channel's own property rather than a sponsor?

    PROVISIONAL, see PROPOSED-AMENDMENTS.md. Tier-2 attribution resolves a
    single unmapped domain to the brand named by its label, which admits a
    creator's own site as a sponsor of their own video. In the probe corpus
    `ludwig.gg` on @Ludwig produced 8 of 21 resolved events, 38% of the sample,
    from a domain nobody paid for.

    The test is deliberately narrow: the domain's label must equal the channel
    handle or the channel name with non-alphanumerics removed. It does not
    guess from substrings, so `lttstore.com` on @LinusTechTips is NOT caught —
    a broader rule would start excluding real sponsors whose name resembles a
    creator's, and the reconnaissance roster is the mechanism meant to resolve
    those.
    """
    label = domain.split(".")[0].lower()
    norm = normalise_identity
    ids = {norm(channel_handle), norm(channel_name)} - {""}
    if not label:
        return False
    if label in ids:
        return True

    # Match against EVERY channel in the snapshot, not only the uploader.
    # grahamstephan.com arriving via @thegrahamstephanshow is the general case
    # of a creator cross-promoting their own properties, and the snapshot
    # already holds every handle and name. Exact match only here: containment
    # against 1,800 channel identities would start removing real sponsors whose
    # names merely resemble somebody's channel.
    if snapshot_identities and label in snapshot_identities:
        return True

    if not ids:
        return False
    # Containment, added after the pre-freeze check found grahamstephan.com
    # entering the sample as a sponsor via @thegrahamstephanshow -- a creator's
    # second channel promoting his own site. Exact matching caught
    # @grahamstephan and missed it.
    #
    # The label must be contained in the channel identity, not the reverse, and
    # must be at least 8 characters: "tech" inside "techlinked" would exclude a
    # real sponsor, whereas a label this long coinciding with a creator's name
    # is almost always that creator's own property. Errs toward removing
    # events, never toward admitting them.
    return len(label) >= 8 and any(label in i for i in ids)


def detect(
    title: str,
    description: str,
    paid_flag: bool = False,
    domain_index: dict[str, str] | None = None,
    channel_handle: str = "",
    channel_name: str = "",
    snapshot_identities: set[str] | None = None,
) -> SignalEvidence:
    """Apply the three signals to one video's public metadata."""
    ev = SignalEvidence(s1_paid_flag=bool(paid_flag))
    haystack = f"{title}\n{description}".lower()

    ev.s2_tokens = [t for t in DISCLOSURE_LITERALS if t in haystack]
    if THANKS_PATTERN.search(f"{title}\n{description}"):
        ev.s2_tokens.append("thanks to [brand] for sponsoring")

    seen: list[str] = []
    for raw in URL.findall(description or ""):
        dom = registrable_domain(raw)
        if (dom and dom not in NON_SPONSOR_DOMAINS
                and not is_infrastructure(dom) and dom not in seen):
            seen.append(dom)
    ev.s3_domains = seen

    ev.s3_codes = sorted(set(DISCOUNT_CODE.findall(description or "")))

    if domain_index is None:
        from .brand_domains import domain_index as _idx
        domain_index = _idx()

    # Attribution, in two tiers.
    #
    # Tier 1: the frozen sponsor roster. A roster hit wins even when other
    # unmapped domains are present, because creator descriptions routinely
    # carry merch stores, job boards, and affiliate infrastructure alongside
    # the sponsor. Requiring a clean single domain would discard exactly the
    # videos of the largest channels, whose descriptions are longest.
    #
    # Tier 2: a single unmapped domain, with the brand term derived from the
    # domain's first label. This is what keeps the sample faithful to plan
    # 3.1, which defines candidate events as every signalled video, not every
    # signalled video whose sponsor appears on a list written for another
    # purpose. A derived term that is not a real searchable brand does not
    # survive: plan 3.3.3 screens common words and plan 3.3.5's volume and
    # missingness floors remove terms that do not resolve in Trends.
    matched = []
    for dom in ev.s3_domains:
        brand = domain_index.get(dom)
        if brand and brand not in matched:
            matched.append(brand)

    if len(matched) == 1:
        ev.s3_brand = matched[0]
        ev.s3_term = matched[0]
        ev.s3_source = "frozen roster"
        ev.s3_reason = "single roster brand"
    elif len(matched) > 1:
        ev.s3_reason = f"multiple roster sponsors ({', '.join(matched)}), plan 3.3.1"
    else:
        unmapped = [d for d in ev.s3_domains]
        if len(unmapped) == 1:
            if is_creator_owned(unmapped[0], channel_handle, channel_name,
                                snapshot_identities):
                ev.s3_reason = (
                    f"sole domain {unmapped[0]} is the channel's own property, "
                    "not a sponsor"
                )
            else:
                ev.s3_brand = unmapped[0]
                ev.s3_term = unmapped[0].split(".")[0]
                ev.s3_source = "domain label"
                ev.s3_reason = "single unmapped sponsor domain"
        elif unmapped:
            ev.s3_reason = (
                f"{len(unmapped)} unmapped domains, none on the roster; "
                "not attributable under plan 3.3.1"
            )
        else:
            ev.s3_reason = "no outbound domains"
    return ev


def attribute_brand(ev: SignalEvidence) -> tuple[str | None, str]:
    """Return the sponsoring brand resolved during detection, or decline.

    Attribution happens inside detect() because plan 3.2 makes it part of
    signal 3 rather than a downstream step. This wrapper is kept so callers
    read the intent, and because a None brand is a rule outcome to be logged,
    not a pipeline failure to be worked around.
    """
    return ev.s3_brand, ev.s3_reason
