#!/usr/bin/env python3
"""Append a lightweight daily growth snapshot to state/growth_log.jsonl."""

from __future__ import annotations

import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from content_engine import append_jsonl, utc_now_iso
from ig_client import InstagramAPIError, InstagramGraphClient, load_dotenv


def main() -> int:
    load_dotenv(BASE_DIR / ".env")
    try:
        client = InstagramGraphClient.from_env("v27.0")
        acc = client.verify_account()
        media = client.list_recent_media(limit=25)
    except InstagramAPIError as exc:
        print(f"Growth log skipped: {exc}", file=sys.stderr)
        return 0

    total_likes = sum(int(m.get("like_count", 0) or 0) for m in media)
    total_comments = sum(int(m.get("comments_count", 0) or 0) for m in media)
    top = max(media, key=lambda m: (int(m.get("like_count", 0) or 0), int(m.get("comments_count", 0) or 0)), default={})

    record = {
        "at": utc_now_iso(),
        "followers": int(acc.get("followers_count", 0) or 0),
        "media_count": int(acc.get("media_count", 0) or 0),
        "recent_likes": total_likes,
        "recent_comments": total_comments,
        "top_reel": top.get("permalink", ""),
        "top_likes": int(top.get("like_count", 0) or 0) if top else 0,
    }
    append_jsonl(BASE_DIR / "state" / "growth_log.jsonl", record)
    print(json.dumps(record, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
