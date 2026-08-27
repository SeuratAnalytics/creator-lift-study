"""Probe: is signal 1 of plan 3.2 obtainable at all, and what do S2/S3 find?

The paid-promotion flag on the video resource is owner-only, so an API key
cannot read it for third-party videos. The only public route is the
`videoPaidProductPlacement=true` filter on search.list, and it is undocumented
whether that filter is honored for API-key requests or requires OAuth.

Run 1 probed a single channel (MrBeast) and was inconclusive on both counts:

  - The filter returned HTTP 200 with totalResults 0. No auth error, but no
    videos either. A working filter on a channel with nothing flagged and a
    filter that always returns empty for API keys look identical from one
    observation.
  - MrBeast is not in any category of the plan 3.1 universe (Technology,
    Lifestyle, Food, Fitness, Gaming, Finance) and its main channel runs
    almost no third-party sponsorship, promoting owned properties instead.
    One video in fourteen showed any signal at all.

This version pools across channels drawn from the actual study categories, so
the qualifying rate means something and the filter gets more than one chance
to return a non-empty result.

Per channel: 1 unit to resolve the handle, 100 units + 1 search call for the
filtered search, ~1 unit for the uploads walk, ~1 unit for the video fetch.

Results are cached per channel in data/yt_probe_state.json. A re-run skips
channels already collected rather than re-spending their quota.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from src.youtube import YouTubeClient, YouTubeError, QuotaExceeded
from src import sponsorship

# Channels drawn from the plan 3.1 universe categories. Probe targets only;
# membership in the real sample is decided by the Social Blade snapshot.
PROBE_CHANNELS = [
    ("@mkbhd",            "Technology"),
    ("@LinusTechTips",    "Technology"),
    ("@JoshuaWeissman",   "Food"),
    ("@JeffNippard",      "Fitness"),
    ("@GrahamStephan",    "Finance"),
    ("@aliabdaal",        "Lifestyle"),
    ("@Ludwig",           "Gaming"),
]

BAND_AFTER = "2026-04-01T00:00:00Z"
BAND_BEFORE = "2026-05-01T00:00:00Z"   # 30 days, matching the plan 3.1 band length

STATE = Path("data/yt_probe_state.json")


def load_state() -> dict:
    return json.loads(STATE.read_text()) if STATE.exists() else {"channels": {}}


def save_state(state: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2, sort_keys=True))


def collect_channel(client: YouTubeClient, handle: str, category: str,
                    state: dict) -> None:
    """Retrieve one channel's band, caching so a re-run does not re-spend."""
    if handle in state["channels"]:
        print(f"  {handle:<18} cached, skipping")
        return

    resolved = client.resolve_handles([handle])
    cid = resolved.get(handle)
    if not cid:
        print(f"  {handle:<18} could not resolve handle")
        state["channels"][handle] = {"category": category, "error": "unresolved"}
        save_state(state)
        return

    flagged, accepted = client.search_paid_promotion(cid, BAND_AFTER, BAND_BEFORE)

    pl = client.uploads_playlists([cid]).get(cid)
    items = list(client.walk_uploads(pl, BAND_AFTER, BAND_BEFORE)) if pl else []
    vids = client.videos([i["contentDetails"]["videoId"] for i in items]) if items else []

    state["channels"][handle] = {
        "category": category,
        "channel_id": cid,
        "filter_accepted": accepted,
        "flagged_ids": flagged,
        "videos": [
            {
                "id": v["id"],
                "title": v["snippet"]["title"],
                "description": v["snippet"].get("description", ""),
                "publishedAt": v["snippet"].get("publishedAt"),
                "viewCount": v.get("statistics", {}).get("viewCount"),
            }
            for v in vids
        ],
    }
    save_state(state)
    print(f"  {handle:<18} {len(vids):>3} videos, filter "
          f"{'accepted' if accepted else 'REFUSED'}, {len(flagged)} flagged")


def main() -> int:
    client = YouTubeClient()
    state = load_state()
    print(f"quota remaining: {client.ledger.remaining()}\n")

    print("collecting channels")
    for handle, category in PROBE_CHANNELS:
        try:
            collect_channel(client, handle, category, state)
        except QuotaExceeded as exc:
            print(f"  {handle:<18} STOPPED: {exc}")
            break
        except YouTubeError as exc:
            print(f"  {handle:<18} error: {exc}")
            state["channels"][handle] = {"category": category, "error": str(exc)}
            save_state(state)

    # ---------- A. filter outcome, pooled ----------
    print("\nA. paid-promotion search filter, pooled across channels")
    live = {h: c for h, c in state["channels"].items() if "error" not in c}
    refused = [h for h, c in live.items() if not c["filter_accepted"]]
    total_flagged = sum(len(c["flagged_ids"]) for c in live.values())
    print(f"   channels probed         : {len(live)}")
    print(f"   filter refused outright : {len(refused)}")
    print(f"   flagged videos returned : {total_flagged}")
    for h, c in sorted(live.items()):
        print(f"     {h:<18} {'accepted' if c['filter_accepted'] else 'REFUSED':<9} "
              f"{len(c['flagged_ids']):>3} flagged / {len(c['videos']):>3} in band")

    if total_flagged == 0 and not refused:
        print("\n   UNRESOLVED. No request was refused, and no request returned")
        print("   a flagged video. A filter that works and a filter that always")
        print("   returns empty for API-key requests are indistinguishable from")
        print("   this evidence. Signal 1 cannot be called available.")
    elif total_flagged > 0:
        print("\n   RESOLVED: the filter returns flagged videos for API-key")
        print("   requests. Signal 1 is available and plan 3.2 stands, at a cost")
        print("   of 100 units + 1 of 100 daily search calls per channel.")
    else:
        print("\n   REFUSED for API-key requests. Signal 1 is unobtainable")
        print("   without OAuth and 'two of three' collapses to 'both of two'.")

    # ---------- B. pooled signal table ----------
    print("\nB. pooled signal table (S2/S3 from public metadata)")
    rows = []
    for h, c in sorted(live.items()):
        flagged = set(c["flagged_ids"])
        for v in c["videos"]:
            ev = sponsorship.detect(v["title"], v["description"],
                                    paid_flag=v["id"] in flagged)
            rows.append((h, c["category"], v, ev))

    if not rows:
        print("   no videos in band across any channel; widen the band and retry")
        return 0

    print(f"\n   {'channel':<18} {'cat':<11} {'vids':>5} {'S2':>4} {'S3':>4} "
          f"{'S2&S3':>6} {'qual':>5}")
    for h, c in sorted(live.items()):
        sub = [r for r in rows if r[0] == h]
        if not sub:
            continue
        print(f"   {h:<18} {c['category']:<11} {len(sub):>5} "
              f"{sum(1 for r in sub if r[3].s2):>4} "
              f"{sum(1 for r in sub if r[3].s3):>4} "
              f"{sum(1 for r in sub if r[3].s2 and r[3].s3):>6} "
              f"{sum(1 for r in sub if r[3].qualifies):>5}")

    n = len(rows)
    qual = sum(1 for r in rows if r[3].qualifies)
    both = sum(1 for r in rows if r[3].s2 and r[3].s3)
    s2o = sum(1 for r in rows if r[3].s2 and not r[3].s3)
    s3o = sum(1 for r in rows if r[3].s3 and not r[3].s2)
    print(f"\n   {'POOLED':<18} {'':<11} {n:>5} "
          f"{sum(1 for r in rows if r[3].s2):>4} "
          f"{sum(1 for r in rows if r[3].s3):>4} {both:>6} {qual:>5}")

    s3n = sum(1 for r in rows if r[3].s3)
    resolved = [r for r in rows if r[3].qualifies and r[3].s3_brand]
    distinct = sorted({r[3].s3_brand for r in resolved})

    print(f"\n   S3 fire rate                  : {s3n}/{n}  ({100*s3n/n:.1f}%)")
    print(f"   qualifying under current rule : {qual}/{n}  ({100*qual/n:.1f}%)")
    print(f"   S2 and S3 both fire           : {both}/{n}  ({100*both/n:.1f}%)")
    print(f"   S2 only                       : {s2o}")
    print(f"   S3 only                       : {s3o}")
    print(f"   qualifying AND brand-resolved : {len(resolved)}/{n}  "
          f"({100*len(resolved)/n:.1f}%)")
    print(f"   distinct brands               : {len(distinct)}")
    print(f"     {', '.join(distinct) if distinct else '(none)'}")

    # Plan 3.4 floors, the constraint that decides whether the crossed
    # random-effects structure in section 6 is supportable at all.
    per_ch = len([h for h, c in live.items() if c.get("videos")])
    if per_ch:
        scale = 500 / per_ch
        print(f"\n   extrapolated to a 500-channel universe "
              f"(x{scale:.0f} on {per_ch} channels):")
        print(f"     events  ~{len(resolved)*scale:.0f}   (plan 3.4 floor: 40)")
        print("     brands  DOES NOT scale this way. Distinct brands saturates:")
        print(f"       {len(distinct)} brands carried {len(resolved)} events here, and it is")
        print("       bounded above by the 100 brands in the frozen map. Reaching")
        print("       the floor of 20 depends on how many POOL brands actually")
        print("       advertise through creators, not on channel count.")
        top = max(Counter(r[3].s3_brand for r in resolved).values()) if resolved else 0
        print(f"       concentration: {top}/{len(resolved)} events on one brand")
    print("\n   If signal 1 is unavailable, the second row is the real sample")
    print("   rate and 'at least two of three' becomes 'both of two'.")
    print(f"\nquota remaining: {client.ledger.remaining()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
