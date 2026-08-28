"""YouTube Data API v3 client.

Quota is the binding constraint and it is asymmetric in a way that shapes
the whole event build:

    channels.list       1 unit   (up to 50 ids per call)
    playlistItems.list  1 unit   (up to 50 items per call)
    videos.list         1 unit   (up to 50 ids per call)
    search.list       100 units  AND separately capped at 100 calls/day

Default allowance is 10,000 units/day. Walking uploads playlists therefore
costs a few thousand units for hundreds of channels, while the same discovery
via search.list would exhaust the day in 100 calls.

The exception is the paid-promotion signal. `paidProductPlacementDetails` on
the video resource is retrievable only by the video owner, so an API key
cannot read it for third-party videos. The only public route to that signal
is the `videoPaidProductPlacement=true` filter on search.list, which returns
only flagged videos rather than reporting the flag. Whether that filter works
with an API key rather than OAuth is undocumented; probe_yt.py settles it.

Every response is persisted before parsing, same rule as the Trends client.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
from typing import Any, Iterator

import requests

from . import config

API = "https://www.googleapis.com/youtube/v3"

COST = {
    "channels": 1,
    "playlistItems": 1,
    "videos": 1,
    "search": 100,
}

DAILY_UNITS = 10_000
DAILY_SEARCH_CALLS = 100


class QuotaExceeded(RuntimeError):
    pass


class YouTubeError(RuntimeError):
    pass


class QuotaLedger:
    """Tracks spend within a run and refuses to cross the daily ceilings.

    Persisted so a resumable runner can pick up mid-build without silently
    restarting the count and blowing the allowance.
    """

    def __init__(self, path: Path):
        self._lock = threading.Lock()
        self.path = path
        if path.exists():
            d = json.loads(path.read_text())
        else:
            d = {}
        # YouTube's daily quota resets at midnight US PACIFIC, not UTC.
        # Keying the ledger on the UTC date let two calendar-UTC days share one
        # Pacific quota day: 4,661 units on 2026-08-27 UTC and 6,236 on
        # 2026-08-28 UTC were both 2026-08-27 Pacific, totalling 10,897 against
        # a 10,000 allowance. The ledger reported headroom and Google returned
        # 403 quotaExceeded. The ledger must reset when the quota does.
        today = datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d")
        if d.get("date") != today:
            d = {"date": today, "units": 0, "search_calls": 0}
        self.date = d["date"]
        self.units = d["units"]
        self.search_calls = d["search_calls"]

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(
            {"date": self.date, "units": self.units, "search_calls": self.search_calls},
            indent=2,
        ))

    def charge(self, endpoint: str) -> None:
        with self._lock:
            self._charge_locked(endpoint)

    def _charge_locked(self, endpoint: str) -> None:
        cost = COST[endpoint]
        if self.units + cost > DAILY_UNITS:
            raise QuotaExceeded(
                f"would exceed daily unit allowance: {self.units} + {cost} > {DAILY_UNITS}. "
                "Resume tomorrow; the ledger persists."
            )
        if endpoint == "search" and self.search_calls + 1 > DAILY_SEARCH_CALLS:
            raise QuotaExceeded(
                f"would exceed daily search.list call cap ({DAILY_SEARCH_CALLS}). "
                "Resume tomorrow; the ledger persists."
            )
        self.units += cost
        if endpoint == "search":
            self.search_calls += 1
        self._save()

    @property
    def resets_at_utc(self) -> str:
        """When the current quota day ends, in UTC, for anyone reading logs."""
        pac = ZoneInfo("America/Los_Angeles")
        now = datetime.now(pac)
        nxt = now.replace(hour=0, minute=0, second=0, microsecond=0)
        nxt = nxt.replace(day=now.day) 
        from datetime import timedelta
        nxt = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        return nxt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    def remaining(self) -> dict[str, int]:
        return {
            "units": DAILY_UNITS - self.units,
            "search_calls": DAILY_SEARCH_CALLS - self.search_calls,
        }


class YouTubeClient:
    def __init__(self, raw_dir: Path | None = None, ledger_path: Path | None = None):
        self.key = config.youtube_key()
        self.session = requests.Session()
        self.raw_dir = raw_dir or (config.RAW_DIR / "youtube")
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.ledger = QuotaLedger(
            ledger_path or (config.REPO_ROOT / "data" / "yt_quota.json")
        )

    def _call(self, endpoint: str, params: dict[str, Any], tag: str) -> dict:
        self.ledger.charge(endpoint)
        p = dict(params)
        p["key"] = self.key
        resp = self.session.get(f"{API}/{endpoint}", params=p, timeout=60)
        body = resp.json() if resp.content else {}

        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        (self.raw_dir / f"{endpoint}_{tag}_{stamp}.json").write_text(
            json.dumps(body, indent=2, sort_keys=True)
        )

        if resp.status_code != 200:
            err = body.get("error", {})
            raise YouTubeError(
                f"{endpoint} returned {resp.status_code}: "
                f"{err.get('message', resp.text[:300])}"
            )
        return body

    # ---------- channels ----------

    def resolve_handles(self, handles: list[str]) -> dict[str, str]:
        """Map @handles to channel ids. One unit per handle; forHandle takes
        a single value, so this is not batchable."""
        out: dict[str, str] = {}
        for h in handles:
            handle = h if h.startswith("@") else f"@{h}"
            body = self._call("channels", {"part": "id", "forHandle": handle},
                              tag=handle.lstrip("@"))
            items = body.get("items") or []
            if items:
                out[h] = items[0]["id"]
        return out

    def uploads_playlists(self, channel_ids: list[str]) -> dict[str, str]:
        """Map channel ids to uploads playlist ids, 50 per call."""
        out: dict[str, str] = {}
        for i in range(0, len(channel_ids), 50):
            batch = channel_ids[i:i + 50]
            body = self._call(
                "channels",
                {"part": "contentDetails,snippet", "id": ",".join(batch), "maxResults": 50},
                tag=f"batch{i // 50}",
            )
            for item in body.get("items", []):
                rel = item.get("contentDetails", {}).get("relatedPlaylists", {})
                if rel.get("uploads"):
                    out[item["id"]] = rel["uploads"]
        return out

    # ---------- video discovery ----------

    def walk_uploads(
        self, playlist_id: str, published_after: str, published_before: str
    ) -> Iterator[dict]:
        """Yield playlist items whose publishedAt falls in the band.

        Uploads playlists are newest-first, so we page until we are past the
        band's start and then stop. This is what keeps discovery at 1 unit
        per 50 videos instead of 100 units per search call.
        """
        page = None
        while True:
            params = {
                "part": "snippet,contentDetails",
                "playlistId": playlist_id,
                "maxResults": 50,
            }
            if page:
                params["pageToken"] = page
            body = self._call("playlistItems", params, tag=playlist_id[-8:])

            items = body.get("items", [])
            if not items:
                return
            for item in items:
                published = (
                    item.get("contentDetails", {}).get("videoPublishedAt")
                    or item.get("snippet", {}).get("publishedAt", "")
                )
                if not published:
                    continue
                if published < published_after:
                    return          # past the band, newest-first ordering
                if published <= published_before:
                    yield item

            page = body.get("nextPageToken")
            if not page:
                return

    def search_paid_promotion(
        self, channel_id: str, published_after: str, published_before: str
    ) -> tuple[list[str], bool]:
        """Return video ids flagged as paid product placement for one channel.

        Costs 100 units and one of the 100 daily search calls. Returns
        (video_ids, filter_accepted). filter_accepted is False when the API
        rejects the parameter for an API-key request, which is the outcome
        probe_yt.py exists to detect.
        """
        try:
            body = self._call(
                "search",
                {
                    "part": "id",
                    "channelId": channel_id,
                    "type": "video",
                    "videoPaidProductPlacement": "true",
                    "publishedAfter": published_after,
                    "publishedBefore": published_before,
                    "maxResults": 50,
                },
                tag=f"paid_{channel_id[-8:]}",
            )
        except YouTubeError as exc:
            msg = str(exc).lower()
            if "authentic" in msg or "login" in msg or "insufficient" in msg or "forbidden" in msg:
                return [], False
            raise
        ids = [i["id"]["videoId"] for i in body.get("items", []) if i.get("id", {}).get("videoId")]
        return ids, True

    def videos(self, video_ids: list[str]) -> list[dict]:
        """Fetch full video resources, 50 per call, 1 unit each.

        snippet gives publishedAt, title, description, channelId.
        statistics gives viewCount, the dose measure under plan 4.3.
        """
        out: list[dict] = []
        for i in range(0, len(video_ids), 50):
            batch = video_ids[i:i + 50]
            body = self._call(
                "videos",
                {"part": "snippet,statistics,contentDetails", "id": ",".join(batch),
                 "maxResults": 50},
                tag=f"vid{i // 50}",
            )
            out.extend(body.get("items", []))
        return out
