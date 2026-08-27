"""Tests for the invariants that can be checked without credentials.

These cover the properties the pre-analysis plan actually depends on:
payload determinism, fingerprint stability, keyword validation, and the
cross-pull variance arithmetic that drives the section 3.3.5 exclusion.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.dfs_client import SeriesRequest
from src.trends import _pointwise


def test_keyword_order_does_not_change_payload():
    a = SeriesRequest.build(["nordvpn", "surfshark", "vpn"], "2026-01-01", "2026-04-14")
    b = SeriesRequest.build(["vpn", "nordvpn", "surfshark"], "2026-01-01", "2026-04-14")
    assert a.payload() == b.payload()
    assert a.fingerprint() == b.fingerprint()


def test_case_and_whitespace_normalized():
    a = SeriesRequest.build([" NordVPN "], "2026-01-01", "2026-04-14")
    b = SeriesRequest.build(["nordvpn"], "2026-01-01", "2026-04-14")
    assert a.fingerprint() == b.fingerprint()


def test_different_composition_changes_fingerprint():
    """The point of the fingerprint: adding a keyword rescales every series
    in the request, so it must be a different series identity."""
    a = SeriesRequest.build(["nordvpn", "surfshark"], "2026-01-01", "2026-04-14")
    b = SeriesRequest.build(["nordvpn", "surfshark", "vpn"], "2026-01-01", "2026-04-14")
    assert a.fingerprint() != b.fingerprint()


def test_different_window_changes_fingerprint():
    a = SeriesRequest.build(["nordvpn"], "2026-01-01", "2026-04-14")
    b = SeriesRequest.build(["nordvpn"], "2026-01-02", "2026-04-14")
    assert a.fingerprint() != b.fingerprint()


def test_forbidden_characters_rejected():
    for bad in ["a,b", "x+y", "foo!", "a-b", "q(z)"]:
        try:
            SeriesRequest.build([bad], "2026-01-01", "2026-04-14")
        except ValueError:
            continue
        raise AssertionError(f"should have rejected {bad!r}")


def test_too_many_keywords_rejected():
    try:
        SeriesRequest.build(["a1", "b2", "c3", "d4", "e5", "f6"], "2026-01-01", "2026-04-14")
    except ValueError:
        return
    raise AssertionError("should have rejected 6 keywords")


def test_pointwise_mean_and_cv():
    dates = ["2026-01-01", "2026-01-02"]
    pulls = [
        {"2026-01-01": 100.0, "2026-01-02": 50.0},
        {"2026-01-01": 100.0, "2026-01-02": 60.0},
        {"2026-01-01": 100.0, "2026-01-02": 40.0},
    ]
    means, cvs = _pointwise(pulls, dates)
    assert means[0] == 100.0
    assert means[1] == 50.0
    # Day one is identical across pulls, so contributes zero dispersion.
    assert cvs[0] == 0.0
    # Day two: stdev of [50,60,40] is 10, mean 50, so cv 0.2.
    assert abs(cvs[1] - 0.2) < 1e-9


def test_missing_point_is_not_imputed():
    """A date absent from any pull yields None, not a silent average of the
    pulls that did return it. Missing and zero are different and the
    zero-fraction exclusion depends on the difference."""
    dates = ["2026-01-01"]
    pulls = [{"2026-01-01": 10.0}, {"2026-01-01": None}, {"2026-01-01": 12.0}]
    means, cvs = _pointwise(pulls, dates)
    assert means[0] is None
    assert cvs == []


def test_zero_values_excluded_from_cv_but_kept_in_mean():
    dates = ["2026-01-01"]
    pulls = [{"2026-01-01": 0.0}, {"2026-01-01": 0.0}]
    means, cvs = _pointwise(pulls, dates)
    assert means[0] == 0.0
    assert cvs == []  # cv undefined at zero, must not divide


if __name__ == "__main__":
    passed = failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"  pass  {name}")
                passed += 1
            except Exception as exc:
                print(f"  FAIL  {name}: {exc}")
                failed += 1
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
