"""Find, by free preview only, the subscriber floor that yields ~150 channels.

Plan 3.1 requires the top 150 US channels per category by subscriber count.
Preview quotes cost against the whole matching set rather than the requested
limit, so a bare category filter quotes thousands of credits for tens of
thousands of matches. Setting `total_subscribers_min` to the floor at which
about 150 channels remain makes the quoted cost the real cost, and because the
filter is a floor and the sort is descending, those 150 ARE the top 150.

Every call here is free.
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent / ".env")
from src.channelcrawler import ChannelCrawlerClient, CategoryQuery

CATEGORIES = [
    ("Technology", "Tech, AI & Software"),
    ("Fashion",    "Fashion"),
    ("Food",       "Food, Drink & Cooking"),
    ("Fitness",    "Fitness"),
    ("Gaming",     "Gaming"),
    ("Finance",    "Finance & Cryptocurrency"),
]
TARGET = 150
# Tolerance is tight on purpose. Preview quotes cost against the matching set;
# a paid search returns only `limit`. Whether billing follows matches or
# returns is not documented and there is no balance endpoint to check against,
# so the two are made to coincide: tune until matches is as close to 150 as the
# subscriber granularity allows, and both readings give the same number.
TOL_HI = 155

def tune(c, study, ai):
    lo, hi = 1_000, 100_000_000
    best = None
    import time
    for _ in range(40):
        mid = (lo + hi) // 2
        r = c.preview(CategoryQuery(study, ai, subscribers_min=mid))
        time.sleep(0.7)
        if r.total_results >= TARGET:
            best = (mid, r.total_results, r.credit_cost)
            lo = mid + 1          # push the floor up, fewer channels
        else:
            hi = mid - 1
        if best and TARGET <= best[1] <= TOL_HI:
            break
        if lo > hi:
            break
    return best

if __name__ == "__main__":
    c = ChannelCrawlerClient()
    prev = Path("data/frame_tuning.json")
    out = json.loads(prev.read_text()) if prev.exists() else {}
    print(f"{'category':<12} {'subs_min':>12} {'matches':>8} {'credits':>8}")
    total = 0.0
    for study, ai in CATEGORIES:
        if study in out:
            r = out[study]
            total += r["credit_cost"]
            print(f"{study:<12} {r['subscribers_min']:>12,} {r['matches']:>8} "
                  f"{r['credit_cost']:>8.1f}  (cached)")
            continue
        b = tune(c, study, ai)
        if not b:
            print(f"{study:<12} {'--':>12} {'<150':>8}   shortfall rule applies")
            continue
        mn, n, cost = b
        total += cost
        out[study] = {"ai_category": ai, "subscribers_min": mn,
                      "matches": n, "credit_cost": cost}
        Path("data").mkdir(exist_ok=True)
        Path("data/frame_tuning.json").write_text(json.dumps(out, indent=2, sort_keys=True))
        print(f"{study:<12} {mn:>12,} {n:>8} {cost:>8.1f}")
    print(f"\n  total quoted: {total:.1f} credits (budget 90, held 100)")
    Path("data").mkdir(exist_ok=True)
    Path("data/frame_tuning.json").write_text(json.dumps(out, indent=2, sort_keys=True))
