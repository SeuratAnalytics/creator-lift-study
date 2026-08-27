"""Startup assertion: confirm we are talking to real Google Trends.

DataForSEO sells two similarly-named products. `keywords_data/google_trends`
wraps actual Google Trends. `keywords_data/dataforseo_trends` is a proprietary
index built from clickstream and indexed-content signals. Both return
plausible 0-100 series, so pointing at the wrong one is easy and silent.

It matters because the study's central claim is that a reader can reproduce
the number from public data. A proprietary index cannot be reproduced by
anyone outside the vendor, so retrieving from it would quietly void the
claim while producing output that looks entirely normal.

Two checks, cheap and independent:

1. Structural. The response echoes the API path and search engine it came
   from. Assert those name google_trends.
2. Behavioral. Pull a term with a well-known annual peak and confirm the
   series actually peaks there. This catches a mis-wired endpoint even if
   the metadata were ambiguous, and it also confirms the data is not
   degenerate.
"""

from __future__ import annotations

from dataclasses import dataclass

from .dfs_client import DFSClient, SeriesRequest, extract_graph


class VerificationFailed(RuntimeError):
    pass


# A term whose real Google Trends shape is not in dispute. December peak,
# low and flat the rest of the year.
PROBE_KEYWORD = "christmas tree"
PROBE_FROM = "2024-01-01"
PROBE_TO = "2024-12-31"
PROBE_PEAK_MONTH = 12


@dataclass
class VerificationReport:
    endpoint_path: str
    search_engine: str
    peak_month: int
    peak_value: float
    n_points: int
    structural_ok: bool
    behavioral_ok: bool

    @property
    def ok(self) -> bool:
        return self.structural_ok and self.behavioral_ok


def probe_request() -> SeriesRequest:
    """The verification probe request. Exposed so a caller that posts and
    collects in separate steps asks for exactly what verify_endpoint asks
    for."""
    return SeriesRequest.build([PROBE_KEYWORD], PROBE_FROM, PROBE_TO)


def verify_endpoint(client: DFSClient) -> VerificationReport:
    raw = client.fetch_series(probe_request(), pull_index=0)
    return evaluate_probe(raw)


def evaluate_probe(raw: dict) -> VerificationReport:
    """The checks themselves, on an already-retrieved response.

    Split out from verify_endpoint so that both the blocking path and a
    post-then-collect path run identical assertions rather than two copies
    that can drift.
    """
    task = raw["tasks"][0]
    path = "/".join(task.get("path", []))
    se = task.get("data", {}).get("se", "")
    structural_ok = "google_trends" in path and se == "google_trends"

    graph = extract_graph(raw)[PROBE_KEYWORD]
    points = {d: v for d, v in graph.items() if v is not None}
    if not points:
        raise VerificationFailed("probe returned no data points at all")

    peak_day = max(points, key=lambda d: points[d])
    peak_month = int(peak_day[5:7])
    behavioral_ok = peak_month == PROBE_PEAK_MONTH

    report = VerificationReport(
        endpoint_path=path,
        search_engine=se,
        peak_month=peak_month,
        peak_value=points[peak_day],
        n_points=len(points),
        structural_ok=structural_ok,
        behavioral_ok=behavioral_ok,
    )

    if not report.ok:
        raise VerificationFailed(
            "Endpoint verification failed. Refusing to proceed.\n"
            f"  path={path!r} se={se!r} (expected google_trends)\n"
            f"  probe {PROBE_KEYWORD!r} peaked in month {peak_month} "
            f"(expected {PROBE_PEAK_MONTH})\n"
            "Check that the client is pointed at "
            "keywords_data/google_trends/explore and not dataforseo_trends."
        )
    return report
