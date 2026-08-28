"""Candidate event construction and the pre-outcome exclusions, plan 3.1-3.3.

Scope. This stage builds candidate events from the channel set and applies
every exclusion computable before an outcome series exists: 3.3.1 multiple
sponsors, 3.3.2 overlapping events, 3.3.2a non-attributable sponsor, 3.3.3
ambiguous brand term, 3.3.4 insufficient reach data. Exclusion 3.3.5 is
evaluated on the retrieved pre-period and belongs to a later stage; it is
represented here only as a status an event has not yet reached.

Two properties this module exists to preserve.

**Nothing is excluded for looking wrong.** Every rule below is a function of
video metadata and the frozen lists. There is no path that inspects an outcome
series, and no threshold that could be chosen after seeing which brands it
removes.

**Every exclusion is logged with its reason.** The exclusion log is a
published artifact. An event that leaves the sample leaves a row saying which
numbered rule removed it and on what evidence, so a reader can audit the rule
rather than trust the count.

Order matters and follows the plan. Attribution (3.3.2a) runs before the
ambiguity screen (3.3.3), because the screen tests the brand term that
attribution produced. Overlap (3.3.2) runs last of the brand-level rules,
because it is defined over the set of events that survived attribution: two
videos cannot be found to share a brand until each has one.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import date, datetime, timedelta
from pathlib import Path

from . import sponsorship
from .sponsorship import SignalEvidence, normalise_identity


def snapshot_identity_set(snapshot) -> set[str]:
    """Normalised handles and names for EVERY channel in the snapshot.

    Passed into detection so a creator cross-promoting their own property from
    a different channel is caught: grahamstephan.com arriving via
    @thegrahamstephanshow is the general case. Built here rather than left to
    each caller, because a caller that forgets it gets a silently weaker screen
    that still looks like it is working -- which is exactly what happened
    between implementing this and wiring it in.
    """
    ids = set()
    for c in snapshot.channels:
        ids.add(normalise_identity(c.channel_handle))
        ids.add(normalise_identity(c.channel_name))
    ids.discard("")
    return ids

# Plan 5.1 windows, restated here because the overlap rule in 3.3.2 is defined
# over them and must not drift from the estimation stage.
PRE_PERIOD_DAYS = 90
OUTCOME_WINDOW_DAYS = 14


class WordListMissing(RuntimeError):
    pass


@dataclass
class CandidateEvent:
    video_id: str
    channel_id: str
    channel_category: str
    published_at: str
    title: str
    view_count: int | None
    evidence: SignalEvidence
    brand: str | None = None
    brand_term: str | None = None
    brand_source: str = ""
    excluded_by: str | None = None      # e.g. "3.3.2 overlapping events"
    exclusion_detail: str = ""

    @property
    def included(self) -> bool:
        return self.excluded_by is None

    def upload_date(self) -> date:
        return datetime.fromisoformat(
            self.published_at.replace("Z", "+00:00")).date()

    def pre_period(self) -> tuple[date, date]:
        d = self.upload_date()
        return (d - timedelta(days=PRE_PERIOD_DAYS), d - timedelta(days=1))

    def outcome_window(self) -> tuple[date, date]:
        d = self.upload_date()
        return (d, d + timedelta(days=OUTCOME_WINDOW_DAYS - 1))

    def span(self) -> tuple[date, date]:
        """Pre-period start through outcome window end. 3.3.2 tests overlap of
        one event's outcome window against the other's window OR pre-period,
        so the union is the interval that matters."""
        return (self.pre_period()[0], self.outcome_window()[1])

    def exclude(self, rule: str, detail: str = "") -> None:
        # First rule to fire wins, so the log records the earliest ground for
        # removal rather than the last one evaluated.
        if self.excluded_by is None:
            self.excluded_by, self.exclusion_detail = rule, detail

    def log_row(self) -> dict:
        return {
            "video_id": self.video_id,
            "channel_id": self.channel_id,
            "channel_category": self.channel_category,
            "published_at": self.published_at,
            "brand": self.brand,
            "brand_term": self.brand_term,
            "brand_source": self.brand_source,
            "included": self.included,
            "excluded_by": self.excluded_by,
            "exclusion_detail": self.exclusion_detail,
            "signals": self.evidence.as_dict(),
        }


# ---------- 3.3.3 word list ----------

def load_word_list(path: Path) -> set[str]:
    """The frozen top-5,000 English words list published with the plan.

    Plan 3.3.3 makes this the whole of the ambiguity screen, the entity
    requirement having been withdrawn as unreproducible. There is no fallback:
    running the screen against an absent or improvised list would let the
    exclusion depend on whichever word list happened to be at hand.
    """
    if not path.exists():
        raise WordListMissing(
            f"no word list at {path}. Plan 3.3.3 screens brand terms against a "
            "frozen top-5,000 English words list published with the plan. Its "
            "source is a sample-definition choice and is not made here."
        )
    words = {w.strip().lower() for w in path.read_text().split() if w.strip()}
    if not words:
        raise WordListMissing(f"word list at {path} is empty")
    return words


# ---------- construction ----------

def build_candidates(videos, channel_category, domain_index=None,
                     blocklist=None, snapshot_identities=None
                     ) -> tuple[list[CandidateEvent], list[dict]]:
    """Apply plan 3.2 and return (candidates, non_candidate_log).

    `videos` is an iterable of dicts with id, channel_id, published_at, title,
    description, view_count, paid_flag. `channel_category` maps channel_id to
    its assigned category from the snapshot.

    Plan 3.2 also requires the second return value. A video naming two sponsors
    fails signal 3, which needs attribution to one brand; holding only a
    disclosure token it has one signal and is filtered here rather than
    reaching section 3.3. That is correct — a non-candidate is not an excluded
    event — but it would leave the number of multi-sponsor videos absent from
    the published record entirely. Every video carrying at least one signal
    without qualifying is therefore logged, with the signals that fired and the
    attribution reason. Published alongside the exclusion log, not inside it.
    """
    out, non_candidates = [], []
    for v in videos:
        ev = sponsorship.detect(
            v["title"], v.get("description", ""),
            paid_flag=bool(v.get("paid_flag")),
            domain_index=domain_index,
            channel_handle=v.get("channel_handle", v["channel_id"]),
            channel_name=v.get("channel_name", ""),
            snapshot_identities=snapshot_identities,
        )
        if not ev.qualifies:
            if ev.count >= 1:
                non_candidates.append({
                    "video_id": v["id"],
                    "channel_id": v["channel_id"],
                    "channel_category": channel_category.get(v["channel_id"], ""),
                    "published_at": v["published_at"],
                    "signal_count": ev.count,
                    "s1_paid_flag": ev.s1_paid_flag,
                    "s2_tokens": ev.s2_tokens,
                    "s3_domains": ev.s3_domains,
                    "s3_codes": ev.s3_codes,
                    "s3_reason": ev.s3_reason,
                })
            continue
        out.append(CandidateEvent(
            video_id=v["id"],
            channel_id=v["channel_id"],
            channel_category=channel_category.get(v["channel_id"], ""),
            published_at=v["published_at"],
            title=v["title"],
            view_count=v.get("view_count"),
            evidence=ev,
            brand=ev.s3_brand,
            brand_term=getattr(ev, "s3_term", None),
            brand_source=getattr(ev, "s3_source", ""),
        ))
    return out, non_candidates


# ---------- exclusions ----------

def apply_exclusions(events: list[CandidateEvent], word_list: set[str],
                     walk_start: str | None = None) -> list[CandidateEvent]:
    """Apply 3.3.1, 3.3.2a, 3.3.3, 3.3.4 and 3.3.2, in the plan's order."""
    for e in events:
        ev = e.evidence

        # 3.3.1 multiple sponsors: non-attributable, not resolved by choosing.
        if "multiple roster sponsors" in ev.s3_reason:
            e.exclude("3.3.1 multiple sponsors", ev.s3_reason)
            continue

        # 3.3.2a no sponsor link resolvable to a single brand.
        if e.brand is None:
            e.exclude("3.3.2a non-attributable sponsor", ev.s3_reason)
            continue

        # 3.3.3 ambiguous brand term, judged only against the frozen list.
        term = (e.brand_term or "").strip().lower()
        if term in word_list:
            e.exclude("3.3.3 ambiguous brand term",
                      f"{term!r} appears in the frozen top-5,000 English words list")
            continue

        # 3.3.4 reach uncomputable: hidden, private, deleted, or no count.
        if e.view_count is None:
            e.exclude("3.3.4 insufficient reach data",
                      "viewCount hidden or video unavailable at measurement time")
            continue

    # 3.3.2 contaminated pre-period (plan v1.13). An event is excluded where
    # its OWN pre-period or outcome window contains another qualifying event
    # for the same brand.
    #
    # The earlier rule excluded both events of an overlapping pair. That cost
    # half the sample, and worse, it biased it: a brand running two or more
    # campaigns in the band contributed nothing, so the survivors were exactly
    # the brands that ran precisely one creator campaign. That selects against
    # heavy creator advertisers, who are the advertisers the question is about.
    #
    # This rule is still not a choice. In a chain the earliest event has a
    # clean pre-period and survives; ordering is by upload date, which uses no
    # outcome data.
    by_brand: dict[str, list[CandidateEvent]] = {}
    for e in events:
        if e.included and e.brand:
            by_brand.setdefault(e.brand, []).append(e)

    for brand, group in by_brand.items():
        group.sort(key=lambda e: e.upload_date())
        for e in group:
            lo, hi = e.span()
            others = [o for o in group
                      if o is not e and lo <= o.upload_date() <= hi]
            if others:
                e.exclude(
                    "3.3.2 contaminated pre-period",
                    f"{brand}: {', '.join(o.video_id for o in others[:3])} "
                    f"fall within this event's pre-period or outcome window",
                )

    # 3.3.2 second clause: a pre-period reaching back before the start of the
    # reconnaissance walk cannot be checked for an earlier campaign, so the
    # clean pre-period would be assumed rather than verified.
    if walk_start:
        ws = date.fromisoformat(walk_start)
        for e in events:
            if e.included and e.pre_period()[0] < ws:
                e.exclude(
                    "3.3.2 pre-period predates the walk",
                    f"pre-period opens {e.pre_period()[0]}, before the "
                    f"reconnaissance walk began {ws}; contamination by an "
                    "earlier campaign for this brand cannot be checked",
                )
    return events


def write_exclusion_log(events: list[CandidateEvent], path: Path) -> None:
    """The exclusion log is a published artifact, not a debug aid."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as fh:
        for e in events:
            fh.write(json.dumps(e.log_row(), sort_keys=True) + "\n")


def write_non_candidate_log(rows: list[dict], path: Path) -> None:
    """Plan 3.2's separate log. Published alongside the exclusion log rather
    than merged into it, because these videos were never candidate events and
    counting them as exclusions would misstate both numbers."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")


def summarise_non_candidates(rows: list[dict]) -> dict:
    """What the log exists to make visible."""
    multi = sum(1 for r in rows if "multiple roster sponsors" in r["s3_reason"])
    return {
        "non_candidates_with_a_signal": len(rows),
        "named_multiple_sponsors": multi,
        "one_signal_only": sum(1 for r in rows if r["signal_count"] == 1),
    }


def summarise(events: list[CandidateEvent]) -> dict:
    """Counts for plan 3.4, including the concentration it requires reported."""
    kept = [e for e in events if e.included]
    by_rule: dict[str, int] = {}
    for e in events:
        if e.excluded_by:
            by_rule[e.excluded_by] = by_rule.get(e.excluded_by, 0) + 1
    brands: dict[str, int] = {}
    creators: dict[str, int] = {}
    for e in kept:
        brands[e.brand] = brands.get(e.brand, 0) + 1
        creators[e.channel_id] = creators.get(e.channel_id, 0) + 1
    top_brand = max(brands.values()) if brands else 0
    return {
        "candidates": len(events),
        "included": len(kept),
        "excluded_by_rule": by_rule,
        "distinct_brands": len(brands),
        "distinct_creators": len(creators),
        # Plan 3.4: concentration is reported, never capped. Capping events per
        # brand would be sample manipulation.
        "max_events_one_brand": top_brand,
        "share_largest_brand": (top_brand / len(kept)) if kept else 0.0,
        "meets_3_4_floors": (
            len(kept) >= 40 and len(brands) >= 20 and len(creators) >= 20
        ),
    }
