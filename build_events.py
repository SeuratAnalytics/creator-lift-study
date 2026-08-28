"""Build the candidate event dataset and apply the pre-outcome exclusions.

The binding upload band is 30 days closing 90 days before the first outcome
pull, and that pull date is not fixed (founder item). So this runs over the
reconnaissance window and reports the count for the widest available band and
for a representative 30-day sub-band. The 30-day figure is the one that
compares against the plan 3.4 floors; the wide figure bounds it from above.

Frame attrition is carried into the exclusion log: the 41 snapshot channels
that could not be walked are logged under 3.3.4, so the published record shows
the frame's losses rather than only the surviving events' losses.
"""
import gzip, json, sys
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from src.events import (build_candidates, apply_exclusions, summarise,
                        load_word_list, write_exclusion_log,
                        write_non_candidate_log, summarise_non_candidates)
from src.snapshot import load_snapshot
from src.events import snapshot_identity_set

# Plan 3.1 v1.22
PULL_DATE = "2026-10-15"
BAND_OPEN, BAND_CLOSE = "2026-05-19", "2026-07-17"   # 60 days inclusive
WALK_START = "2026-02-01"   # 3.3.2 requires pre-periods to fall inside the walk

WORDS = load_word_list(Path("data/frozen/common_words_5000.txt"))


def load_videos(after=None, before=None):
    out = []
    with gzip.open("data/corpus.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            v = json.loads(line)
            p = v["published_at"][:10]
            if after and p < after: continue
            if before and p > before: continue
            out.append(v)
    return out


def run(label, after, before):
    snap = load_snapshot()
    cat = {c.channel_id: c.category for c in snap.channels}
    handle = {c.channel_id: c.channel_handle for c in snap.channels}
    name = {c.channel_id: c.channel_name for c in snap.channels}
    vids = load_videos(after, before)
    for v in vids:
        v["channel_handle"] = handle.get(v["channel_id"], "")
        v["channel_name"] = name.get(v["channel_id"], "")
    ids = snapshot_identity_set(snap)
    cands, non = build_candidates(vids, cat, snapshot_identities=ids)
    events = apply_exclusions(cands, WORDS)
    s = summarise(events)
    ns = summarise_non_candidates(non)
    print(f"\n=== {label}  ({after} to {before}) ===")
    print(f"  videos               {len(vids):>7,}")
    print(f"  candidates (2 of 3)  {s['candidates']:>7,}")
    print(f"  surviving events     {s['included']:>7,}")
    print(f"  distinct brands      {s['distinct_brands']:>7,}   floor 20")
    print(f"  distinct creators    {s['distinct_creators']:>7,}   floor 20")
    print(f"  largest brand share  {s['share_largest_brand']*100:>6.1f}%  "
          f"({s['max_events_one_brand']} events)")
    print(f"  meets 3.4 floors     {s['meets_3_4_floors']}")
    print("  excluded by rule:")
    for k, n in sorted(s["excluded_by_rule"].items(), key=lambda x: -x[1]):
        print(f"    {n:>6,}  {k}")
    print(f"  non-candidates with a signal {ns['non_candidates_with_a_signal']:,} "
          f"(multi-sponsor {ns['named_multiple_sponsors']:,})")
    return events, non, s


if __name__ == "__main__":
    # Registered band, plan 3.1 v1.22: the first outcome pull is 15 October
    # 2026 and the band closes 90 days before it.
    wide = run("WALKED WINDOW", "2026-02-01", "2026-08-28")
    band = run("REGISTERED BAND 19 May - 17 Jul", BAND_OPEN, BAND_CLOSE)

    events, non, s = band
    Path("data").mkdir(exist_ok=True)
    write_exclusion_log(events, Path("data/exclusion_log.jsonl"))
    write_non_candidate_log(non, Path("data/non_candidate_log.jsonl"))

    # frame attrition: snapshot channels that could not be walked at all
    snap = load_snapshot()
    recon = json.loads(Path("data/recon_state.json").read_text())
    walked = {c for c, v in recon["channels"].items() if "error" not in v}
    lost = [c for c in snap.channel_ids() if c not in walked]
    with open("data/exclusion_log.jsonl", "a") as fh:
        for cid in lost:
            fh.write(json.dumps({
                "channel_id": cid, "video_id": None, "included": False,
                "excluded_by": "3.3.4 insufficient reach data",
                "exclusion_detail": "channel unavailable at measurement time: "
                                    "no uploads playlist resolvable, or the "
                                    "channel errored during retrieval",
                "scope": "whole channel",
            }, sort_keys=True) + "\n")
    print(f"\n  frame attrition logged: {len(lost)} channels of "
          f"{len(snap.channel_ids())} unwalkable, written to the exclusion log")
