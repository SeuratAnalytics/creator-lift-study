"""Capture ranks 151-300 per category, plan 3.1 v1.18.

The 300-floor sits below the 150-floor, so the sets nest and only the
increment needs buying: total_subscribers_min at the new floor, max at the old
one, which returns exactly the band already missing. 900 channels, 90 credits,
against 1800 x 0.1 = 180 to recapture everything.
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent / ".env")
from src.channelcrawler import ChannelCrawlerClient, CategoryQuery, PAGE_SIZE

CATEGORIES = [("Technology","Tech, AI & Software"), ("Fashion","Fashion"),
              ("Food","Food, Drink & Cooking"), ("Fitness","Fitness"),
              ("Gaming","Gaming"), ("Finance","Finance & Cryptocurrency")]
STATE = Path("data/frame_state_300.json")

def main(only=None):
    t150 = json.loads(Path("data/frame_tuning.json").read_text())
    t300 = json.loads(Path("data/frame_tuning_300.json").read_text())
    c = ChannelCrawlerClient(budget=200)
    s = json.loads(STATE.read_text()) if STATE.exists() else {"results": {}}
    for study, ai in CATEGORIES:
        if only and study != only: continue
        have = s["results"].get(study) or []
        if len(have) >= 150:
            print(f"  {study:<12} already captured ({len(have)}); skipping"); continue
        q = CategoryQuery(study, ai,
                          subscribers_min=t300[study]["subscribers_min"],
                          subscribers_max=t150[study]["subscribers_min"] - 1,
                          limit=150)
        pv = c.preview(q)
        print(f"  {study:<12} preview {pv.total_results} matches, {pv.credit_cost:.1f} credits")
        try:
            rows = c.search(q, resume_rows=have, min_required=1)
        except Exception as e:
            print(f"  {study:<12} {type(e).__name__}: {str(e)[:110]}"); continue
        s["results"][study] = rows
        STATE.parent.mkdir(exist_ok=True)
        STATE.write_text(json.dumps(s))
        print(f"  {study:<12} captured {len(rows)}, billed {c.spent_pages:.1f} this run")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
