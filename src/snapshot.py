"""Channel snapshot loading and frozen-artifact integrity, plan section 3.1.

Two jobs, both of which exist to make a claim checkable rather than trusted.

**Integrity.** Plan 3.1 records the SHA-256 of this plan, the donor mapping,
and the channel snapshot in the OSF registration, and requires the pipeline to
verify all three at load and refuse to run on a mismatch rather than warning.
A warning that scrolls past is not a control. All three files are equally
editable after registration, so all three are checked the same way.

**Assignment.** The snapshot carries one row per (channel, category)
membership so that dual membership is visible in the file rather than implied
by it. A channel enters the universe once, through the row where `category`
equals `assigned_category`. The plan fixes the rule: lowest rank number wins,
ties broken by category name alphabetically.

The assignment is recorded in the file AND recomputed here, and a disagreement
is an error. That is the point. If the file could assert an assignment the
rule does not produce, the deduplication would be an analyst decision taken at
export time, which is exactly what stating the rule in 3.1 was meant to
prevent.

Nothing here calls Social Blade. The snapshot is a static committed input; a
live call would let the sampling frame differ between runs and would make the
recorded hash meaningless.
"""

from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from . import config

# Plan 3.1: the top 150 US-based channels by subscriber count in EACH of six
# categories, nine hundred in total.
# Plan 3.1 (v1.11): Fashion replaces Lifestyle, which had no counterpart in any
# available taxonomy and was spread across several. The donor pool assembled for
# Lifestyle is majority apparel, so Fashion is the category that pool serves.
# Home & DIY is the pre-committed alternate if Fashion cannot supply 150.
CATEGORIES = ("Technology", "Fashion", "Food", "Fitness", "Gaming", "Finance")
PER_CATEGORY = 300   # plan 3.1 v1.18: extended from 150
EXPECTED_TOTAL = PER_CATEGORY * len(CATEGORIES)

# Plan 3.1 shortfall rule. Social Blade may not publish 150 ranked US channels
# in every category; Finance and Fitness are the likely shortfalls.
#   fewer than 150 -> take all available, record and publish the count
#   fewer than  50 -> the category is excluded from the study entirely
# Both thresholds are fixed in the plan rather than decided at capture, so a
# shortfall found during capture is not resolved by whoever ran the capture.
CATEGORY_FLOOR = 50

REQUIRED_COLUMNS = [
    "category", "rank", "channel_name", "channel_handle", "channel_id",
    "subscribers", "assigned_category", "captured_at", "source_url",
]

# Files whose SHA-256 goes into the registration.
FROZEN_ARTIFACTS = (
    "pre-analysis-plan-v1.md",
    "donor-term-mapping-v1.md",
    "channels.csv",
    # Plan 3.3.3: the word list decides which brand terms are excluded as
    # common words, so it is frozen and verified exactly like the documents
    # that name it. A later change to the upstream source must not be able to
    # alter, silently, which brands the study excluded.
    "data/frozen/common_words_5000.txt",
)

HASH_RECORD = config.REPO_ROOT / "data" / "frozen_hashes.json"


class IntegrityError(RuntimeError):
    pass


class NotFrozen(RuntimeError):
    pass


class SnapshotError(RuntimeError):
    pass


@dataclass(frozen=True)
class Channel:
    channel_id: str
    channel_name: str
    channel_handle: str
    category: str            # the assigned category; universe membership
    rank: int                # rank within the assigned category
    subscribers: int
    memberships: tuple[tuple[str, int], ...]   # every (category, rank) seen


@dataclass
class Snapshot:
    captured_at: str
    channels: list[Channel]
    sha256: str
    # Plan 3.1 requires the realised per-category counts to be published, not
    # merely checked, so they travel with the snapshot rather than being
    # recomputed by whoever reports them.
    ranked_counts: dict[str, int]
    short_categories: dict[str, int]      # 50 <= n < 150, taken in full
    excluded_categories: dict[str, int]   # n < 50, excluded from the study

    def by_category(self) -> dict[str, list[Channel]]:
        out: dict[str, list[Channel]] = {c: [] for c in CATEGORIES}
        for ch in self.channels:
            out.setdefault(ch.category, []).append(ch)
        return out

    def channel_ids(self) -> list[str]:
        return [c.channel_id for c in self.channels]


# ---------- hashing ----------

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def record_hashes(root: Path | None = None, path: Path | None = None) -> dict[str, str]:
    """Write the current digests. Run ONCE at freeze time, before registration.

    This is the founder's freeze action, not something a run should trigger.
    """
    root = root or config.REPO_ROOT
    path = path or HASH_RECORD
    digests = {name: sha256_file(root / name) for name in FROZEN_ARTIFACTS}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(digests, indent=2, sort_keys=True))
    return digests


def verify_frozen(root: Path | None = None, path: Path | None = None,
                  require: bool = True) -> dict[str, str]:
    """Check every frozen artifact against its recorded digest.

    Raises IntegrityError on any mismatch or missing file. Raises NotFrozen if
    no digests have been recorded yet, unless require=False, which is for
    pre-freeze work such as reconnaissance. There is no path that returns
    normally on a mismatch.
    """
    root = root or config.REPO_ROOT
    path = path or HASH_RECORD
    if not path.exists():
        if require:
            raise NotFrozen(
                f"no recorded hashes at {path}. The study is not frozen. "
                "Call record_hashes() at freeze time, before registration."
            )
        return {}

    recorded = json.loads(path.read_text())
    problems = []
    for name in FROZEN_ARTIFACTS:
        f = root / name
        if name not in recorded:
            problems.append(f"{name}: no digest recorded")
            continue
        if not f.exists():
            problems.append(f"{name}: recorded but missing from the repo")
            continue
        actual = sha256_file(f)
        if actual != recorded[name]:
            problems.append(
                f"{name}: MODIFIED since freeze\n"
                f"      recorded {recorded[name]}\n"
                f"      actual   {actual}"
            )
    if problems:
        raise IntegrityError(
            "frozen artifact verification failed; refusing to run.\n  "
            + "\n  ".join(problems)
        )
    return recorded


# ---------- assignment ----------

def resolve_assignment(memberships: list[tuple[str, int]]) -> str:
    """Plan 3.1: lowest rank number wins; ties broken alphabetically by
    category name. Stated in the plan so that assignment is not an analyst
    decision made at load time."""
    return min(memberships, key=lambda m: (m[1], m[0]))[0]


# ---------- loading ----------

def load_snapshot(path: Path | None = None, strict_counts: bool = True) -> Snapshot:
    path = path or (config.REPO_ROOT / "channels.csv")
    if not path.exists():
        raise SnapshotError(f"no channel snapshot at {path}")

    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise SnapshotError("snapshot is empty")

    missing = [c for c in REQUIRED_COLUMNS if c not in rows[0]]
    if missing:
        raise SnapshotError(
            f"snapshot is missing required columns: {missing}. "
            f"Plan 3.1 fixes the schema as {REQUIRED_COLUMNS}."
        )

    dates = {r["captured_at"].strip() for r in rows}
    if len(dates) != 1:
        raise SnapshotError(
            f"captured_at must be one fixed date on every row, found {sorted(dates)}. "
            "A snapshot spanning dates is not a single universe."
        )
    captured_at = dates.pop()

    by_id: dict[str, dict] = {}
    for r in rows:
        cid = r["channel_id"].strip()
        if not cid:
            raise SnapshotError(
                f"blank channel_id for {r.get('channel_handle')!r}. Plan 3.1 requires "
                "channel_id rather than deriving it: a handle that fails to resolve "
                "would drop the channel through an exclusion path in no rule."
            )
        cat = r["category"].strip()
        if cat not in CATEGORIES:
            raise SnapshotError(f"unknown category {cat!r} for {cid}")
        try:
            rank = int(r["rank"])
            subs = int(r["subscribers"])
        except (TypeError, ValueError) as exc:
            raise SnapshotError(f"non-numeric rank/subscribers for {cid}") from exc

        rec = by_id.setdefault(cid, {
            "channel_id": cid,
            "channel_name": r["channel_name"].strip(),
            "channel_handle": r["channel_handle"].strip(),
            "subscribers": subs,
            "memberships": [],
            "declared": set(),
        })
        rec["memberships"].append((cat, rank))
        rec["declared"].add(r["assigned_category"].strip())

    channels: list[Channel] = []
    for cid, rec in by_id.items():
        declared = rec["declared"]
        if len(declared) != 1:
            raise SnapshotError(
                f"{cid} declares conflicting assigned_category values {sorted(declared)}. "
                "Every row for a channel must name the same assignment."
            )
        declared_cat = declared.pop()
        computed = resolve_assignment(rec["memberships"])
        if declared_cat != computed:
            raise SnapshotError(
                f"{cid} ({rec['channel_name']}): assigned_category is "
                f"{declared_cat!r} but plan 3.1's rule yields {computed!r} from "
                f"memberships {sorted(rec['memberships'])}. Lowest rank number wins, "
                "ties broken alphabetically. The file may not assert an assignment "
                "the rule does not produce."
            )
        rank = dict(rec["memberships"])[computed]
        channels.append(Channel(
            channel_id=cid,
            channel_name=rec["channel_name"],
            channel_handle=rec["channel_handle"],
            category=computed,
            rank=rank,
            subscribers=rec["subscribers"],
            memberships=tuple(sorted(rec["memberships"])),
        ))

    ranked = {c: 0 for c in CATEGORIES}
    for ch in channels:
        for cat, _ in ch.memberships:
            ranked[cat] += 1

    over = {c: n for c, n in ranked.items() if n > PER_CATEGORY}
    if over and strict_counts:
        raise SnapshotError(
            f"more than the top {PER_CATEGORY} ranked rows in {over}. "
            "The capture took more than plan 3.1 defines as the universe."
        )

    # Plan 3.1: below the floor the category leaves the study; between the
    # floor and 150 it is taken in full and the count is published. Neither is
    # an error, and neither is a decision made here.
    excluded = {c: n for c, n in ranked.items() if n < CATEGORY_FLOOR}
    short = {c: n for c, n in ranked.items()
             if CATEGORY_FLOOR <= n < PER_CATEGORY}
    if excluded:
        channels = [ch for ch in channels if ch.category not in excluded]

    snap = Snapshot(
        captured_at=captured_at,
        channels=channels,
        sha256=sha256_file(path),
        ranked_counts=ranked,
        short_categories=short,
        excluded_categories=excluded,
    )
    return snap
