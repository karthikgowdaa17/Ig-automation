"""Offline unit & smoke tests for the Hindi Instagram Automation project."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from content_engine import (
    build_caption,
    create_queue_item,
    is_video_url,
    normalize_hashtags,
    pick_rule_based_reply,
    resolve_media_url,
    select_next_publishable,
    should_skip_comment,
)
from ig_client import InstagramGraphClient


class ContentEngineTests(unittest.TestCase):
    def test_normalize_hashtags_dedupes_and_prefixes(self) -> None:
        tags = normalize_hashtags(["HindiTips", "#hinditips", " India Reels "], ["#Default"], max_count=10)
        self.assertEqual(tags, ["#HindiTips", "#IndiaReels", "#Default"])

    def test_build_caption(self) -> None:
        out = build_caption("Namaste dosto!", ["#Hindi", "#Reels"])
        self.assertEqual(out, "Namaste dosto!\n\n#Hindi #Reels")

    def test_create_queue_item_status_and_url(self) -> None:
        draft = create_queue_item("reel", "Test", ["hindi"], ["#Base"])
        self.assertEqual(draft["status"], "needs_media")

        ready = create_queue_item(
            "reel",
            "Test",
            ["hindi"],
            ["#Base"],
            media_url="https://cdn.example.com/v1.mp4",
        )
        self.assertEqual(ready["status"], "pending")
        self.assertEqual(resolve_media_url(ready), "https://cdn.example.com/v1.mp4")

    def test_rejects_http_media_url(self) -> None:
        item = {"status": "pending", "type": "reel", "media_url": "http://insecure.example/v.mp4"}
        self.assertIsNone(resolve_media_url(item))
        self.assertIsNone(select_next_publishable([item]))

    def test_resolves_relative_media_file_with_https_base(self) -> None:
        item = {"status": "pending", "type": "reel", "media_file": "day1/reel1.mp4"}
        self.assertEqual(
            resolve_media_url(item, base_url="https://pub.example.com/ig/"),
            "https://pub.example.com/ig/day1/reel1.mp4",
        )

    def test_is_video_url(self) -> None:
        self.assertTrue(is_video_url("https://cdn.example.com/clip.MP4?token=abc"))
        self.assertFalse(is_video_url("https://cdn.example.com/story.jpg"))

    def test_comment_filtering_and_replies(self) -> None:
        rules = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))["comment_rules"]
        skip_kw = rules["skip_keywords"]
        self.assertEqual(
            should_skip_comment({"id": "1", "username": "me", "text": "hi"}, "me", set(), skip_kw),
            "own_comment",
        )
        self.assertEqual(
            should_skip_comment({"id": "2", "username": "spammer", "text": "Check https://scam.example"}, "me", set(), skip_kw),
            "spam_keyword:https://",
        )
        self.assertEqual(
            should_skip_comment({"id": "3", "username": "fan", "text": "Nice!"}, "me", {"3"}, skip_kw),
            "already_replied",
        )
        self.assertEqual(
            should_skip_comment(
                {"id": "4", "username": "fan", "text": "Nice!", "replies": {"data": [{"username": "me"}]}},
                "me",
                set(),
                skip_kw,
            ),
            "already_has_own_reply",
        )
        self.assertIsNone(
            should_skip_comment({"id": "5", "username": "fan", "text": "Mast video bhai!"}, "me", set(), skip_kw)
        )
        reply = pick_rule_based_reply("Mast video bhai!", rules)
        self.assertIn("shukriya", reply.lower())


class GraphClientMockTests(unittest.TestCase):
    def test_publish_reel_two_step_flow(self) -> None:
        client = InstagramGraphClient(access_token="fake-token", ig_user_id="12345")
        responses = [
            {"id": "container-99"},
            {"status_code": "FINISHED"},
            {"id": "media-777"},
        ]
        with patch.object(client, "_request", side_effect=responses) as mock_req:
            result = client.publish_reel("https://cdn.example.com/r.mp4", "Hindi caption")
        self.assertEqual(result["creation_id"], "container-99")
        self.assertEqual(result["media_id"], "media-777")
        self.assertEqual(mock_req.call_count, 3)

    def test_publish_story_image_flow(self) -> None:
        client = InstagramGraphClient(access_token="fake-token", ig_user_id="12345")
        responses = [
            {"id": "story-11"},
            {"status_code": "FINISHED"},
            {"id": "media-888"},
        ]
        with patch.object(client, "_request", side_effect=responses):
            result = client.publish_story("https://cdn.example.com/s.jpg", is_video=False)
        self.assertEqual(result["media_id"], "media-888")

    def test_reply_to_comment(self) -> None:
        client = InstagramGraphClient(access_token="fake-token", ig_user_id="12345")
        with patch.object(client, "_request", return_value={"id": "rep-1"}) as mock_req:
            res = client.reply_to_comment("c-42", "Shukriya bhai!")
        self.assertEqual(res["id"], "rep-1")
        mock_req.assert_called_once_with("POST", "c-42/replies", data={"message": "Shukriya bhai!"})

    def test_post_comment(self) -> None:
        client = InstagramGraphClient(access_token="fake-token", ig_user_id="12345")
        with patch.object(client, "_request", return_value={"id": "c-99"}) as mock_req:
            res = client.post_comment("m-7", "1 ya 2? Comment karo!")
        self.assertEqual(res["id"], "c-99")
        mock_req.assert_called_once_with("POST", "m-7/comments", data={"message": "1 ya 2? Comment karo!"})

    def test_check_publish_pace(self) -> None:
        from datetime import datetime, timedelta
        from content_engine import check_publish_pace

        with tempfile.TemporaryDirectory() as td:
            hist = Path(td) / "history.jsonl"
            now = datetime.now().astimezone()
            hist.write_text(json.dumps({"event": "published", "at": (now - timedelta(hours=1)).isoformat()}) + "\n")
            self.assertIsNotNone(check_publish_pace(hist, max_per_day=2, min_gap_hours=6))
            self.assertIsNone(check_publish_pace(hist, max_per_day=2, min_gap_hours=0.5))
            hist.write_text(
                json.dumps({"event": "published", "at": (now - timedelta(minutes=30)).isoformat()}) + "\n"
                + json.dumps({"event": "published", "at": (now - timedelta(minutes=15)).isoformat()}) + "\n"
            )
            reason = check_publish_pace(hist, max_per_day=2, min_gap_hours=0.1)
            self.assertTrue(reason and reason.startswith("daily_cap_reached"))


if __name__ == "__main__":
    unittest.main()
