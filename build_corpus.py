"""Flatten the persisted raw video responses into one corpus file.

The recon state stored only domains per video. The event build needs titles,
descriptions and view counts, and roster naming under mapping 9c needs the
disclosure text. All of it is already in data/raw/youtube/videos_*.json,
persisted before parsing exactly so a later need could be served without
re-retrieval. This is that later need.
"""
import json, sys, gzip
from pathlib import Path

OUT = Path("data/corpus.jsonl.gz")

def main():
    files = sorted(Path("data/raw/youtube").glob("videos_*.json"))
    seen, n = set(), 0
    with gzip.open(OUT, "wt", encoding="utf-8") as fh:
        for f in files:
            try:
                d = json.loads(f.read_text())
            except Exception:
                continue
            for v in d.get("items", []):
                vid = v.get("id")
                if not vid or vid in seen:
                    continue
                seen.add(vid)
                sn = v.get("snippet", {})
                st = v.get("statistics", {})
                fh.write(json.dumps({
                    "id": vid,
                    "channel_id": sn.get("channelId", ""),
                    "published_at": sn.get("publishedAt", ""),
                    "title": sn.get("title", ""),
                    "description": sn.get("description", ""),
                    "view_count": int(st["viewCount"]) if st.get("viewCount") else None,
                }, separators=(",", ":")) + "\n")
                n += 1
    print(f"files {len(files)}, unique videos {n} -> {OUT} "
          f"({OUT.stat().st_size/1e6:.1f} MB)")

if __name__ == "__main__":
    main()
