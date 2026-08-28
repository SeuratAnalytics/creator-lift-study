"""Find the subscriber floor yielding ~300 channels per category (plan 3.1 v1.18).

Free previews only. Same procedure as the 150 tuning: preview quotes cost for
the whole matching set, so tune the floor until the match count is close to the
target and the quote becomes the real cost.
"""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent / ".env")
from src.channelcrawler import ChannelCrawlerClient, CategoryQuery

CATEGORIES = [("Technology","Tech, AI & Software"), ("Fashion","Fashion"),
              ("Food","Food, Drink & Cooking"), ("Fitness","Fitness"),
              ("Gaming","Gaming"), ("Finance","Finance & Cryptocurrency")]
TARGET, TOL_HI = 300, 310
OUT = Path("data/frame_tuning_300.json")

def tune(c, study, ai):
    lo, hi, best = 1_000, 100_000_000, None
    for _ in range(40):
        mid = (lo+hi)//2
        r = c.preview(CategoryQuery(study, ai, subscribers_min=mid)); time.sleep(0.7)
        if r.total_results >= TARGET:
            best = (mid, r.total_results, r.credit_cost); lo = mid+1
        else: hi = mid-1
        if best and TARGET <= best[1] <= TOL_HI: break
        if lo > hi: break
    return best

if __name__ == "__main__":
    c = ChannelCrawlerClient()
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    print(f"  {'category':<12} {'subs_min':>12} {'matches':>8} {'credits':>8}")
    tot = 0.0
    for study, ai in CATEGORIES:
        if study in out:
            r = out[study]; tot += r["credit_cost"]
            print(f"  {study:<12} {r['subscribers_min']:>12,} {r['matches']:>8} {r['credit_cost']:>8.1f}  (cached)")
            continue
        b = tune(c, study, ai)
        if not b: print(f"  {study:<12} could not reach {TARGET}"); continue
        mn, n, cost = b; tot += cost
        out[study] = {"ai_category": ai, "subscribers_min": mn, "matches": n, "credit_cost": cost}
        OUT.parent.mkdir(exist_ok=True); OUT.write_text(json.dumps(out, indent=2, sort_keys=True))
        print(f"  {study:<12} {mn:>12,} {n:>8} {cost:>8.1f}")
    print(f"\n  full 300/category cost: {tot:.1f} credits")
    print(f"  already captured 900 channels; incremental need ~90.0")
