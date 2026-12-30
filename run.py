#!/usr/bin/env python3
"""CLI runner for the Hindi Instagram Automation pipeline."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from content_engine import (
    append_jsonl,
    build_caption,
    check_publish_pace,
    create_queue_item,
    is_video_url,
    load_json,
    pick_rule_based_reply,
    resolve_media_url,
    save_json,
    select_next_publishable,
    should_skip_comment,
    utc_now_iso,
)
from ig_client import InstagramAPIError, InstagramGraphClient, load_dotenv
from video_builder import ffmpeg_path, ffmpeg_supports_drawtext, normalize_to_reel

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
ENV_PATH = BASE_DIR / ".env"


def load_config() -> Dict[str, Any]:
    return load_json(CONFIG_PATH, {})


def _paths(cfg: Dict[str, Any]) -> Dict[str, Path]:
    raw = cfg.get("paths", {})
    return {
        "queue": BASE_DIR / raw.get("queue_file", "queue/posts.json"),
        "history": BASE_DIR / raw.get("history_file", "state/history.jsonl"),
        "replied": BASE_DIR / raw.get("replied_comments_file", "state/replied_comments.json"),
        "reels": BASE_DIR / raw.get("reels_dir", "media/reels"),
        "stories": BASE_DIR / raw.get("stories_dir", "media/stories"),
        "published": BASE_DIR / raw.get("published_dir", "media/published"),
    }


def _env_configured() -> bool:
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    uid = os.environ.get("IG_USER_ID", "").strip()
    return (
        bool(token)
        and token != "your_long_lived_meta_access_token_here"
        and bool(uid)
        and uid != "your_instagram_business_account_id_here"
    )


def _load_replied_ids(path: Path) -> List[str]:
    data = load_json(path, [])
    return [str(x) for x in data] if isinstance(data, list) else []


def cmd_status(_args: argparse.Namespace) -> int:
    cfg = load_config()
    paths = _paths(cfg)
    queue: List[Dict[str, Any]] = load_json(paths["queue"], [])
    counts: Dict[str, int] = {}
    ready_https = 0
    for item in queue:
        st = item.get("status", "unknown")
        counts[st] = counts.get(st, 0) + 1
        if st == "pending" and resolve_media_url(item):
            ready_https += 1
    replied = _load_replied_ids(paths["replied"])
    print(json.dumps({
        "niche": cfg.get("niche"),
        "language": cfg.get("language"),
        "posts_per_day": cfg.get("posts_per_day"),
        "schedule_ist": cfg.get("schedule_ist"),
        "env_file_exists": ENV_PATH.exists(),
        "meta_credentials_configured": _env_configured(),
        "public_media_base_url_configured": os.environ.get("PUBLIC_MEDIA_BASE_URL", "").startswith("https://"),
        "ffmpeg_available": bool(ffmpeg_path()),
        "ffmpeg_drawtext": ffmpeg_supports_drawtext(),
        "queue_total": len(queue),
        "queue_by_status": counts,
        "ready_to_publish_now": ready_https,
        "replied_comments_tracked": len(replied),
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_verify(_args: argparse.Namespace) -> int:
    cfg = load_config()
    client = InstagramGraphClient.from_env(api_version=cfg.get("graph_api_version", "v21.0"))
    account = client.verify_account()
    limit_info: Dict[str, Any] = {}
    try:
        limit_info = client.get_content_publishing_limit()
    except InstagramAPIError as exc:
        limit_info = {"note": str(exc)}
    print(json.dumps({"account": account, "publishing_limit": limit_info}, indent=2, ensure_ascii=False))
    return 0


def cmd_exchange_token(args: argparse.Namespace) -> int:
    cfg = load_config()
    app_id = args.app_id or os.environ.get("META_APP_ID", "")
    app_secret = args.app_secret or os.environ.get("META_APP_SECRET", "")
    short_token = args.short_token or os.environ.get("SHORT_LIVED_TOKEN", "")
    if not (app_id and app_secret and short_token):
        print("Error: Provide META_APP_ID, META_APP_SECRET, and SHORT_LIVED_TOKEN via .env or flags.", file=sys.stderr)
        return 1
    result = InstagramGraphClient.exchange_long_lived_token(
        app_id=app_id,
        app_secret=app_secret,
        short_lived_token=short_token,
        api_version=cfg.get("graph_api_version", "v21.0"),
    )
    print(json.dumps(result, indent=2))
    print("\nCopy `access_token` above into IG_ACCESS_TOKEN inside .env (valid ~60 days).")
    return 0


def cmd_add_post(args: argparse.Namespace) -> int:
    cfg = load_config()
    paths = _paths(cfg)
    queue: List[Dict[str, Any]] = load_json(paths["queue"], [])
    raw_tags = [t.strip() for t in args.hashtags.split(",") if t.strip()] if args.hashtags else []
    item = create_queue_item(
        post_type=args.type,
        caption=args.caption,
        hashtags=raw_tags,
        default_hashtags=cfg.get("default_hashtags", []),
        max_hashtags=int(cfg.get("max_hashtags", 15)),
        media_url=args.media_url or "",
        media_file=args.media_file or "",
        script=args.script or "",
        story_text=args.story_text or "",
        scheduled_slot_ist=args.slot or "",
        cover_url=args.cover_url or "",
    )
    queue.append(item)
    save_json(paths["queue"], queue)
    print(json.dumps({"added": item}, indent=2, ensure_ascii=False))
    return 0


def cmd_publish_next(args: argparse.Namespace) -> int:
    cfg = load_config()
    paths = _paths(cfg)
    if args.respect_pace and not args.dry_run:
        skip = check_publish_pace(
            paths["history"],
            max_per_day=int(cfg.get("posts_per_day", 2)),
            min_gap_hours=float(cfg.get("min_hours_between_posts", 6)),
        )
        if skip:
            print(json.dumps({"published": False, "reason": skip}))
            return 0
    queue: List[Dict[str, Any]] = load_json(paths["queue"], [])
    match = select_next_publishable(queue, post_type=args.type)
    if not match:
        print(json.dumps({"published": False, "reason": "No pending queue item with a valid public HTTPS media_url."}))
        return 0
    idx, item, media_url = match
    full_caption = build_caption(item.get("caption", ""), item.get("hashtags", []))
    if args.dry_run:
        print(json.dumps({
            "dry_run": True,
            "id": item.get("id"),
            "type": item.get("type"),
            "media_url": media_url,
            "caption_preview": full_caption,
        }, indent=2, ensure_ascii=False))
        return 0

    client = InstagramGraphClient.from_env(api_version=cfg.get("graph_api_version", "v21.0"))
    try:
        if item.get("type") == "story":
            res = client.publish_story(media_url=media_url, is_video=is_video_url(media_url))
        else:
            res = client.publish_reel(
                video_url=media_url,
                caption=full_caption,
                cover_url=item.get("cover_url") or None,
            )
    except InstagramAPIError as exc:
        queue[idx]["status"] = "failed"
        queue[idx]["error"] = str(exc)
        save_json(paths["queue"], queue)
        append_jsonl(paths["history"], {
            "event": "publish_failed",
            "post_id": item.get("id"),
            "type": item.get("type"),
            "error": str(exc),
            "at": utc_now_iso(),
        })
        print(str(exc), file=sys.stderr)
        return 1

    media_id = res.get("media_id", "")
    queue[idx]["status"] = "published"
    queue[idx]["published_at"] = utc_now_iso()
    queue[idx]["ig_media_id"] = media_id
    queue[idx]["error"] = ""
    save_json(paths["queue"], queue)
    append_jsonl(paths["history"], {
        "event": "published",
        "post_id": item.get("id"),
        "type": item.get("type"),
        "ig_media_id": media_id,
        "media_url": media_url,
        "at": utc_now_iso(),
    })

    # Optional V2 engagement boosters: seed first comment + companion Story (best-effort)
    first_cmt_res: Dict[str, Any] = {}
    first_cmt = (item.get("first_comment") or "").strip()
    if media_id and first_cmt and cfg.get("auto_first_comment", True) and item.get("type") == "reel":
        try:
            first_cmt_res = client.post_comment(media_id, first_cmt)
            append_jsonl(paths["history"], {
                "event": "first_comment_posted",
                "post_id": item.get("id"),
                "ig_media_id": media_id,
                "comment_id": first_cmt_res.get("id", ""),
                "at": utc_now_iso(),
            })
        except InstagramAPIError as exc:
            first_cmt_res = {"error": str(exc)}

    story_res: Dict[str, Any] = {}
    story_url = (item.get("story_image_url") or "").strip()
    if story_url.startswith("https://") and cfg.get("auto_companion_story", True) and item.get("type") == "reel":
        try:
            story_res = client.publish_story(media_url=story_url, is_video=is_video_url(story_url))
            append_jsonl(paths["history"], {
                "event": "story_published",
                "post_id": item.get("id"),
                "story_media_id": story_res.get("media_id", ""),
                "at": utc_now_iso(),
            })
        except InstagramAPIError as exc:
            story_res = {"error": str(exc)}

    print(json.dumps({
        "published": True,
        "post_id": item.get("id"),
        "ig_media_id": media_id,
        "first_comment": first_cmt_res if first_cmt_res else None,
        "companion_story": story_res.get("media_id") if story_res.get("media_id") else (story_res if story_res else None),
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_fetch_comments(args: argparse.Namespace) -> int:
    cfg = load_config()
    paths = _paths(cfg)
    client = InstagramGraphClient.from_env(api_version=cfg.get("graph_api_version", "v21.0"))
    account = client.verify_account()
    own_username = account.get("username", "")
    replied_ids = set(_load_replied_ids(paths["replied"]))
    skip_keywords = cfg.get("comment_rules", {}).get("skip_keywords", [])
    max_replies = int(cfg.get("comment_rules", {}).get("max_replies_per_run", 15))

    pending: List[Dict[str, Any]] = []
    skipped = 0
    for media in client.list_recent_media(limit=args.limit):
        mid = media.get("id")
        if not mid:
            continue
        for c in client.list_comments(mid):
            reason = should_skip_comment(c, own_username, replied_ids, skip_keywords)
            if reason:
                skipped += 1
                continue
            pending.append({
                "comment_id": c.get("id"),
                "media_id": mid,
                "post_caption_snippet": (media.get("caption") or "")[:80],
                "username": c.get("username"),
                "text": c.get("text"),
                "timestamp": c.get("timestamp"),
            })
            if len(pending) >= max_replies:
                break
        if len(pending) >= max_replies:
            break

    print(json.dumps({"own_username": own_username, "pending_comments": pending, "skipped": skipped}, indent=2, ensure_ascii=False))
    return 0


def cmd_reply_comment(args: argparse.Namespace) -> int:
    cfg = load_config()
    paths = _paths(cfg)
    replied = _load_replied_ids(paths["replied"])
    if args.comment_id in set(replied):
        print(json.dumps({"replied": False, "reason": "already_replied", "comment_id": args.comment_id}))
        return 0
    if args.dry_run:
        print(json.dumps({"dry_run": True, "comment_id": args.comment_id, "message": args.message}, ensure_ascii=False))
        return 0
    client = InstagramGraphClient.from_env(api_version=cfg.get("graph_api_version", "v21.0"))
    res = client.reply_to_comment(args.comment_id, args.message)
    replied.append(args.comment_id)
    save_json(paths["replied"], replied)
    append_jsonl(paths["history"], {
        "event": "comment_replied",
        "comment_id": args.comment_id,
        "reply": args.message,
        "reply_id": res.get("id", ""),
        "at": utc_now_iso(),
    })
    print(json.dumps({"replied": True, "comment_id": args.comment_id, "reply_id": res.get("id")}, ensure_ascii=False))
    return 0


def cmd_auto_reply(args: argparse.Namespace) -> int:
    cfg = load_config()
    paths = _paths(cfg)
    rules = cfg.get("comment_rules", {})
    if not rules.get("auto_reply_enabled", True):
        print(json.dumps({"auto_reply": "disabled"}))
        return 0
    client = InstagramGraphClient.from_env(api_version=cfg.get("graph_api_version", "v21.0"))
    own_username = client.verify_account().get("username", "")
    replied = _load_replied_ids(paths["replied"])
    replied_set = set(replied)
    skip_keywords = rules.get("skip_keywords", [])
    max_replies = int(rules.get("max_replies_per_run", 15))
    results: List[Dict[str, Any]] = []

    for media in client.list_recent_media(limit=args.limit):
        mid = media.get("id")
        if not mid:
            continue
        for c in client.list_comments(mid):
            if should_skip_comment(c, own_username, replied_set, skip_keywords):
                continue
            reply_text = pick_rule_based_reply(c.get("text", ""), rules)
            cid = str(c.get("id"))
            if not reply_text:
                continue
            if args.dry_run:
                results.append({"dry_run": True, "comment_id": cid, "text": c.get("text"), "reply": reply_text})
            else:
                res = client.reply_to_comment(cid, reply_text)
                replied.append(cid)
                replied_set.add(cid)
                save_json(paths["replied"], replied)
                append_jsonl(paths["history"], {
                    "event": "comment_replied",
                    "comment_id": cid,
                    "reply": reply_text,
                    "reply_id": res.get("id", ""),
                    "at": utc_now_iso(),
                })
                results.append({"replied": True, "comment_id": cid, "reply": reply_text, "reply_id": res.get("id")})
            if len(results) >= max_replies:
                break
        if len(results) >= max_replies:
            break

    print(json.dumps({"count": len(results), "results": results}, indent=2, ensure_ascii=False))
    return 0


def cmd_prep_video(args: argparse.Namespace) -> int:
    out = normalize_to_reel(Path(args.input), Path(args.output), max_duration_seconds=args.max_seconds)
    print(json.dumps({"prepared": str(out)}))
    return 0


def cmd_daily_report(_args: argparse.Namespace) -> int:
    cfg = load_config()
    paths = _paths(cfg)
    today = datetime.now().date().isoformat()
    published_today = 0
    replies_today = 0
    if paths["history"].exists():
        for line in paths["history"].read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if not str(rec.get("at", "")).startswith(today):
                continue
            if rec.get("event") == "published":
                published_today += 1
            elif rec.get("event") == "comment_replied":
                replies_today += 1
    queue: List[Dict[str, Any]] = load_json(paths["queue"], [])
    print(json.dumps({
        "date": today,
        "target_posts_per_day": cfg.get("posts_per_day", 4),
        "published_today": published_today,
        "replies_today": replies_today,
        "pending_with_media": sum(1 for x in queue if x.get("status") == "pending" and resolve_media_url(x)),
        "needs_media_drafts": sum(1 for x in queue if x.get("status") == "needs_media"),
    }, indent=2, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Hindi Instagram Automation CLI (Meta Graph API)")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="Show local setup, queue, and credential readiness")
    sub.add_parser("verify", help="Verify live Meta Graph API token and Instagram account")

    ex = sub.add_parser("exchange-token", help="Exchange short-lived token for 60-day long-lived token")
    ex.add_argument("--app-id")
    ex.add_argument("--app-secret")
    ex.add_argument("--short-token")

    add = sub.add_parser("add-post", help="Add a Hindi/Hinglish Reel or Story draft to queue/posts.json")
    add.add_argument("--type", choices=["reel", "story"], default="reel")
    add.add_argument("--caption", required=True)
    add.add_argument("--hashtags", default="", help="Comma-separated hashtags")
    add.add_argument("--media-url", default="", help="Direct public HTTPS URL")
    add.add_argument("--media-file", default="", help="Filename relative to PUBLIC_MEDIA_BASE_URL")
    add.add_argument("--cover-url", default="")
    add.add_argument("--script", default="")
    add.add_argument("--story-text", default="")
    add.add_argument("--slot", default="", help="IST slot e.g. 09:00")

    pub = sub.add_parser("publish-next", help="Publish next ready Reel or Story from queue")
    pub.add_argument("--type", choices=["reel", "story"], default=None)
    pub.add_argument("--dry-run", action="store_true")
    pub.add_argument("--respect-pace", action="store_true", help="Enforce max posts_per_day and min_hours_between_posts")

    fc = sub.add_parser("fetch-comments", help="List unreplied safe comments on recent posts")
    fc.add_argument("--limit", type=int, default=5)

    rc = sub.add_parser("reply-comment", help="Reply to one comment ID and track it")
    rc.add_argument("--comment-id", required=True)
    rc.add_argument("--message", required=True)
    rc.add_argument("--dry-run", action="store_true")

    ar = sub.add_parser("auto-reply", help="Rule-based Hindi/Hinglish replies for unreplied comments")
    ar.add_argument("--limit", type=int, default=5)
    ar.add_argument("--dry-run", action="store_true")

    pv = sub.add_parser("prep-video", help="Normalize a video to 1080x1920 H.264/AAC Reel format")
    pv.add_argument("--input", required=True)
    pv.add_argument("--output", required=True)
    pv.add_argument("--max-seconds", type=int, default=90)

    sub.add_parser("daily-report", help="Print today's publishing and reply summary")
    return p


def main() -> int:
    load_dotenv(ENV_PATH)
    parser = build_parser()
    args = parser.parse_args()
    handlers = {
        "status": cmd_status,
        "verify": cmd_verify,
        "exchange-token": cmd_exchange_token,
        "add-post": cmd_add_post,
        "publish-next": cmd_publish_next,
        "fetch-comments": cmd_fetch_comments,
        "reply-comment": cmd_reply_comment,
        "auto-reply": cmd_auto_reply,
        "prep-video": cmd_prep_video,
        "daily-report": cmd_daily_report,
    }
    try:
        return handlers[args.command](args)
    except InstagramAPIError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
