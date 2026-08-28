"""Write channels.csv from the captured frame, plan 3.1 schema."""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from src.snapshot import resolve_assignment, REQUIRED_COLUMNS

CAPTURED = "2026-08-27"
SRC = "https://api.channelcrawler.com/v1/channels/search"

s = json.load(open("data/frame_state.json"))
s300 = json.load(open("data/frame_state_300.json"))
# merge the 151-300 band into each category; the sets nest, so this is a
# concatenation rather than a union needing dedupe
for cat, rows in s300["results"].items():
    s["results"][cat] = s["results"].get(cat, []) + rows
tune = json.load(open("data/frame_tuning_300.json"))

# one membership row per (channel, category), ranked within category by
# subscribers descending, which is the order the source returned them in
memberships = {}   # channel_id -> {"info":..., "cats":[(cat,rank)]}
for cat, rows in s["results"].items():
    ranked = sorted(rows, key=lambda r: -int(r["core"]["subscribers"]))
    for i, r in enumerate(ranked, 1):
        cid = r["core"]["channel_id"]
        rec = memberships.setdefault(cid, {"info": r, "cats": []})
        rec["cats"].append((cat, i))

out = []
for cid, rec in memberships.items():
    core = rec["info"]["core"]
    prof = rec["info"].get("profile") or {}
    assigned = resolve_assignment(rec["cats"])
    for cat, rank in sorted(rec["cats"]):
        out.append({
            "category": cat, "rank": rank,
            "channel_name": core.get("title", ""),
            "channel_handle": prof.get("username", ""),
            "channel_id": cid,
            "subscribers": int(core["subscribers"]),
            "assigned_category": assigned,
            "captured_at": CAPTURED,
            "source_url": f"{SRC}?ai_category={tune[cat]['ai_category']}"
                          f"&country=US&sort=subscribers_desc"
                          f"&total_subscribers_min={tune[cat]['subscribers_min']}",
        })
out.sort(key=lambda r: (r["category"], r["rank"]))
with open("channels.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=REQUIRED_COLUMNS)
    w.writeheader(); w.writerows(out)

dupes = sum(1 for r in memberships.values() if len(r["cats"]) > 1)
print(f"rows {len(out)}, distinct channels {len(memberships)}, "
      f"multi-category {dupes}")
