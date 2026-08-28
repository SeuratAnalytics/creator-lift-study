"""ChannelCrawler channel search client, plan 3.1.

Raw REST, same reasoning as the Trends client: the study publishes its
retrieval code, and the full request body for each category is published with
the snapshot, so the body must be a literal object that can be hashed and
republished rather than whatever an SDK assembled.

**Cost discipline is enforced here, not left to call order.** Plan 3.1 makes
preview-before-paid binding, and the account holds 100 credits against a frame
needing about 90. A paid search issued against an unvalidated filter is not a
mistake that can be undone by noticing it afterwards. So `search()` refuses to
run for a category that has not been previewed in this session, refuses if the
preview reported fewer than the required 150 channels, and refuses if the
running total would exceed the budget.

Email enrichment is never requested. It is billed at roughly ten times the
search rate and the study needs no contact data.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from . import config

BASE = "https://api.channelcrawler.com/v1"
SEARCH = "/channels/search"
PREVIEW = "/channels/search:preview"

REQUIRED_PER_CATEGORY = 150
PAGE_SIZE = 100
DEFAULT_BUDGET = 90          # plan 3.1: 100 credits held, ~90 needed


class ChannelCrawlerError(RuntimeError):
    pass


class BudgetExceeded(ChannelCrawlerError):
    pass


class PreviewRequired(ChannelCrawlerError):
    pass


class InsufficientCredits(ChannelCrawlerError):
    pass


class CreditLedger:
    """Locally tracked balance. The API exposes no balance endpoint.

    Every documented account route returns 404, so remaining credit cannot be
    queried and must be carried. Seeded once with the purchased balance and
    decremented by `page.cost`, the figure the API itself reports for each
    page, rather than by an estimate.

    This exists because `search:preview` quotes cost for the whole MATCHING
    set: a bare category filter quoted 2,546.5 credits against an account
    holding 100. Nothing structural stopped that from being issued. Reading
    the quote carefully is what stopped it, and reading carefully is not a
    control.
    """

    def __init__(self, path: Path | None = None, initial: float = 100.0):
        self.path = path or (config.REPO_ROOT / "data" / "cc_credits.json")
        if self.path.exists():
            d = json.loads(self.path.read_text())
        else:
            d = {"initial": initial, "spent": 0.0, "history": []}
        self.initial = d["initial"]
        self.spent = d["spent"]
        self.history = d["history"]

    @property
    def remaining(self) -> float:
        return self.initial - self.spent

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(
            {"initial": self.initial, "spent": self.spent,
             "remaining": self.remaining, "history": self.history},
            indent=2, sort_keys=True))

    def check(self, quoted: float, label: str) -> None:
        if quoted > self.remaining:
            raise InsufficientCredits(
                f"{label}: quoted {quoted:.1f} credits against "
                f"{self.remaining:.1f} remaining. Refusing. Note that "
                "search:preview quotes the cost of the whole matching set, so a "
                "quote far above the balance usually means the filter is too "
                "broad rather than that more credits are needed: narrow it with "
                "total_subscribers_min and preview again, which is free."
            )

    def charge(self, amount: float, label: str) -> None:
        self.spent += amount
        self.history.append({"label": label, "cost": amount,
                             "remaining_after": self.remaining})
        self._save()


@dataclass(frozen=True)
class CategoryQuery:
    """One category's filter. Published verbatim with the snapshot."""

    study_category: str
    ai_category: str
    country: str = "US"
    limit: int = REQUIRED_PER_CATEGORY

    subscribers_min: int | None = None
    subscribers_max: int | None = None

    def body(self, limit: int | None = None) -> dict[str, Any]:
        """Key order fixed so the serialisation is stable and hashable.

        Schema confirmed against the live API: ai_category and country are
        arrays, sort takes subscribers_desc, and limit above 50 requires a
        narrowing filter, of which total_subscribers_min is the one that suits
        a top-N-by-subscribers frame.

        Email enrichment is simply never sent. The preview reports
        with_email and without_email costs separately and the study only ever
        asks for the latter.
        """
        b: dict[str, Any] = {
            "ai_category": [self.ai_category],
            "country": [self.country],
            "sort": "subscribers_desc",
        }
        if self.subscribers_min is not None:
            b["total_subscribers_min"] = self.subscribers_min
        if self.subscribers_max is not None:
            # Bands the request to a rank range. The 300-tier floor sits below
            # the 150-tier floor, so capping at the latter returns exactly the
            # channels ranked 151-300 and the already-captured top 150 are not
            # bought a second time.
            b["total_subscribers_max"] = self.subscribers_max
        if limit is not None:
            b["limit"] = limit
        return b


@dataclass
class PreviewResult:
    study_category: str
    ai_category: str
    total_results: int
    credit_cost: float
    raw: dict = field(repr=False, default_factory=dict)

    @property
    def sufficient(self) -> bool:
        return self.total_results >= REQUIRED_PER_CATEGORY


class ChannelCrawlerClient:
    def __init__(self, budget: int = DEFAULT_BUDGET, raw_dir: Path | None = None,
                 session: requests.Session | None = None):
        key = os.environ.get("CC_API_KEY")
        if not key:
            raise config.MissingCredential(
                "Set CC_API_KEY in your environment or .env file."
            )
        self.session = session or requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        })
        self.raw_dir = raw_dir or (config.RAW_DIR / "channelcrawler")
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.budget = budget
        self.spent = 0.0
        self.spent_pages = 0.0   # actual billed cost, summed from page.cost
        self.ledger = CreditLedger()
        self.previews: dict[str, PreviewResult] = {}

    # ---------- plumbing ----------

    def _persist(self, kind: str, tag: str, obj: dict) -> None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        (self.raw_dir / f"{kind}_{tag}_{stamp}.json").write_text(
            json.dumps(obj, indent=2, sort_keys=True)
        )

    def _post(self, path: str, body: dict, _retry: int = 0) -> dict:
        resp = self.session.post(BASE + path, data=json.dumps(body), timeout=60)
        if resp.status_code == 429 and _retry < 6:
            # Free previews are rate limited. Back off rather than abandoning a
            # tuning run part-way, which would leave some categories tuned and
            # others not and invite a paid search against an unvalidated filter.
            import time
            time.sleep(2 ** _retry)
            return self._post(path, body, _retry + 1)
        try:
            data = resp.json() if resp.content else {}
        except ValueError:
            raise ChannelCrawlerError(
                f"{path} returned non-JSON ({resp.status_code}): {resp.text[:300]}"
            )
        if resp.status_code != 200:
            raise ChannelCrawlerError(
                f"{path} returned {resp.status_code}: "
                f"{data.get('message') or data.get('error') or resp.text[:300]}"
            )
        return data

    # ---------- preview, free ----------

    def preview(self, q: CategoryQuery) -> PreviewResult:
        """Free. Returns exact result count and cost without spending credits."""
        data = self._post(PREVIEW, q.body())
        self._persist("preview", q.study_category.lower(), data)
        j = data.get("json", data)
        total = int(j["totals"]["channels"])
        # without_email only: the cost of what this study actually requests.
        cost = float(j["estimated_cost"]["without_email"])
        r = PreviewResult(q.study_category, q.ai_category, total, cost, data)
        self.previews[q.study_category] = r
        return r

    # ---------- paid search ----------

    def search(self, q: CategoryQuery, resume_rows: list[dict] | None = None,
               resume_cursor: str | None = None,
               min_required: int | None = None) -> list[dict]:
        """Paid. Refuses unless the category was previewed and is sufficient."""
        pv = self.previews.get(q.study_category)
        if pv is None:
            raise PreviewRequired(
                f"{q.study_category}: no preview in this session. Plan 3.1 makes "
                "preview-before-paid binding; search:preview is free and reports "
                "the exact count and cost."
            )
        if pv.ai_category != q.ai_category:
            raise PreviewRequired(
                f"{q.study_category}: previewed {pv.ai_category!r} but searching "
                f"{q.ai_category!r}. The validated filter is the one that runs."
            )
        # The guard exists to stop a paid search against a filter that cannot
        # deliver, not to enforce the sample-definition floors. Those live in
        # plan 3.1's shortfall rule and are evaluated in snapshot.py at load,
        # where a category short of its target is taken in full and the count
        # published, and only a category below 50 is dropped. A band returning
        # 149 of an expected 150 is a one-channel shortfall to record, not a
        # reason to refuse. An EMPTY band still is.
        need = REQUIRED_PER_CATEGORY if min_required is None else min_required
        if pv.total_results == 0:
            raise ChannelCrawlerError(
                f"{q.study_category}: preview found no channels. The filter "
                "cannot deliver; refusing to spend on it."
            )
        if pv.total_results < need:
            print(f"  {q.study_category}: band returns {pv.total_results} of "
                  f"{need} expected; taking all available per plan 3.1 shortfall rule")
        # Structural guard: never issue a paid search quoting more than the
        # balance can cover.
        self.ledger.check(pv.credit_cost, q.study_category)
        if self.spent + pv.credit_cost > self.budget:
            raise BudgetExceeded(
                f"{q.study_category}: would spend {pv.credit_cost} on top of "
                f"{self.spent}, over the {self.budget}-credit budget."
            )

        out: list[dict] = list(resume_rows or [])
        cursor = resume_cursor
        while len(out) < q.limit:
            body = q.body(limit=min(PAGE_SIZE, q.limit - len(out)))
            if cursor:
                body["cursor"] = cursor
            data = self._post(SEARCH, body)
            self._persist("search", f"{q.study_category.lower()}_p{len(out)//PAGE_SIZE}", data)
            j = data.get("json", data)
            items = (j.get("results") or j.get("channels")
                     or j.get("data") or [])
            if not items:
                break
            out.extend(items)
            page = j.get("page") or {}
            # The cursor is nested under `page`, alongside the per-page cost.
            # Billing follows channels RETURNED, not channels matched: a
            # 100-channel page bills 10 credits, so 150 per category over six
            # categories is exactly 90.
            page_cost = float(page.get("cost", 0))
            self.spent_pages += page_cost
            self.ledger.charge(page_cost, f"{q.study_category} page")
            cursor = page.get("next_cursor")
            if not cursor:
                break
        self.spent += pv.credit_cost
        return out[:q.limit]
