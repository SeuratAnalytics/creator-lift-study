"""Offline tests for snapshot loading and frozen-artifact integrity.

No credentials, no network. Synthetic CSVs written to a temp dir.
"""
import sys, tempfile, csv, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.snapshot import (
    load_snapshot, resolve_assignment, verify_frozen, record_hashes,
    sha256_file, SnapshotError, IntegrityError, NotFrozen,
    CATEGORIES, PER_CATEGORY, CATEGORY_FLOOR, REQUIRED_COLUMNS,
)

DATE = "2026-08-27"


def _write(rows, path, header=None):
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header or REQUIRED_COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def _row(cat, rank, cid, assigned, name="N", handle="@h", subs=1000):
    return {"category": cat, "rank": rank, "channel_name": name,
            "channel_handle": handle, "channel_id": cid, "subscribers": subs,
            "assigned_category": assigned, "captured_at": DATE,
            "source_url": "https://socialblade.com/x"}


def _full(extra=None, drop=None):
    """A complete 150-per-category snapshot, optionally perturbed."""
    rows = []
    for k, cat in enumerate(CATEGORIES):
        # index the category, not its first two letters: Finance and Fitness
        # both start "Fi" and would collide into one channel.
        n = PER_CATEGORY - (1 if drop == cat else 0)
        for i in range(1, n + 1):
            cid = f"UCc{k}n{i:04d}"
            rows.append(_row(cat, i, cid, cat))
    rows.extend(extra or [])
    return rows


def test_assignment_rule_lowest_rank_wins():
    assert resolve_assignment([("Technology", 40), ("Lifestyle", 3)]) == "Lifestyle"


def test_assignment_rule_ties_break_alphabetically():
    assert resolve_assignment([("Technology", 7), ("Food", 7)]) == "Food"
    assert resolve_assignment([("Gaming", 2), ("Finance", 2)]) == "Finance"


def test_loads_a_well_formed_snapshot():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "channels.csv"
        _write(_full(), p)
        snap = load_snapshot(p)
        assert snap.captured_at == DATE
        assert len(snap.channels) == PER_CATEGORY * len(CATEGORIES)
        assert snap.sha256 == sha256_file(p)


def test_dual_membership_yields_one_channel_assigned_by_rule():
    """A channel ranked in two categories appears once, in the better rank."""
    dual = [_row("Technology", 5, "UCdual", "Lifestyle", name="Dual"),
            _row("Lifestyle", 2, "UCdual", "Lifestyle", name="Dual")]
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "channels.csv"
        # drop one from each so per-category ranked counts stay at 150
        rows = [r for r in _full(drop=None)
                if not (r["category"] == "Technology" and r["rank"] == 5)
                and not (r["category"] == "Lifestyle" and r["rank"] == 2)]
        _write(rows + dual, p)
        snap = load_snapshot(p)
        ch = [c for c in snap.channels if c.channel_id == "UCdual"][0]
        assert ch.category == "Lifestyle" and ch.rank == 2
        assert ch.memberships == (("Lifestyle", 2), ("Technology", 5))
        assert sum(1 for c in snap.channels if c.channel_id == "UCdual") == 1


def test_file_may_not_assert_an_assignment_the_rule_does_not_produce():
    """The whole point of recomputing: a hand-edited assignment is an error."""
    bad = [_row("Technology", 5, "UCdual", "Technology", name="Dual"),
           _row("Lifestyle", 2, "UCdual", "Technology", name="Dual")]
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "channels.csv"
        rows = [r for r in _full()
                if not (r["category"] == "Technology" and r["rank"] == 5)
                and not (r["category"] == "Lifestyle" and r["rank"] == 2)]
        _write(rows + bad, p)
        try:
            load_snapshot(p)
        except SnapshotError as e:
            assert "rule yields" in str(e)
            return
        raise AssertionError("should have rejected the declared assignment")


def test_mixed_capture_dates_rejected():
    rows = _full()
    rows[0] = dict(rows[0], captured_at="2026-08-26")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "channels.csv"
        _write(rows, p)
        try:
            load_snapshot(p)
        except SnapshotError as e:
            assert "one fixed date" in str(e)
            return
        raise AssertionError("should have rejected mixed captured_at")


def test_blank_channel_id_rejected():
    rows = _full()
    rows[0] = dict(rows[0], channel_id="")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "channels.csv"
        _write(rows, p)
        try:
            load_snapshot(p)
        except SnapshotError as e:
            assert "channel_id" in str(e)
            return
        raise AssertionError("should have rejected a blank channel_id")


def test_missing_column_rejected():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "channels.csv"
        header = [c for c in REQUIRED_COLUMNS if c != "channel_id"]
        rows = [{k: v for k, v in r.items() if k != "channel_id"} for r in _full()]
        _write(rows, p, header=header)
        try:
            load_snapshot(p)
        except SnapshotError as e:
            assert "channel_id" in str(e)
            return
        raise AssertionError("should have rejected the missing column")


def _short(cat, n):
    """A snapshot where `cat` supplies only n ranked rows."""
    rows = []
    for k, c in enumerate(CATEGORIES):
        total = n if c == cat else PER_CATEGORY
        for i in range(1, total + 1):
            rows.append(_row(c, i, f"UCc{k}n{i:04d}", c))
    return rows


def test_category_between_floor_and_150_is_taken_in_full():
    """Plan 3.1: take all available and publish the count. Not an error."""
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "channels.csv"
        _write(_short("Finance", 90), p)
        snap = load_snapshot(p)
        assert snap.ranked_counts["Finance"] == 90
        assert snap.short_categories == {"Finance": 90}
        assert snap.excluded_categories == {}
        assert sum(1 for c in snap.channels if c.category == "Finance") == 90


def test_category_below_floor_is_excluded_from_the_study():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "channels.csv"
        _write(_short("Fitness", CATEGORY_FLOOR - 1), p)
        snap = load_snapshot(p)
        assert snap.excluded_categories == {"Fitness": CATEGORY_FLOOR - 1}
        assert all(c.category != "Fitness" for c in snap.channels)
        # the count is still carried so it can be reported alongside results
        assert snap.ranked_counts["Fitness"] == CATEGORY_FLOOR - 1


def test_floor_is_inclusive():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "channels.csv"
        _write(_short("Food", CATEGORY_FLOOR), p)
        snap = load_snapshot(p)
        assert snap.excluded_categories == {}
        assert snap.short_categories == {"Food": CATEGORY_FLOOR}


def test_more_than_150_rejected():
    rows = _full() + [_row("Gaming", 151, "UCextra", "Gaming")]
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "channels.csv"
        _write(rows, p)
        try:
            load_snapshot(p)
        except SnapshotError as e:
            assert "more than the top" in str(e)
            return
        raise AssertionError("should have rejected an oversized category")


def test_verify_frozen_raises_when_nothing_recorded():
    with tempfile.TemporaryDirectory() as d:
        try:
            verify_frozen(root=Path(d), path=Path(d) / "h.json")
        except NotFrozen:
            return
        raise AssertionError("should have raised NotFrozen")


def test_verify_frozen_allows_prefreeze_when_not_required():
    with tempfile.TemporaryDirectory() as d:
        assert verify_frozen(root=Path(d), path=Path(d) / "h.json",
                             require=False) == {}


def test_modified_artifact_refuses_to_run():
    """The mechanic that turns 'we froze it' into something checkable."""
    with tempfile.TemporaryDirectory() as d:
        root, rec = Path(d), Path(d) / "h.json"
        import src.snapshot as sn
        for name in sn.FROZEN_ARTIFACTS:
            f = root / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("original")
        record_hashes(root=root, path=rec)
        verify_frozen(root=root, path=rec)              # clean
        (root / "channels.csv").write_text("tampered")  # edit after freeze
        try:
            verify_frozen(root=root, path=rec)
        except IntegrityError as e:
            assert "MODIFIED since freeze" in str(e) and "channels.csv" in str(e)
            return
        raise AssertionError("should have refused to run")


if __name__ == "__main__":
    p = f = 0
    for n, fn in sorted(globals().items()):
        if n.startswith("test_") and callable(fn):
            try:
                fn(); print(f"  pass  {n}"); p += 1
            except Exception as e:
                print(f"  FAIL  {n}: {e}"); f += 1
    print(f"\n{p} passed, {f} failed")
    sys.exit(1 if f else 0)
