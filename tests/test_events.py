"""Offline tests for candidate construction and the pre-outcome exclusions."""
import sys, tempfile, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.events import (
    build_candidates, apply_exclusions, summarise, load_word_list,
    write_exclusion_log, write_non_candidate_log, summarise_non_candidates,
    WordListMissing, PRE_PERIOD_DAYS, OUTCOME_WINDOW_DAYS,
)
from src.link_infrastructure import is_infrastructure

CATS = {"UCa": "Technology", "UCb": "Finance"}
WORDS = {"public", "future", "article", "purple", "stash"}


def _v(vid, desc, title="v", ch="UCa", pub="2026-04-10T00:00:00Z",
       views=1000, paid=False):
    return {"id": vid, "channel_id": ch, "published_at": pub, "title": title,
            "description": desc, "view_count": views, "paid_flag": paid}


def _run(videos):
    ev, _ = build_candidates(videos, CATS)
    return apply_exclusions(ev, WORDS)


def _noncand(videos):
    return build_candidates(videos, CATS)[1]


def test_unsignalled_video_is_not_a_candidate():
    cands, non = build_candidates([_v("x", "just a video, no links")], CATS)
    assert cands == []
    assert non == []   # no signal fired at all, so nothing to log


def test_roster_brand_survives_every_pre_outcome_rule():
    e = _run([_v("x", "#ad sponsored by https://nordvpn.com/creator")])
    assert len(e) == 1 and e[0].included
    assert e[0].brand == "NordVPN" and e[0].brand_source == "frozen roster"


def test_multiple_sponsors_never_reach_3_3_at_all():
    """Consequence of S3 requiring attribution: a multi-sponsor video fails S3,
    so with only S2 it has one signal and is filtered at 3.2 as a non-candidate
    rather than logged as a 3.3.1 exclusion."""
    cands, non = build_candidates(
        [_v("x", "#ad https://nordvpn.com/a and https://olipop.com/b")], CATS)
    assert cands == []
    # plan 3.2: it carried a signal, so it must appear in the non-candidate log
    assert len(non) == 1 and non[0]["signal_count"] == 1
    assert "multiple roster sponsors" in non[0]["s3_reason"]


def test_multiple_roster_sponsors_excluded_by_3_3_1_when_s1_and_s2_carry_it():
    """3.3.1 can only fire where the paid flag and a token supply two signals
    without S3, which is the sole route by which such a video is a candidate."""
    e = _run([_v("x", "#ad https://nordvpn.com/a and https://olipop.com/b",
                 paid=True)])
    assert e[0].excluded_by == "3.3.1 multiple sponsors"


def test_unattributable_excluded_by_3_3_2a():
    desc = "#ad https://aaa-thing.com/x https://bbb-thing.com/y https://ccc.com/z"
    e = _run([_v("x", desc, paid=True)])
    assert e[0].excluded_by == "3.3.2a non-attributable sponsor"


def test_derived_term_in_word_list_excluded_by_3_3_3():
    """A single unmapped domain attributes, then the frozen list screens it."""
    e = _run([_v("x", "#ad https://purple.io/offer")])
    assert e[0].brand_term == "purple"
    assert e[0].excluded_by == "3.3.3 ambiguous brand term"


def test_derived_term_not_in_word_list_survives():
    e = _run([_v("x", "#ad https://dbrand.com/skins")])
    assert e[0].included and e[0].brand_term == "dbrand"
    assert e[0].brand_source == "domain label"


def test_hidden_view_count_excluded_by_3_3_4():
    e = _run([_v("x", "#ad https://dbrand.com/x", views=None)])
    assert e[0].excluded_by == "3.3.4 insufficient reach data"


def test_chain_keeps_the_earliest_and_drops_the_contaminated():
    """Plan 3.3.2 v1.13: the earliest has a clean pre-period and survives.
    Excluding both biased the sample toward brands running exactly one
    campaign, which selects against heavy creator advertisers."""
    e = _run([_v("x", "#ad https://nordvpn.com/a", pub="2026-04-10T00:00:00Z"),
              _v("y", "#ad https://nordvpn.com/b", pub="2026-05-20T00:00:00Z")])
    by = {c.video_id: c for c in e}
    assert by["x"].included, by["x"].exclusion_detail
    assert by["y"].excluded_by == "3.3.2 contaminated pre-period"


def test_pair_inside_one_outcome_window_loses_both():
    """Edge in the 3.3.2 text: the clause is "pre-period OR outcome window",
    so a second campaign landing within 14 days excludes the earlier event too
    -- its outcome window contains the later event. "The earliest survives"
    holds for chains spaced beyond the outcome window, not within it. Logged
    PROVISIONAL; a second campaign during measurement does invalidate the
    estimate, so excluding both is the conservative reading."""
    e = _run([_v("x", "#ad https://nordvpn.com/a", pub="2026-04-10T00:00:00Z"),
              _v("y", "#ad https://nordvpn.com/b", pub="2026-04-20T00:00:00Z")])
    assert all(c.excluded_by == "3.3.2 contaminated pre-period" for c in e)


def test_later_event_survives_once_the_span_clears():
    e = _run([_v("x", "#ad https://nordvpn.com/a", pub="2026-01-01T00:00:00Z"),
              _v("y", "#ad https://nordvpn.com/b", pub="2026-06-01T00:00:00Z")])
    assert all(c.included for c in e), [c.exclusion_detail for c in e]


def test_pre_period_predating_the_walk_is_excluded():
    """Verifiable rather than assumed: an unwalked pre-period cannot be
    checked for an earlier campaign."""
    from src.events import apply_exclusions as ax
    v = _v("x", "#ad https://nordvpn.com/a", pub="2026-04-10T00:00:00Z")
    ev = ax(build_candidates([v], CATS)[0], WORDS, walk_start="2026-03-01")
    assert ev[0].excluded_by == "3.3.2 pre-period predates the walk"


def test_same_brand_far_apart_both_survive():
    """Spans must not touch: 90-day pre-period plus 14-day window."""
    e = _run([_v("x", "#ad https://nordvpn.com/a", pub="2026-01-01T00:00:00Z"),
              _v("y", "#ad https://nordvpn.com/b", pub="2026-06-01T00:00:00Z")])
    assert all(c.included for c in e), [c.exclusion_detail for c in e]


def test_window_arithmetic_matches_plan_5_1():
    e = _run([_v("x", "#ad https://nordvpn.com/a", pub="2026-04-10T00:00:00Z")])[0]
    lo, hi = e.pre_period()
    assert (hi - lo).days == PRE_PERIOD_DAYS - 1
    assert hi.isoformat() == "2026-04-09"
    o_lo, o_hi = e.outcome_window()
    assert o_lo.isoformat() == "2026-04-10"
    assert (o_hi - o_lo).days == OUTCOME_WINDOW_DAYS - 1


def test_first_rule_to_fire_is_the_one_logged():
    """A video failing two rules records the earlier ground, not the later."""
    e = _run([_v("x", "#ad https://purple.io/x", views=None)])
    assert e[0].excluded_by == "3.3.3 ambiguous brand term"


def test_exclusion_log_records_every_event_with_its_reason():
    e = _run([_v("x", "#ad https://nordvpn.com/a"),
              _v("y", "#ad https://purple.io/b", ch="UCb")])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "exclusions.jsonl"
        write_exclusion_log(e, p)
        rows = [json.loads(l) for l in p.read_text().splitlines()]
    assert len(rows) == 2
    assert {r["video_id"] for r in rows} == {"x", "y"}
    excluded = [r for r in rows if not r["included"]][0]
    assert excluded["excluded_by"] and excluded["signals"]["qualifies"]


def test_summary_reports_concentration_without_capping():
    vids = [_v(f"n{i}", "#ad https://nordvpn.com/a",
               pub=f"2026-0{i}-01T00:00:00Z") for i in (1, 5)]
    vids.append(_v("s1", "#ad https://surfshark.com/a", pub="2026-09-01T00:00:00Z"))
    e = _run(vids)
    s = summarise(e)
    assert s["included"] == 3 and s["distinct_brands"] == 2
    assert s["max_events_one_brand"] == 2
    assert abs(s["share_largest_brand"] - 2 / 3) < 1e-9
    assert s["meets_3_4_floors"] is False


def test_shortener_alone_is_not_attributed_as_a_brand():
    """Without the infrastructure list, geni.us is the single unmapped domain
    and tier-2 attribution would enter the sample as the brand 'geni'."""
    assert is_infrastructure("geni.us")
    cands, non = build_candidates([_v("x", "#ad https://geni.us/abc")], CATS)
    assert cands == []
    assert non and non[0]["s3_domains"] == []


def test_shortener_does_not_mask_a_real_sponsor_on_the_same_video():
    e = _run([_v("x", "#ad https://geni.us/abc https://nordvpn.com/deal")])
    assert e[0].included and e[0].brand == "NordVPN"


def test_non_candidate_summary_counts_multi_sponsor_videos():
    rows = _noncand([
        _v("x", "#ad https://nordvpn.com/a and https://olipop.com/b"),
        _v("y", "#ad https://geni.us/z"),
    ])
    s = summarise_non_candidates(rows)
    assert s["non_candidates_with_a_signal"] == 2
    assert s["named_multiple_sponsors"] == 1


def test_non_candidate_log_is_written_separately():
    rows = _noncand([_v("x", "#ad https://nordvpn.com/a and https://olipop.com/b")])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "non_candidates.jsonl"
        write_non_candidate_log(rows, p)
        got = [json.loads(l) for l in p.read_text().splitlines()]
    assert len(got) == 1 and got[0]["video_id"] == "x"


def test_channels_own_domain_is_not_a_sponsor():
    """ludwig.gg on @Ludwig produced 8 of 21 resolved events in the probe."""
    v = _v("x", "#ad https://ludwig.gg/merch", ch="@Ludwig")
    v["channel_handle"] = "@Ludwig"
    cands, non = build_candidates([v], {"@Ludwig": "Gaming"})
    assert cands == []
    assert "channel's own property" in non[0]["s3_reason"]


def test_creator_screen_does_not_catch_merely_similar_names():
    """lttstore.com on @LinusTechTips is not caught: a substring rule would
    start excluding real sponsors, and the roster is what resolves those."""
    v = _v("x", "#ad https://lttstore.com/x", ch="@LinusTechTips")
    v["channel_handle"] = "@LinusTechTips"
    e = apply_exclusions(build_candidates([v], {"@LinusTechTips": "Technology"})[0], WORDS)
    assert e[0].included and e[0].brand == "lttstore.com"


def test_missing_word_list_raises_rather_than_improvising():
    with tempfile.TemporaryDirectory() as d:
        try:
            load_word_list(Path(d) / "nope.txt")
        except WordListMissing as e:
            assert "sample-definition choice" in str(e)
            return
        raise AssertionError("should have refused to run without the list")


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
