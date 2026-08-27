"""Digests for retrieval responses held outside the repository, plan section 10.

Section 10 splits raw responses by location. Trends responses are committed:
they are the outcome evidence, and every repeated pull is kept rather than
only the pointwise mean, because the cross-pull coefficient of variation is a
published quantity driving the exclusion in 3.3.5 and cannot be recomputed
from an averaged series. YouTube responses are published as an attachment to
the registration instead, being frame provenance at several hundred megabytes
that no model reads.

Section 10 then requires that "where a response is held outside the
repository, the repository records its digest, so a reader can confirm the
attachment matches what the analysis ran on." This module is that record.

Without it the split would be a downgrade: a reader could check the committed
Trends responses byte for byte but would have to take the YouTube attachment
on trust. The manifest closes that, and it is committed even though the files
it describes are not.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from . import config

ATTACHMENT_DIRS = ("youtube",)
MANIFEST_PATH = config.REPO_ROOT / "data" / "response_manifest.json"


class ManifestError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build(raw_dir: Path | None = None, subdirs: tuple[str, ...] = ATTACHMENT_DIRS) -> dict:
    """Digest every response held outside the repository."""
    raw_dir = raw_dir or config.RAW_DIR
    entries: dict[str, dict] = {}
    for sub in subdirs:
        d = raw_dir / sub
        if not d.exists():
            continue
        for p in sorted(d.rglob("*.json")):
            rel = str(p.relative_to(raw_dir))
            entries[rel] = {"sha256": _sha256(p), "bytes": p.stat().st_size}
    total = sum(e["bytes"] for e in entries.values())
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "note": (
            "Digests of raw retrieval responses published as an attachment to the "
            "registration rather than committed, per plan section 10. These files "
            "are NOT in version control. Until the attachment is made they exist "
            "only on the founder's machine under data/raw/; do not prune them."
        ),
        "file_count": len(entries),
        "total_bytes": total,
        "files": entries,
    }


def write(raw_dir: Path | None = None, path: Path | None = None) -> dict:
    path = path or MANIFEST_PATH
    m = build(raw_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(m, indent=2, sort_keys=True))
    return m


def verify(raw_dir: Path | None = None, path: Path | None = None) -> list[str]:
    """Check files on disk against the recorded digests.

    Returns the list of problems; empty means the attachment matches what the
    analysis ran on. Raises if no manifest has been written.
    """
    raw_dir = raw_dir or config.RAW_DIR
    path = path or MANIFEST_PATH
    if not path.exists():
        raise ManifestError(f"no manifest at {path}; run manifest.write() first")
    recorded = json.loads(path.read_text())["files"]

    problems = []
    for rel, meta in sorted(recorded.items()):
        f = raw_dir / rel
        if not f.exists():
            problems.append(f"{rel}: recorded but missing from disk")
            continue
        actual = _sha256(f)
        if actual != meta["sha256"]:
            problems.append(f"{rel}: MODIFIED (recorded {meta['sha256'][:12]}, "
                            f"actual {actual[:12]})")
    on_disk = set()
    for sub in ATTACHMENT_DIRS:
        d = raw_dir / sub
        if d.exists():
            on_disk |= {str(p.relative_to(raw_dir)) for p in d.rglob("*.json")}
    for rel in sorted(on_disk - set(recorded)):
        problems.append(f"{rel}: on disk but not in the manifest")
    return problems
