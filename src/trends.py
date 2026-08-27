"""Repeated-pull series retrieval and the measurement-error record.

Google Trends returns a sample, so identical queries return different
numbers. Plan section 4.2 requires at least five pulls per series, analyzed
as the pointwise mean, with the cross-pull coefficient of variation computed,
recorded, and published as measurement error. That CV also drives the
exclusion in plan section 3.3.5.

Nothing here decides anything. It retrieves, averages, measures dispersion,
and reports whether the pre-registered bounds were met. The decision to
exclude is the rule's, not the analyst's.
"""

from __future__ import annotations

import json
import statistics
import time
from dataclasses import dataclass, asdict
from pathlib import Path

from . import config
from .dfs_client import DFSClient, SeriesRequest, extract_graph


@dataclass
class SeriesQuality:
    """Everything a reader needs to judge whether this series was fit to use."""

    keyword: str
    fingerprint: str
    n_pulls: int
    n_points: int
    mean_cv: float | None
    max_cv: float | None
    zero_fraction: float
    missing_fraction: float
    passes_cv_bound: bool
    passes_zero_bound: bool

    @property
    def usable(self) -> bool:
        return self.passes_cv_bound and self.passes_zero_bound


@dataclass
class SeriesResult:
    keyword: str
    fingerprint: str
    dates: list[str]
    mean_values: list[float | None]
    per_pull_values: list[list[float | None]]
    quality: SeriesQuality


def _pointwise(per_pull: list[dict[str, float | None]], dates: list[str]):
    """Return (means, cvs) computed across pulls at each date.

    A date where any pull is missing contributes to missing_fraction and is
    carried through as None rather than being silently imputed.
    """
    means: list[float | None] = []
    cvs: list[float] = []
    for day in dates:
        vals = [p.get(day) for p in per_pull]
        present = [v for v in vals if v is not None]
        if len(present) < len(vals) or not present:
            means.append(None)
            continue
        m = statistics.fmean(present)
        means.append(m)
        if m > 0 and len(present) > 1:
            cvs.append(statistics.stdev(present) / m)
    return means, cvs


def retrieve_series(
    client: DFSClient,
    keywords: list[str],
    date_from: str,
    date_to: str,
    pulls: int = config.PULLS_PER_SERIES,
    spacing_seconds: int = config.MIN_SECONDS_BETWEEN_PULLS,
    sleep_fn=time.sleep,
) -> dict[str, SeriesResult]:
    """Pull one request `pulls` times and return a result per keyword.

    The SeriesRequest is built once and reused for every pull, which is what
    guarantees byte-identical payloads. Callers must not rebuild it between
    pulls or vary the keyword set, because Trends rescales every series in a
    request when the request composition changes.
    """
    if len(keywords) > config.MAX_KEYWORDS_PER_OUTCOME_REQUEST:
        raise ValueError(
            f"outcome retrieval is capped at "
            f"{config.MAX_KEYWORDS_PER_OUTCOME_REQUEST} keyword(s) per request "
            f"(plan v1.1 amendment 1), got {len(keywords)}: {list(keywords)!r}. "
            "Google Trends normalizes 0-100 within a request, so batching "
            "would let the largest keyword in the batch decide whether the "
            "others clear the section 3.3.5 zero-fraction floor."
        )

    req = SeriesRequest.build(keywords, date_from, date_to)
    fp = req.fingerprint()

    per_pull_graphs: list[dict[str, dict[str, float | None]]] = []
    for i in range(pulls):
        if i > 0:
            sleep_fn(spacing_seconds)
        raw = client.fetch_series(req, pull_index=i)
        per_pull_graphs.append(extract_graph(raw))

    results: dict[str, SeriesResult] = {}
    for kw in req.keywords:
        per_pull = [g[kw] for g in per_pull_graphs]
        dates = sorted({d for p in per_pull for d in p})
        means, cvs = _pointwise(per_pull, dates)

        present = [v for v in means if v is not None]
        zero_fraction = (
            sum(1 for v in present if v == 0) / len(present) if present else 1.0
        )
        missing_fraction = (
            1 - len(present) / len(dates) if dates else 1.0
        )
        mean_cv = statistics.fmean(cvs) if cvs else None
        max_cv = max(cvs) if cvs else None

        quality = SeriesQuality(
            keyword=kw,
            fingerprint=fp,
            n_pulls=pulls,
            n_points=len(dates),
            mean_cv=mean_cv,
            max_cv=max_cv,
            zero_fraction=zero_fraction,
            missing_fraction=missing_fraction,
            passes_cv_bound=(mean_cv is not None and mean_cv <= config.MAX_MEAN_CV),
            passes_zero_bound=(zero_fraction <= config.MAX_ZERO_FRACTION),
        )
        results[kw] = SeriesResult(
            keyword=kw,
            fingerprint=fp,
            dates=dates,
            mean_values=means,
            per_pull_values=[[p.get(d) for d in dates] for p in per_pull],
            quality=quality,
        )
    return results


def write_quality_log(results: dict[str, SeriesResult], path: Path) -> None:
    """Append quality records. This log is a published artifact: it is how a
    reader sees which series were excluded and why, without taking our word
    for it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as fh:
        for r in results.values():
            fh.write(json.dumps(asdict(r.quality), sort_keys=True) + "\n")
