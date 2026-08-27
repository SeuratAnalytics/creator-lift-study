"""Brand-to-domain map. Frozen alongside the donor mapping.

Why this exists.

Signal 3 in plan 3.2 requires a link "attributable to a single identifiable
brand". Attribution was implemented by comparing a domain's first label to
the brand name with spaces removed. Domains rarely spell brands that way, and
roughly half the tier A pool entries are multi-word, so the miss rate was
structural rather than incidental.

The consequence is not a smaller sample, it is a BIASED one. A brand whose
domain happens to equal its name is retained; a brand that markets under a
different domain is dropped. That correlates with brand type: single-word DTC
names survive, multi-word and rebranded companies do not. Nothing about that
distinction is a property of the campaigns being measured, so allowing it to
determine sample membership would let the matcher, rather than the rule,
decide what the study is about.

This map is therefore part of the frozen specification, not an implementation
detail. It is published with the donor mapping, and adding an entry after the
outcome window is open is a mapping amendment under its section 10.

Each brand lists every domain it is known to market under. Alternates matter:
a brand that redirects its sponsor links through a campaign domain would
otherwise be missed on exactly the videos we care about.
"""

from __future__ import annotations

# canonical brand name -> registrable domains it markets under
BRAND_DOMAINS: dict[str, list[str]] = {
    # --- Technology ---
    "NordVPN": ["nordvpn.com", "nordvpn.net"],
    "ExpressVPN": ["expressvpn.com"],
    "Surfshark": ["surfshark.com", "surfshark.deals"],
    "Proton VPN": ["protonvpn.com", "proton.me"],
    "Private Internet Access": ["privateinternetaccess.com", "piavpn.com"],
    "1Password": ["1password.com"],
    "Dashlane": ["dashlane.com"],
    "Keeper Security": ["keepersecurity.com"],
    "Incogni": ["incogni.com"],
    "Aura": ["aura.com"],
    "DeleteMe": ["joindeleteme.com", "deleteme.com"],
    "Anker": ["anker.com"],
    "Soundcore": ["soundcore.com"],
    "Raycon": ["rayconglobal.com", "buyraycon.com"],
    "Skullcandy": ["skullcandy.com"],
    "Setapp": ["setapp.com"],
    "Notion": ["notion.so", "notion.com"],
    "Squarespace": ["squarespace.com", "square.com"],
    "Shopify": ["shopify.com"],

    # --- Lifestyle ---
    "Vuori": ["vuoriclothing.com", "vuori.com"],
    "Quince": ["quince.com"],
    "Rhone": ["rhone.com"],
    "Public Rec": ["publicrec.com"],
    "Cuts Clothing": ["cutsclothing.com"],
    "True Classic": ["trueclassic.com", "trueclassictees.com"],
    "Ridge Wallet": ["ridge.com", "ridgewallet.com"],
    "Bespoke Post": ["bespokepost.com", "boxofawesome.com"],
    "Away Luggage": ["awaytravel.com"],
    "Nomatic": ["nomatic.com"],
    "Tecovas": ["tecovas.com"],
    "Allbirds": ["allbirds.com"],
    "Bombas": ["bombas.com"],
    "Mack Weldon": ["mackweldon.com"],
    "Huckberry": ["huckberry.com"],
    "Article": ["article.com"],
    "Brooklinen": ["brooklinen.com"],
    "Helix Sleep": ["helixsleep.com"],
    "Purple Mattress": ["purple.com"],
    "Casper": ["casper.com"],

    # --- Food ---
    "HelloFresh": ["hellofresh.com"],
    "Factor Meals": ["factor75.com", "factormeals.com"],
    "Blue Apron": ["blueapron.com"],
    "Home Chef": ["homechef.com"],
    "Green Chef": ["greenchef.com"],
    "Olipop": ["drinkolipop.com", "olipop.com"],
    "Poppi": ["drinkpoppi.com", "poppi.com"],
    "Magic Spoon": ["magicspoon.com"],
    "Javy Coffee": ["javycoffee.com"],
    "Trade Coffee": ["drinktrade.com"],
    "Liquid IV": ["liquid-iv.com", "liquidiv.com"],
    "Element Electrolytes": ["drinklmnt.com"],
    "Fly By Jing": ["flybyjing.com"],
    "Omsom": ["omsom.com"],
    "David Protein": ["davidprotein.com"],
    "Chomps": ["chomps.com"],
    "Graza": ["graza.co"],
    "Kettle and Fire": ["kettleandfire.com"],

    # --- Fitness ---
    "AG1": ["drinkag1.com", "athleticgreens.com"],
    "Legion Athletics": ["legionathletics.com", "buylegion.com"],
    "Transparent Labs": ["transparentlabs.com"],
    "Ryse Supplements": ["rysesupps.com"],
    "Gorilla Mind": ["gorillamind.com"],
    "Bucked Up": ["buckedup.com"],
    "Ladder Sport": ["ladder.sport"],
    "Whoop": ["whoop.com"],
    "Oura Ring": ["ouraring.com"],
    "Hydrow": ["hydrow.com"],
    "Tonal": ["tonal.com"],
    "Tempo Fitness": ["tempo.fit"],
    "Future Fitness": ["future.co"],
    "Caliber": ["caliberstrong.com"],
    "Momentous": ["livemomentous.com"],

    # --- Gaming ---
    "Raid Shadow Legends": ["plarium.com", "raidshadowlegends.com"],
    "Rise of Kingdoms": ["riseofkingdoms.com"],
    "State of Survival": ["stateofsurvival.com"],
    "Call of Dragons": ["callofdragons.com"],
    "Opera GX": ["opera.com", "operagx.gg"],
    "Secretlab": ["secretlab.co", "secretlabchairs.com"],
    "Razer": ["razer.com"],
    "Logitech G": ["logitechg.com"],
    "Elgato": ["elgato.com"],
    "Displate": ["displate.com"],
    "G Fuel": ["gfuel.com"],
    "Gamer Supps": ["gamersupps.gg"],
    "Backbone": ["playbackbone.com"],

    # --- Finance ---
    "Chime": ["chime.com"],
    "Cash App": ["cash.app", "cashapp.com"],
    "SoFi": ["sofi.com"],
    "Robinhood": ["robinhood.com"],
    "Public Investing": ["public.com"],
    "M1 Finance": ["m1.com", "m1finance.com"],
    "Acorns": ["acorns.com"],
    "Stash": ["stash.com"],
    "Rocket Money": ["rocketmoney.com"],
    "Credit Karma": ["creditkarma.com"],
    "Wealthfront": ["wealthfront.com"],
    "Betterment": ["betterment.com"],
    "Empower Personal Dashboard": ["empower.com", "personalcapital.com"],
    "Copilot Money": ["copilot.money"],
    "Monarch Money": ["monarchmoney.com"],

    # --- Added from reconnaissance, mapping section 9c ---
    # Each observed on six or more distinct channels across 857 channels
    # and 59,034 videos. Canonical names extracted from the corpus
    # disclosure text with URLs stripped, not supplied: see
    # data/roster_names.json for occurrence counts and alternative
    # renderings. Casing is cosmetic, Trends matching is case-insensitive.
    "Epidemic Sound": ["epidemicsound.com"],
    "skool": ["skool.com"],
    "BetterHelp": ["betterhelp.com"],
    "Webull": ["webull.com"],
    "Whatnot": ["whatnot.com"],
    "Zocdoc": ["zocdoc.com"],
    "Saily": ["saily.com"],
    "CapCut": ["capcut.com"],
    "accio": ["accio.com"],
}


def domain_index() -> dict[str, str]:
    """Invert the map for lookup: domain -> canonical brand."""
    idx: dict[str, str] = {}
    for brand, domains in BRAND_DOMAINS.items():
        for d in domains:
            if d in idx and idx[d] != brand:
                raise ValueError(
                    f"domain {d} claimed by both {idx[d]} and {brand}. "
                    "A domain must resolve to one brand or attribution is ambiguous."
                )
            idx[d] = brand
    return idx


# Domains that appear in the map must never also sit in the sponsor-link
# blocklist, or the brand becomes unreachable as both a treated brand and a
# donor. cash.app was in both, which made Cash App structurally invisible to
# the study while remaining in the Finance tier A pool.
def check_against_blocklist(blocklist: set[str]) -> list[str]:
    return sorted(set(domain_index()) & blocklist)


def unmapped_domain_report(
    per_video_domains: list[tuple[str, list[str]]],
    blocklist: set[str],
) -> list[tuple[str, int, int]]:
    """Reconnaissance for building the frozen sponsor roster.

    Returns (domain, videos_firing, distinct_channels) for every domain not
    already on the roster, ordered by video count.

    This exists because the roster above was seeded from the donor mapping's
    tier A pools, and those pools were written to supply competitor series for
    a counterfactual, not to inventory who buys creator advertising. The two
    overlap in Technology and Finance and barely at all in Gaming and
    Lifestyle, so seeding the roster from them samples the universe unevenly
    by category for reasons that have nothing to do with any registered rule.

    The fix is to build the roster from the channel set itself before
    registration. That is legitimate and it is not peeking: who sponsors a
    video is independent of the search data this study measures. A
    pre-registration constrains what you may learn from OUTCOMES before
    freezing. The sampling frame may be studied as closely as you like,
    provided it is frozen before any outcome series is retrieved.

    Order matters and is not negotiable: reconnaissance, freeze roster,
    register, then pull Trends.
    """
    idx = domain_index()
    counts: dict[str, int] = {}
    channels: dict[str, set[str]] = {}
    for channel, domains in per_video_domains:
        for d in set(domains):
            if d in idx or d in blocklist:
                continue
            counts[d] = counts.get(d, 0) + 1
            channels.setdefault(d, set()).add(channel)
    return sorted(
        ((d, n, len(channels[d])) for d, n in counts.items()),
        key=lambda r: (-r[1], r[0]),
    )
