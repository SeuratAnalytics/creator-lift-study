"""DataForSEO Google Trends client.

Raw REST, not an SDK. The study publishes its retrieval code so a stranger
can re-run it; a client library sits between the code and the wire and its
defaults can change between versions. Here the request body is a literal
object that can be hashed, stored, and republished.

Two invariants this module exists to enforce:

1. Deterministic payloads. Google Trends normalizes the 0-100 scale ACROSS
   the keywords within a single request. Change which keywords ride together
   and every series in that request rescales. If composition varies across
   the repeated pulls, the cross-pull variance measure is measuring our own
   batching rather than Google's sampling.

2. Raw persistence before parsing. A parsing bug must never cost a re-pull.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from . import config


class DFSError(RuntimeError):
    pass


class InsufficientBalance(DFSError):
    pass


@dataclass(frozen=True)
class SeriesRequest:
    """One Trends request. Keywords are sorted at construction so that the
    payload is byte-identical across repeated pulls regardless of the order
    the caller supplied them in."""

    keywords: tuple[str, ...]
    date_from: str
    date_to: str

    def __post_init__(self) -> None:
        if not 1 <= len(self.keywords) <= 5:
            raise ValueError(f"1 to 5 keywords required, got {len(self.keywords)}")
        for kw in self.keywords:
            if not 1 < len(kw) <= 100:
                raise ValueError(f"keyword length out of bounds: {kw!r}")
            # Documented forbidden characters. Comma is silently stripped by
            # the API, which would change the request without warning.
            if any(c in kw for c in '<>|"-+=~!:*()[]{},'):
                raise ValueError(f"keyword contains forbidden character: {kw!r}")

    @classmethod
    def build(cls, keywords: list[str], date_from: str, date_to: str) -> "SeriesRequest":
        return cls(
            keywords=tuple(sorted(set(kw.strip().lower() for kw in keywords))),
            date_from=date_from,
            date_to=date_to,
        )

    def payload(self) -> dict[str, Any]:
        """The task object. Key order is fixed so the serialization is stable."""
        return {
            "category_code": config.CATEGORY_CODE,
            "date_from": self.date_from,
            "date_to": self.date_to,
            "item_types": list(config.ITEM_TYPES),
            "keywords": list(self.keywords),
            "language_code": config.LANGUAGE_CODE,
            "location_name": config.LOCATION_NAME,
            "type": config.TRENDS_TYPE,
        }

    def fingerprint(self) -> str:
        """Stable hash of the request. Identifies the series across pulls and
        is recorded in the published artifact so a reader can confirm that all
        pulls of a series asked for exactly the same thing."""
        blob = json.dumps(self.payload(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


class DFSClient:
    def __init__(self, raw_dir: Path | None = None, session: requests.Session | None = None):
        self.login, self.password = config.dfs_auth()
        self.session = session or requests.Session()
        self.session.auth = (self.login, self.password)
        self.session.headers.update({"Content-Type": "application/json"})
        self.raw_dir = raw_dir or config.RAW_DIR

    # ---------- plumbing ----------

    def _post(self, path: str, body: list[dict] | None = None) -> dict:
        url = config.DFS_BASE + path
        resp = self.session.post(url, data=json.dumps(body or []), timeout=60)
        resp.raise_for_status()
        return resp.json()

    def _get(self, path: str) -> dict:
        url = config.DFS_BASE + path
        resp = self.session.get(url, timeout=60)
        resp.raise_for_status()
        return resp.json()

    def _persist(self, kind: str, fingerprint: str, pull_index: int, obj: dict) -> Path:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = self.raw_dir / f"{kind}_{fingerprint}_pull{pull_index}_{stamp}.json"
        path.write_text(json.dumps(obj, indent=2, sort_keys=True))
        return path

    # ---------- account ----------

    def balance(self) -> float:
        data = self._get(config.USER_DATA)
        try:
            return float(data["tasks"][0]["result"][0]["money"]["balance"])
        except (KeyError, IndexError, TypeError) as exc:
            raise DFSError(f"could not read balance from user_data response: {data}") from exc

    def require_balance(self, planned_tasks: int, price_per_task: float = 0.0027) -> None:
        """Refuse to begin a run that cannot be finished.

        Running dry mid-retrieval is the failure mode worth designing out:
        a partial pull with no record of where it stopped is worse than no
        pull at all, because the sample would then be defined by when the
        money ran out rather than by the pre-registered rule.
        """
        needed = planned_tasks * price_per_task
        have = self.balance()
        if have < needed:
            raise InsufficientBalance(
                f"run needs about ${needed:.2f} for {planned_tasks} tasks, "
                f"balance is ${have:.2f}. Top up before starting."
            )

    # ---------- trends ----------

    def fetch_series(
        self,
        req: SeriesRequest,
        pull_index: int,
        poll_interval: int = 30,
        max_wait: int = 3600,
    ) -> dict:
        """Post one task, wait for it, return the parsed result.

        The raw response is written to disk before any parsing happens.
        """
        fp = req.fingerprint()
        posted = self._post(config.TRENDS_POST, [req.payload()])
        self._persist("post", fp, pull_index, posted)

        if posted.get("status_code") != 20000:
            raise DFSError(f"task_post failed: {posted.get('status_message')}")

        task = posted["tasks"][0]
        if task.get("status_code") not in (20000, 20100):
            raise DFSError(f"task rejected: {task.get('status_message')}")
        task_id = task["id"]

        waited = 0
        while waited < max_wait:
            time.sleep(poll_interval)
            waited += poll_interval
            got = self._get(f"{config.TRENDS_GET}/{task_id}")
            status = got.get("tasks", [{}])[0].get("status_code")
            if status == 20000:
                self._persist("get", fp, pull_index, got)
                return got
            if status in (40601, 40602):  # not ready yet
                continue
            if status and status >= 40000:
                self._persist("err", fp, pull_index, got)
                raise DFSError(
                    f"task {task_id} failed: {got['tasks'][0].get('status_message')}"
                )
        raise DFSError(f"task {task_id} did not complete within {max_wait}s")


def extract_graph(result: dict) -> dict[str, dict[str, float | None]]:
    """Pull the interest-over-time graph out of a task_get response.

    Returns {keyword: {iso_date: value}}. Values may be None where Trends
    reports no data, which is preserved rather than coerced to zero: a
    missing observation and a genuine zero are different things and the
    zero-fraction exclusion in plan 3.3.5 depends on telling them apart.
    """
    items = result["tasks"][0]["result"][0]["items"]
    graph = next(i for i in items if i.get("type") == "google_trends_graph")
    keywords = result["tasks"][0]["data"]["keywords"]

    out: dict[str, dict[str, float | None]] = {kw: {} for kw in keywords}
    for point in graph["data"]:
        ts = point.get("date_from") or point.get("timestamp")
        day = str(ts)[:10]
        for idx, kw in enumerate(keywords):
            values = point.get("values") or []
            out[kw][day] = values[idx] if idx < len(values) else None
    return out
