"""Smoke test against trial credit. Answers handoff brief section 6.

Single entry point. Supersedes smoke.py, whose blocking poll loop could not
survive in an environment that tears down the shell when a command returns.
Standard-queue latency is up to 45 minutes by design, so retrieval here is
split into post and collect steps that are resumable across invocations.

What that changes: WHEN we poll. Nothing else. Requests are built by
SeriesRequest.build, payloads and fingerprints are unchanged, and raw JSON is
persisted before any parsing.

Plan v1.1 amendments implemented here:
  1. One keyword per outcome request (config.MAX_KEYWORDS_PER_OUTCOME_REQUEST).
     Trends normalizes 0-100 within a request, so the first run's batching let
     the largest brand in each batch decide whether the others cleared the
     section 3.3.5 floor. The seventeen probe brands now go out singly.
  3. Cache separation. The two identical requests of the cache probe are
     posted as SEPARATE submissions, the first collected before the second is
     posted. Batching them together would let DataForSEO dedupe or serve both
     from one upstream fetch, and an identical pair would then prove nothing.
     This ordering is enforced below rather than left to the caller.

Usage, in order:
  python smoke_runner.py post-main    # verify + volume floor + entity probes
  python smoke_runner.py collect      # repeat until nothing outstanding
  python smoke_runner.py post-cache-a
  python smoke_runner.py collect
  python smoke_runner.py post-cache-b
  python smoke_runner.py collect
  python smoke_runner.py report
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from dotenv import load_dotenv; load_dotenv()
except ImportError:
    pass

from src import config, verify
from src.dfs_client import DFSClient, SeriesRequest, extract_graph

STATE = Path("data/smoke_state_run2.json")

# Representative creator-sponsored brands across the categories in the donor
# mapping. The question is how many clear the plan 3.3.5 volume floor.
PROBE_BRANDS = [
    "nordvpn", "surfshark", "incogni",          # Technology
    "vuori", "quince", "tecovas",               # Lifestyle
    "olipop", "magic spoon", "javy coffee",     # Food
    "ag1", "legion athletics", "whoop",         # Fitness
    "secretlab", "gamer supps",                 # Gaming
    "chime", "rocket money", "monarch money",   # Finance
]

# Donor mapping section 9: pool entries that are common English words in
# other contexts. Plan 3.3.3 requires a brand-specific topic entity rather
# than a raw search string; where none exists the donor is dropped.
AMBIGUOUS_DONORS = ["public", "stash", "article", "future", "purple"]

WINDOW = ("2026-01-01", "2026-04-14")  # 104 days, daily granularity

# Cache probe keyword. Posted twice as separate submissions.
CACHE_PROBE_KEYWORD = "olipop"
CACHE_PULL_A = 90
CACHE_PULL_B = 91

PLANNED_TASKS = 1 + len(PROBE_BRANDS) + len(AMBIGUOUS_DONORS) + 2  # = 25


# ---------- request construction ----------

def main_requests() -> list[tuple[str, SeriesRequest, int]]:
    """(key, request, pull_index) for the first submission."""
    out = [("verify", verify.probe_request(), 0)]
    for kw in PROBE_BRANDS:
        out.append((f"floor:{kw}", SeriesRequest.build([kw], *WINDOW), 0))
    for kw in AMBIGUOUS_DONORS:
        out.append((f"entity:{kw}", SeriesRequest.build([kw], *WINDOW), 0))
    return out


def cache_request(pull_index: int) -> tuple[str, SeriesRequest, int]:
    key = "cacheA" if pull_index == CACHE_PULL_A else "cacheB"
    return (key, SeriesRequest.build([CACHE_PROBE_KEYWORD], *WINDOW), pull_index)


# ---------- state ----------

def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"tasks": {}, "opening_balance": None}


def save_state(state: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2, sort_keys=True))


def _collected(state: dict, key: str) -> bool:
    return bool(state["tasks"].get(key, {}).get("collected"))


# ---------- post ----------

def _post_group(client: DFSClient, state: dict,
                group: list[tuple[str, SeriesRequest, int]]) -> None:
    pending = [g for g in group if g[0] not in state["tasks"]]
    if not pending:
        print("already posted; nothing to do")
        return

    # Balance precheck for the WHOLE run, not this group. Refuse to begin a
    # run we cannot finish: a partial pull with no record of where it stopped
    # would define the sample by when the money ran out.
    if state.get("opening_balance") is None:
        state["opening_balance"] = client.balance()
        print(f"opening balance: ${state['opening_balance']:.4f}")
        client.require_balance(PLANNED_TASKS)
        print(f"reserved for {PLANNED_TASKS} tasks")

    body = [req.payload() for _, req, _ in pending]
    posted = client._post(config.TRENDS_POST, body)
    if posted.get("status_code") != 20000:
        raise RuntimeError(f"task_post failed: {posted.get('status_message')}")

    print(f"posting {len(pending)} task(s)")
    for (key, req, pull), task in zip(pending, posted["tasks"]):
        fp = req.fingerprint()
        client._persist("post", fp, pull,
                        {"tasks": [task], "status_code": posted["status_code"]})
        if task.get("status_code") not in (20000, 20100):
            raise RuntimeError(f"task rejected: {task.get('status_message')}")
        state["tasks"][key] = {
            "id": task["id"], "fingerprint": fp, "pull_index": pull,
            "keywords": list(req.keywords), "collected": False,
        }
        print(f"  {key:<24} {task['id']}")
    save_state(state)


def cmd_post_main() -> None:
    client = DFSClient()
    state = load_state()
    _post_group(client, state, main_requests())


def cmd_post_cache_a() -> None:
    client = DFSClient()
    state = load_state()
    outstanding = [k for k in state["tasks"] if not _collected(state, k)]
    if outstanding:
        raise SystemExit(
            "refusing to post cache probe A: the main submission is still "
            f"outstanding ({len(outstanding)} task(s)). The cache probe must be "
            "its own submission. Run collect first."
        )
    _post_group(client, state, [cache_request(CACHE_PULL_A)])


def cmd_post_cache_b() -> None:
    client = DFSClient()
    state = load_state()
    # The ordering constraint that makes this probe meaningful.
    if not _collected(state, "cacheA"):
        raise SystemExit(
            "refusing to post cache probe B: probe A is not collected yet. "
            "The two identical requests must be separate submissions, the "
            "first fully collected before the second is posted, or DataForSEO "
            "may dedupe them or serve both from one upstream fetch and an "
            "identical pair would prove nothing (plan v1.1 amendment 3)."
        )
    _post_group(client, state, [cache_request(CACHE_PULL_B)])


# ---------- collect ----------

def cmd_collect() -> None:
    client = DFSClient()
    state = load_state()
    outstanding = 0
    for key, rec in sorted(state["tasks"].items()):
        if rec.get("collected"):
            continue
        got = client._get(f"{config.TRENDS_GET}/{rec['id']}")
        status = got.get("tasks", [{}])[0].get("status_code")
        if status == 20000:
            client._persist("get", rec["fingerprint"], rec["pull_index"], got)
            rec["collected"] = True
            print(f"  {key:<24} collected")
        elif status in (40601, 40602):
            outstanding += 1
        else:
            client._persist("err", rec["fingerprint"], rec["pull_index"], got)
            print(f"  {key:<24} FAILED: {got['tasks'][0].get('status_message')}")
    save_state(state)
    print(f"{outstanding} task(s) still outstanding")


# ---------- report ----------

def _raw_for(state: dict, key: str) -> dict:
    rec = state["tasks"][key]
    pat = f"get_{rec['fingerprint']}_pull{rec['pull_index']}_*.json"
    hits = sorted(config.RAW_DIR.glob(pat))
    if not hits:
        raise FileNotFoundError(f"no collected raw for {key} ({pat})")
    return json.loads(hits[-1].read_text())


def _series(state: dict, key: str) -> dict:
    graph = extract_graph(_raw_for(state, key))
    return next(iter(graph.values()))


def _stats(series: dict) -> tuple[int, float, float, int]:
    vals = [v for v in series.values() if v is not None]
    zeros = sum(1 for v in vals if v == 0) / len(vals) if vals else 1.0
    return len(vals), zeros, (max(vals) if vals else 0), len(set(vals))


def cmd_report() -> None:
    client = DFSClient()
    state = load_state()

    print("1. endpoint verification")
    report = verify.evaluate_probe(_raw_for(state, "verify"))
    print(f"   path={report.endpoint_path} se={report.search_engine}")
    print(f"   probe peaked month {report.peak_month}, {report.n_points} points")
    print("   PASS: real Google Trends\n")

    print("2. volume floor, ONE KEYWORD PER REQUEST")
    print("   Each series is normalized against itself, so max is 100 by")
    print("   construction and carries no volume signal. 'uniq' is the count")
    print("   of distinct values: a coarse series is a low-volume one.")
    rows = []
    for kw in PROBE_BRANDS:
        n, z, mx, uniq = _stats(_series(state, f"floor:{kw}"))
        rows.append((kw, n, z, mx, uniq))
    print(f"\n   {'keyword':<20} {'pts':>5} {'zero%':>7} {'max':>5} {'uniq':>5}  floor")
    for kw, n, z, mx, uniq in sorted(rows, key=lambda r: r[2]):
        ok = "pass" if z <= config.MAX_ZERO_FRACTION else "EXCLUDED"
        print(f"   {kw:<20} {n:>5} {z*100:>6.1f}% {mx:>5.0f} {uniq:>5}  {ok}")
    survivors = sum(1 for r in rows if r[2] <= config.MAX_ZERO_FRACTION)
    print(f"\n   {survivors}/{len(rows)} clear the zero-fraction floor\n")

    print("3. cache probe: is repeated pulling measuring anything?")
    print("   Trends caches per address for ~24h and DataForSEO resells it.")
    print("   If either layer caches, the plan 4.2 five-pull protocol returns")
    print("   the same bytes five times, CV comes out zero by construction,")
    print("   and 3.3.5 excludes nothing while appearing to test everything.")
    a = _series(state, "cacheA")
    b = _series(state, "cacheB")
    days = sorted(set(a) & set(b))
    diffs = [d for d in days if a[d] != b[d]]
    print(f"\n   identical request, two separate submissions, "
          f"{len(days)} shared days")
    print(f"   days differing: {len(diffs)}")
    if not diffs:
        print("   RESULT: identical. Caching is live somewhere in the chain.")
        print("   The five-pull protocol as written measures nothing, and")
        print("   plan 4.2 needs pulls separated by more than the cache TTL.")
    else:
        pct = 100 * len(diffs) / len(days)
        devs = [abs(a[d] - b[d]) for d in diffs]
        print(f"   RESULT: values differ on {pct:.1f}% of days. Sampling")
        print("   variation is observable and the repeated-pull protocol is")
        print("   measuring something real.")
        print(f"   mean absolute difference on differing days: "
              f"{sum(devs)/len(devs):.2f} index points")
        print(f"   e.g. {[(d, a[d], b[d]) for d in diffs[:4]]}")

    # Third observation, free: the volume-floor pull of the same keyword was
    # a third separate submission of the identical request.
    try:
        c = _series(state, f"floor:{CACHE_PROBE_KEYWORD}")
        dac = [d for d in sorted(set(a) & set(c)) if a[d] != c[d]]
        print(f"   corroboration: the volume-floor pull of "
              f"{CACHE_PROBE_KEYWORD!r} was a third separate submission of "
              f"the same request; it differs from A on {len(dac)} day(s)")
    except (KeyError, FileNotFoundError):
        pass

    print("\n4. entity resolution for ambiguous donor names")
    print("   NOTE: this endpoint returns no entity or topic metadata, only")
    print("   the echoed raw string. These pulls show how the STRING behaves,")
    print("   which is evidence but not proof of what plan 3.3.3 requires.")
    print(f"\n   {'term':<12} {'pts':>5} {'zero%':>7} {'uniq':>5}  reads as")
    for kw in AMBIGUOUS_DONORS:
        n, z, mx, uniq = _stats(_series(state, f"entity:{kw}"))
        # A common word carries high, dense, smooth volume; a small brand
        # string is coarse and gappy.
        reads = "common word (dense, smooth)" if uniq >= 40 and z == 0 else (
                "sparse//coarse - brand-scale or unresolved")
        print(f"   {kw:<12} {n:>5} {z*100:>6.1f}% {uniq:>5}  {reads}")
    print("\n   check_url for manual entity confirmation in the Trends UI:")
    for kw in AMBIGUOUS_DONORS:
        url = _raw_for(state, f"entity:{kw}")["tasks"][0]["result"][0].get("check_url")
        print(f"     {kw:<10} {url}")

    opening = state.get("opening_balance")
    closing = client.balance()
    if opening is not None:
        print(f"\nspent this run: ${opening - closing:.4f}  "
              f"(opening ${opening:.4f}, balance ${closing:.4f})")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    {
        "post-main": cmd_post_main,
        "post-cache-a": cmd_post_cache_a,
        "post-cache-b": cmd_post_cache_b,
        "collect": cmd_collect,
        "report": cmd_report,
    }[cmd]()
