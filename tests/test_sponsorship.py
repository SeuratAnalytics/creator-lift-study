"""Offline tests for signal detection. No credentials, no network."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.sponsorship import detect, registrable_domain, attribute_brand, NON_SPONSOR_DOMAINS
from src.brand_domains import domain_index, check_against_blocklist, BRAND_DOMAINS



def test_token_list_matches_the_plan_exactly():
    """Guard against re-introducing tokens the registered plan does not contain.

    Plan 3.2 is under [LOCK] and enumerates six. Five literals plus the
    templated 'thanks to [brand] for sponsoring'."""
    from src.sponsorship import DISCLOSURE_LITERALS
    assert DISCLOSURE_LITERALS == [
        "#ad", "#sponsored", "#paidpartnership", "paid promotion", "sponsored by",
    ], "token list has drifted from plan 3.2"

def test_bare_thanks_to_does_not_fire():
    """The plan's token is a template, not a substring."""
    ev = detect("My video", "Thanks to everyone for watching and subscribing!")
    assert not ev.s2, f"fired on: {ev.s2_tokens}"

def test_templated_thanks_fires_when_it_closes_properly():
    ev = detect("My video", "Thanks to NordVPN for sponsoring this video")
    assert "thanks to [brand] for sponsoring" in ev.s2_tokens

def test_thanks_span_is_bounded():
    """A 'thanks to' early in a description and an unrelated 'for sponsoring'
    hundreds of characters later must not be stitched into a match."""
    desc = "Thanks to all my patrons. " + ("filler text. " * 30) + "for sponsoring"
    ev = detect("v", desc)
    assert not ev.s2

def test_disclosure_token_alone_is_one_signal():
    ev = detect("Best laptops 2026 #ad", "no links here")
    assert ev.s2 and not ev.s3 and ev.count == 1 and not ev.qualifies

def test_token_plus_link_qualifies():
    ev = detect("Best laptops #ad", "Sponsor: https://nordvpn.com/creator")
    assert ev.s2 and ev.s3 and ev.qualifies

def test_social_links_alone_do_not_fire_s3():
    desc = "follow me https://instagram.com/x https://twitter.com/x https://patreon.com/x"
    ev = detect("A normal video", desc)
    assert not ev.s3 and not ev.qualifies

def test_discount_code_fires_s3():
    ev = detect("video", "use code CREATOR20 at checkout")
    assert "CREATOR20" in ev.s3_codes and ev.s3

def test_prose_after_the_word_code_is_not_a_promo_code():
    """Uppercasing the description first would capture BELOW and SECTION here."""
    for desc in ["use code below to save", "see the code section for details",
                 "my code is in the description"]:
        ev = detect("video", desc)
        assert not ev.s3_codes, f"false positive on {desc!r}: {ev.s3_codes}"

def test_lowercase_trigger_still_finds_uppercase_code():
    ev = detect("video", "Use promo code SAVE15 at checkout")
    assert ev.s3_codes == ["SAVE15"]

def test_paid_flag_plus_token_qualifies_without_link():
    ev = detect("video #sponsored", "no links", paid_flag=True)
    assert ev.qualifies and ev.count == 2

def test_registrable_domain_strips_subdomains():
    assert registrable_domain("https://go.nordvpn.com/aff?x=1") == "nordvpn.com"
    assert registrable_domain("https://www.vuori.com/") == "vuori.com"
    assert registrable_domain("https://shop.example.co.uk/x") == "example.co.uk"

def test_single_known_brand_attributes():
    ev = detect("v", "sponsored by https://nordvpn.com/x")
    assert attribute_brand(ev)[0] == "NordVPN"

def test_multiword_brands_resolve_from_their_real_domains():
    """The structural bias: domains rarely spell multi-word brand names."""
    cases = {
        "https://proton.me/x": "Proton VPN",
        "https://square.com/x": "Squarespace",
        "https://joindeleteme.com/x": "DeleteMe",
        "https://piavpn.com/x": "Private Internet Access",
        "https://drinkag1.com/x": "AG1",
        "https://awaytravel.com/x": "Away Luggage",
        "https://drinklmnt.com/x": "Element Electrolytes",
        "https://cash.app/x": "Cash App",
    }
    for url, brand in cases.items():
        ev = detect("v", f"sponsor link {url}")
        assert attribute_brand(ev)[0] == brand, f"{url} -> {attribute_brand(ev)}"

def test_no_brand_domain_is_also_blocklisted():
    """cash.app was in both lists, making Cash App unreachable entirely."""
    assert check_against_blocklist(NON_SPONSOR_DOMAINS) == []

def test_every_domain_resolves_to_one_brand():
    domain_index()  # raises on a domain claimed by two brands

def test_s3_no_longer_fires_on_creator_owned_links():
    """S3 fired on 55.6% of videos when it meant 'has any outbound link'."""
    desc = ("merch https://lttstore.com/x jobs https://lmg.gg/careers "
            "https://affilimate.com/ref https://offbrand.games/")
    ev = detect("v", desc)
    assert not ev.s3, f"still firing via {ev.s3_reason}"

def test_discount_code_alone_still_fires_s3():
    """A code is specific to one advertiser by construction."""
    ev = detect("v", "use code SAVE20 at checkout")
    assert ev.s3

def test_multiple_sponsors_refuses_attribution():
    """Plan 3.3.1: pick-the-first would be an analyst decision."""
    ev = detect("v", "https://nordvpn.com/a and https://drinkolipop.com/b")
    brand, reason = attribute_brand(ev)
    assert brand is None and "multiple roster sponsors" in reason

def test_single_unmapped_domain_yields_a_derived_term():
    """Plan 3.1 defines candidate events as every signalled video, not every
    signalled video whose sponsor is on a roster written for another purpose.
    A single unmapped sponsor domain is attributable; whether the derived term
    is a real brand is settled downstream by 3.3.3 and the 3.3.5 floors."""
    ev = detect("v", "sponsor https://dbrand.com/ltt")
    assert ev.s3 and ev.s3_brand == "dbrand.com"
    assert ev.s3_term == "dbrand" and ev.s3_source == "domain label"

def test_roster_hit_wins_over_creator_owned_noise():
    """The LTT case: a real sponsor alongside merch, jobs, and affiliate
    links. Requiring one clean domain would discard the biggest channels."""
    desc = ("sponsor https://piavpn.com/ltt merch https://lttstore.com/x "
            "jobs https://lmg.gg/careers https://affilimate.com/ref")
    ev = detect("v", desc)
    assert ev.s3_brand == "Private Internet Access"
    assert ev.s3_source == "frozen roster"

def test_several_unmapped_domains_remain_non_attributable():
    ev = detect("v", "https://a-thing.com/x https://another-thing.com/y")
    brand, reason = attribute_brand(ev)
    assert brand is None and "not attributable" in reason

if __name__ == "__main__":
    p = f = 0
    for n, fn in sorted(globals().items()):
        if n.startswith("test_") and callable(fn):
            try:
                fn(); print(f"  pass  {n}"); p += 1
            except Exception as e:
                print(f"  FAIL  {n}: {e}"); f += 1
    print(f"\n{p} passed, {f} failed")
    sys.exit(1 if f else 0)
