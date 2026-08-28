"""Reconnaissance over the channel set. Builds the sponsor roster input.

Plan 3.3.2a: the roster is built by reconnaissance over the channel set before
registration. Sponsor identity is independent of the outcome data, so studying
the sampling frame is not peeking.

Costs no search.list: this pass needs outbound domains from descriptions, not
signal 1. Roughly 3-5 units per channel against the event build's ~105.

Resumable per channel, because the shell running it is torn down on a timer
and the quota ledger persists. Re-running skips channels already collected.

Usage:  python recon.py playlists      # resolve uploads playlists, 50/call
        python recon.py walk [N]       # walk N channels, resumable
        python recon.py report         # unmapped-domain report
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent / ".env")

from src.youtube import YouTubeClient, YouTubeError, QuotaExceeded
from src.snapshot import load_snapshot
from src import sponsorship
from src.brand_domains import unmapped_domain_report

# Recon may run over a wider frame than the universe (plan 3.1): the roster is
# a lookup table, not a sample, so more videos means better attribution.
# Extended back to 2026-02-01 for plan 3.3.2 v1.13: an event whose pre-period
# reaches before the walk cannot be checked for an earlier campaign, and is
# excluded. With the walk starting 2026-05-27 only uploads from 2026-08-25
# survived that clause -- five events at any band width. Ninety days of walk
# must precede the band's start.
# Ends at capture date rather than a month back: the walk pages newest-first,
# so a band closing in the past spends units paging over videos it then
# discards. Three months ending now costs roughly half what three months
# ending in August did, for the same number of in-band videos.
BAND_AFTER = "2026-02-01T00:00:00Z"
BAND_BEFORE = "2026-08-28T23:59:59Z"
STATE = Path("data/recon_state.json")


def load():
    return json.loads(STATE.read_text()) if STATE.exists() else {"playlists": {}, "channels": {}}


def save(s):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(s, separators=(",", ":"), sort_keys=True))


def cmd_playlists():
    snap = load_snapshot()
    c = YouTubeClient(); s = load()
    todo = [cid for cid in snap.channel_ids() if cid not in s["playlists"]]
    print(f"resolving {len(todo)} uploads playlists, 50 per unit")
    for i in range(0, len(todo), 50):
        try:
            s["playlists"].update(c.uploads_playlists(todo[i:i+50]))
        except QuotaExceeded as e:
            print("  stopped:", e); break
        save(s)
    print(f"  have {len(s['playlists'])} of {len(snap.channel_ids())}; "
          f"quota {c.ledger.remaining()}")


def cmd_walk(n=60, workers=8):
    from concurrent.futures import ThreadPoolExecutor
    import threading
    snap = load_snapshot()
    bycat = {ch.channel_id: ch.category for ch in snap.channels}
    c = YouTubeClient(); s = load()
    todo = [cid for cid in s["playlists"] if cid not in s["channels"]][:int(n)]
    lock = threading.Lock()
    done = 0

    def one(cid):
        nonlocal done
        try:
            items = list(c.walk_uploads(s["playlists"][cid], BAND_AFTER, BAND_BEFORE))
            vids = c.videos([i["contentDetails"]["videoId"] for i in items]) if items else []
        except QuotaExceeded:
            return "quota"
        except YouTubeError as e:
            with lock:
                s["channels"][cid] = {"error": str(e)[:120]}
            return "error"
        rec = {
            "category": bycat.get(cid, ""),
            "videos": [{
                "id": v["id"],
                "domains": sponsorship.detect(
                    v["snippet"]["title"], v["snippet"].get("description", "")
                ).s3_domains,
            } for v in vids],
        }
        with lock:
            s["channels"][cid] = rec
            done += 1
            if done % 20 == 0:
                save(s)
        return "ok"

    with ThreadPoolExecutor(max_workers=int(workers)) as ex:
        list(ex.map(one, todo))
    save(s)
    print(f"  walked {done}; total {len(s['channels'])}/{len(s['playlists'])}; "
          f"quota {c.ledger.remaining()}")


def cmd_report():
    s = load()
    live = {k: v for k, v in s["channels"].items() if "error" not in v}
    pvd = [(cid, v["domains"]) for cid, ch in live.items() for v in ch["videos"]]
    rep = unmapped_domain_report(pvd, sponsorship.NON_SPONSOR_DOMAINS)
    Path("data").mkdir(exist_ok=True)
    Path("data/recon_unmapped_domains.json").write_text(json.dumps(
        [{"domain": d, "videos": n, "channels": ch} for d, n, ch in rep],
        indent=2))
    print(f"channels {len(live)}, videos {len(pvd)}, unmapped domains {len(rep)}")
    print(f"\n  {'domain':<30} {'vids':>5} {'chans':>6}")
    for d, n, ch in rep[:25]:
        print(f"  {d:<30} {n:>5} {ch:>6}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "walk": cmd_walk(*(sys.argv[2:4] or [60]))
    else: {"playlists": cmd_playlists, "report": cmd_report}[cmd]()
