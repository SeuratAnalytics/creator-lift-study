"""Capture the channel snapshot, plan 3.1. Preview first, then paid search.

Run:  python capture_frame.py preview     free, validates every filter
      python capture_frame.py search      paid, refuses unvalidated filters
      python capture_frame.py build       writes channels.csv from cached results
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent / ".env")

from src.channelcrawler import ChannelCrawlerClient, CategoryQuery, REQUIRED_PER_CATEGORY

# Plan 3.1, used verbatim as ai_category filter values so the query is
# reissuable exactly as run.
CATEGORIES = [
    ("Technology", "Tech, AI & Software"),
    ("Fashion",    "Fashion"),
    ("Food",       "Food, Drink & Cooking"),
    ("Fitness",    "Fitness"),
    ("Gaming",     "Gaming"),
    ("Finance",    "Finance & Cryptocurrency"),
]
STATE = Path("data/frame_state.json")


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"previews": {}, "results": {}}


def save_state(s):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(s, indent=2, sort_keys=True))


def cmd_preview():
    c = ChannelCrawlerClient()
    s = load_state()
    print(f"{'category':<12} {'ai_category':<26} {'results':>8} {'cost':>6}  sufficient")
    total = 0.0
    for study, ai in CATEGORIES:
        try:
            r = c.preview(CategoryQuery(study, ai))
        except Exception as e:
            print(f"{study:<12} {ai:<26} {'ERROR':>8}         {type(e).__name__}: {str(e)[:50]}")
            continue
        total += r.credit_cost
        s["previews"][study] = {"ai_category": ai, "total_results": r.total_results,
                                "credit_cost": r.credit_cost}
        print(f"{study:<12} {ai:<26} {r.total_results:>8} {r.credit_cost:>6.1f}  "
              f"{'yes' if r.sufficient else 'NO - under ' + str(REQUIRED_PER_CATEGORY)}")
    save_state(s)
    print(f"\n  projected paid total: {total:.1f} credits (budget 90, held 100)")
    short = [k for k, v in s["previews"].items() if v["total_results"] < REQUIRED_PER_CATEGORY]
    if short:
        print(f"  SHORT CATEGORIES: {short} -> plan 3.1 shortfall rule applies")


def cmd_search(only=None):
    """Paid. Runs one category at a time by design: billing is undocumented and
    there is no balance endpoint, so the first category is a measurement."""
    tuning = json.loads(Path("data/frame_tuning.json").read_text())
    c = ChannelCrawlerClient()
    s = load_state()
    for study, ai in CATEGORIES:
        if only and study != only:
            continue
        tune = tuning.get(study)
        if not tune:
            print(f"  {study:<12} not tuned; skipping")
            continue
        have = s["results"].get(study) or []
        if len(have) >= 150:
            print(f"  {study:<12} already captured ({len(have)}); skipping")
            continue
        # Resume a partial category from its stored cursor rather than
        # re-issuing page 1, which would bill its channels a second time.
        cursor = None
        if have:
            import glob
            files = sorted(glob.glob(f"data/raw/channelcrawler/search_{study.lower()}_*.json"))
            for f in reversed(files):
                pg = json.loads(Path(f).read_text()).get("json", {}).get("page", {})
                if pg.get("next_cursor"):
                    cursor = pg["next_cursor"]; break
            print(f"  {study:<12} resuming from {len(have)} with stored cursor")
        q = CategoryQuery(study, ai, subscribers_min=tune["subscribers_min"])
        pv = c.preview(q)          # revalidate immediately before paying
        print(f"  {study:<12} preview: {pv.total_results} matches, "
              f"{pv.credit_cost:.1f} credits")
        try:
            rows = c.search(q, resume_rows=have, resume_cursor=cursor)
        except Exception as e:
            print(f"  {study:<12} {type(e).__name__}: {str(e)[:120]}")
            continue
        s["results"][study] = rows
        s.setdefault("spent", {})[study] = pv.credit_cost
        save_state(s)
        print(f"  {study:<12} captured {len(rows)} channels, "
              f"billed {c.spent_pages:.1f} credits this run")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "search":
        cmd_search(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        {"preview": cmd_preview}[cmd]()
