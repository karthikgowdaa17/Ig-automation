"""Queue management, Hindi/Hinglish formatting, and comment safety rules."""

from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v"}


def utc_now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def append_jsonl(path: Path, record: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def normalize_hashtags(raw_tags: List[str], default_tags: List[str], max_count: int = 15) -> List[str]:
    """Ensure each hashtag starts with '#', deduplicate case-insensitively, cap count."""
    cleaned: List[str] = []
    seen = set()
    for tag in list(raw_tags) + list(default_tags):
        token = re.sub(r"\s+", "", tag.strip())
        if not token:
            continue
        if not token.startswith("#"):
            token = f"#{token}"
        key = token.lower()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(token)
        if len(cleaned) >= max_count:
            break
    return cleaned


def build_caption(caption: str, hashtags: List[str]) -> str:
    body = caption.strip()
    tags = " ".join(hashtags).strip()
    if body and tags:
        return f"{body}\n\n{tags}"
    return body or tags


def resolve_media_url(item: Dict[str, Any], base_url: Optional[str] = None) -> Optional[str]:
    """Return a validated public HTTPS media URL for a queue item, or None."""
    direct = (item.get("media_url") or "").strip()
    if direct.startswith("https://"):
        return direct
    if direct.startswith("http://"):
        return None
    filename = (item.get("media_file") or "").strip()
    effective_base = (base_url or os.environ.get("PUBLIC_MEDIA_BASE_URL", "")).strip().rstrip("/")
    if filename and effective_base.startswith("https://"):
        return f"{effective_base}/{filename.lstrip('/')}"
    return None


def is_video_url(url: str) -> bool:
    clean = url.split("?", 1)[0].lower()
    return any(clean.endswith(ext) for ext in VIDEO_EXTENSIONS)


def create_queue_item(
    post_type: str,
    caption: str,
    hashtags: List[str],
    default_hashtags: List[str],
    max_hashtags: int = 15,
    media_url: str = "",
    media_file: str = "",
    script: str = "",
    story_text: str = "",
    scheduled_slot_ist: str = "",
    cover_url: str = "",
    first_comment: str = "",
    story_image_url: str = "",
) -> Dict[str, Any]:
    post_type_norm = post_type.strip().lower()
    if post_type_norm not in ("reel", "story"):
        raise ValueError(f"Unsupported post_type '{post_type}'. Use 'reel' or 'story'.")
    tags = normalize_hashtags(hashtags, default_hashtags, max_count=max_hashtags)
    has_media = media_url.strip().startswith("https://") or bool(media_file.strip())
    return {
        "id": f"post-{uuid.uuid4().hex[:8]}",
        "type": post_type_norm,
        "status": "pending" if has_media else "needs_media",
        "scheduled_slot_ist": scheduled_slot_ist.strip(),
        "caption": caption.strip(),
        "hashtags": tags,
        "script": script.strip(),
        "story_text": story_text.strip(),
        "media_url": media_url.strip(),
        "media_file": media_file.strip(),
        "cover_url": cover_url.strip(),
        "first_comment": first_comment.strip(),
        "story_image_url": story_image_url.strip(),
        "created_at": utc_now_iso(),
        "published_at": "",
        "ig_media_id": "",
        "error": "",
    }


def select_next_publishable(
    queue: List[Dict[str, Any]],
    post_type: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Optional[Tuple[int, Dict[str, Any], str]]:
    """Return (index, item, resolved_https_url) for the next ready item."""
    for idx, item in enumerate(queue):
        if item.get("status") != "pending":
            continue
        if post_type and item.get("type") != post_type:
            continue
        url = resolve_media_url(item, base_url=base_url)
        if url:
            return idx, item, url
    return None


def should_skip_comment(
    comment: Dict[str, Any],
    own_username: str,
    replied_ids: set,
    skip_keywords: List[str],
) -> Optional[str]:
    """Return a skip reason string if we should NOT reply to this comment, else None."""
    cid = str(comment.get("id", "")).strip()
    if not cid:
        return "missing_id"
    if cid in replied_ids:
        return "already_replied"
    username = (comment.get("username") or "").strip().lower()
    if own_username and username == own_username.strip().lower():
        return "own_comment"
    existing_replies = (comment.get("replies") or {}).get("data") or []
    for rep in existing_replies:
        rep_user = (rep.get("username") or "").strip().lower()
        if own_username and rep_user == own_username.strip().lower():
            return "already_has_own_reply"
    text = (comment.get("text") or "").strip()
    if not text:
        return "empty_text"
    text_lower = text.lower()
    for kw in skip_keywords:
        if kw.lower() in text_lower:
            return f"spam_keyword:{kw}"
    return None


def pick_rule_based_reply(text: str, comment_rules: Dict[str, Any]) -> str:
    text_lower = text.lower()
    for rule in comment_rules.get("keyword_replies", []):
        for match in rule.get("match", []):
            if match.lower() in text_lower:
                return str(rule.get("reply", "")).strip()
    return str(comment_rules.get("fallback_reply", "")).strip()


def check_publish_pace(
    history_path: Path,
    max_per_day: int = 2,
    min_gap_hours: float = 6.0,
) -> Optional[str]:
    """Return a skip reason if daily cap or minimum gap between Reels would be violated."""
    if not history_path.exists():
        return None
    now = datetime.now().astimezone()
    today = now.date().isoformat()
    published_today = 0
    latest_dt: Optional[datetime] = None
    for raw in history_path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        try:
            rec = json.loads(raw)
        except ValueError:
            continue
        if rec.get("event") != "published":
            continue
        at_str = str(rec.get("at", "")).strip()
        if not at_str:
            continue
        try:
            dt = datetime.fromisoformat(at_str.replace("Z", "+00:00")).astimezone()
        except ValueError:
            continue
        if dt.date().isoformat() == today:
            published_today += 1
        if latest_dt is None or dt > latest_dt:
            latest_dt = dt
    if max_per_day > 0 and published_today >= max_per_day:
        return f"daily_cap_reached:{published_today}/{max_per_day}"
    if latest_dt is not None and min_gap_hours > 0:
        gap_h = (now - latest_dt).total_seconds() / 3600.0
        if gap_h < min_gap_hours:
            return f"min_gap_not_met:{gap_h:.1f}h<{min_gap_hours}h"
    return None
