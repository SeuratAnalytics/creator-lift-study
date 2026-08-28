"""How many events does each candidate 30-day band yield, and each width?"""
import sys
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_events import load_videos, WORDS
from src.events import build_candidates, apply_exclusions, summarise
from src.snapshot import load_snapshot
from src.events import snapshot_identity_set

snap = load_snapshot()
cat = {c.channel_id: c.category for c in snap.channels}
handle = {c.channel_id: c.channel_handle for c in snap.channels}
name = {c.channel_id: c.channel_name for c in snap.channels}

def score(a, b):
    v = load_videos(a, b)
    for x in v:
        x["channel_handle"] = handle.get(x["channel_id"], "")
        x["channel_name"] = name.get(x["channel_id"], "")
    ev = apply_exclusions(build_candidates(v, cat, snapshot_identities=snapshot_identity_set(snap))[0], WORDS)
    return summarise(ev), len(v)

print("=== 30-day bands across the recon window ===")
print(f"  {'band':<26} {'videos':>7} {'events':>7} {'brands':>7} {'creators':>9}")
start = date(2026, 5, 27)
while start + timedelta(days=29) <= date(2026, 8, 27):
    a, b = start.isoformat(), (start + timedelta(days=29)).isoformat()
    s, nv = score(a, b)
    print(f"  {a} to {b}  {nv:>7,} {s['included']:>7} "
          f"{s['distinct_brands']:>7} {s['distinct_creators']:>9}")
    start += timedelta(days=15)

print("\n=== band width, all ending 2026-08-27 ===")
print(f"  {'width':<8} {'videos':>7} {'events':>7} {'brands':>7} {'creators':>9} {'age spread':>11}")
for w in (30, 45, 60, 90):
    a = (date(2026, 8, 27) - timedelta(days=w - 1)).isoformat()
    s, nv = score(a, "2026-08-27")
    print(f"  {w:>3}d    {nv:>7,} {s['included']:>7} {s['distinct_brands']:>7} "
          f"{s['distinct_creators']:>9} {str(w)+' days':>11}")
