"""Zero-dependency Meta Instagram Graph API client (Python 3.9+)."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional


class InstagramAPIError(RuntimeError):
    """Raised when the Meta Graph API returns an error or times out."""

    def __init__(self, message: str, status_code: Optional[int] = None, error_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code


def load_dotenv(env_path: Path) -> Dict[str, str]:
    """Load simple KEY=VALUE pairs from a .env file without overriding existing env vars."""
    loaded: Dict[str, str] = {}
    if not env_path.exists():
        return loaded
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val
        loaded[key] = val
    return loaded


def _friendly_error_hint(code: Optional[int], message: str, subcode: Optional[int] = None) -> str:
    msg_lower = message.lower()
    if subcode == 5258005 or "api access blocked" in msg_lower:
        return (
            "Meta blocked API access at the app/account level (code 200, subcode 5258005). "
            "Do NOT retry rapidly. Check Facebook security alerts, Meta App Dashboard Required Actions, "
            "and Business Support Home for restrictions or appeals."
        )
    if code == 190 or "token" in msg_lower or "oauth" in msg_lower:
        return "Access token is missing, invalid, or expired. Refresh your long-lived token in .env."
    if code == 10 or "permission" in msg_lower:
        return "Missing Meta app permission. Check instagram_content_publish / instagram_manage_comments."
    if code in (4, 17, 32, 613) or "rate limit" in msg_lower:
        return "Meta rate limit reached. Wait a few minutes before retrying."
    if "media" in msg_lower and "download" in msg_lower:
        return "Meta could not fetch the media URL. Make sure media_url is a direct, public HTTPS link."
    if "unsupported" in msg_lower or "aspect" in msg_lower or "codec" in msg_lower:
        return "Video format issue. Normalize to 1080x1920 H.264/AAC using `python3 run.py prep-video`."
    return message


class InstagramGraphClient:
    """Thin wrapper over the official Meta Instagram Graph API."""

    def __init__(
        self,
        access_token: str,
        ig_user_id: str,
        api_version: str = "v21.0",
        timeout_seconds: int = 30,
    ) -> None:
        self.access_token = access_token.strip()
        self.ig_user_id = ig_user_id.strip()
        self.api_version = api_version.strip("/")
        self.base_url = f"https://graph.facebook.com/{self.api_version}"
        self.timeout_seconds = timeout_seconds

    @classmethod
    def from_env(cls, api_version: str = "v21.0") -> "InstagramGraphClient":
        token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
        user_id = os.environ.get("IG_USER_ID", "").strip()
        if not token or token == "your_long_lived_meta_access_token_here":
            raise InstagramAPIError("IG_ACCESS_TOKEN is not configured in .env.")
        if not user_id or user_id == "your_instagram_business_account_id_here":
            raise InstagramAPIError("IG_USER_ID is not configured in .env.")
        return cls(access_token=token, ig_user_id=user_id, api_version=api_version)

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        query: Dict[str, Any] = dict(params or {})
        query["access_token"] = self.access_token
        url = f"{self.base_url}/{path.lstrip('/')}"
        encoded_query = urllib.parse.urlencode({k: v for k, v in query.items() if v is not None})

        body: Optional[bytes] = None
        if method.upper() == "GET":
            url = f"{url}?{encoded_query}"
        else:
            form: Dict[str, Any] = dict(data or {})
            form["access_token"] = self.access_token
            body = urllib.parse.urlencode({k: v for k, v in form.items() if v is not None}).encode("utf-8")

        req = urllib.request.Request(url, data=body, method=method.upper())
        if body is not None:
            req.add_header("Content-Type", "application/x-www-form-urlencoded")

        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            raw_err = exc.read().decode("utf-8", errors="replace")
            try:
                err_obj = json.loads(raw_err).get("error", {})
                err_msg = err_obj.get("message", raw_err)
                err_code = err_obj.get("code")
                err_subcode = err_obj.get("error_subcode")
            except ValueError:
                err_msg = raw_err
                err_code = None
                err_subcode = None
            hint = _friendly_error_hint(err_code, err_msg, subcode=err_subcode)
            raise InstagramAPIError(
                f"Graph API {method} /{path.lstrip('/')} failed ({exc.code}): {hint}",
                status_code=exc.code,
                error_code=err_code,
            ) from exc
        except urllib.error.URLError as exc:
            raise InstagramAPIError(f"Network error calling Meta Graph API: {exc.reason}") from exc

    def verify_account(self) -> Dict[str, Any]:
        return self._request(
            "GET",
            self.ig_user_id,
            params={"fields": "id,username,name,followers_count,media_count"},
        )

    def get_content_publishing_limit(self) -> Dict[str, Any]:
        return self._request(
            "GET",
            f"{self.ig_user_id}/content_publishing_limit",
            params={"fields": "config,quota_usage"},
        )

    def wait_for_container(
        self,
        container_id: str,
        poll_interval: int = 5,
        timeout_seconds: int = 180,
    ) -> Dict[str, Any]:
        deadline = time.time() + timeout_seconds
        last_status: Dict[str, Any] = {}
        while time.time() < deadline:
            last_status = self._request(
                "GET",
                container_id,
                params={"fields": "status_code,status"},
            )
            code = last_status.get("status_code")
            if code == "FINISHED":
                return last_status
            if code in ("ERROR", "EXPIRED"):
                raise InstagramAPIError(
                    f"Media container {container_id} failed with status {code}: {last_status.get('status', '')}"
                )
            time.sleep(poll_interval)
        raise InstagramAPIError(
            f"Timed out waiting for media container {container_id} (last status: {last_status.get('status_code')})."
        )

    def publish_container(self, creation_id: str) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"{self.ig_user_id}/media_publish",
            data={"creation_id": creation_id},
        )

    def publish_reel(
        self,
        video_url: str,
        caption: str,
        share_to_feed: bool = True,
        cover_url: Optional[str] = None,
        wait_timeout: int = 180,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": "true" if share_to_feed else "false",
        }
        if cover_url:
            payload["cover_url"] = cover_url
        created = self._request("POST", f"{self.ig_user_id}/media", data=payload)
        creation_id = created.get("id")
        if not creation_id:
            raise InstagramAPIError(f"No container ID returned when creating Reel: {created}")
        self.wait_for_container(creation_id, timeout_seconds=wait_timeout)
        published = self.publish_container(creation_id)
        return {"creation_id": creation_id, "media_id": published.get("id"), "raw": published}

    def publish_story(
        self,
        media_url: str,
        is_video: bool = True,
        wait_timeout: int = 180,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"media_type": "STORIES"}
        if is_video:
            payload["video_url"] = media_url
        else:
            payload["image_url"] = media_url
        created = self._request("POST", f"{self.ig_user_id}/media", data=payload)
        creation_id = created.get("id")
        if not creation_id:
            raise InstagramAPIError(f"No container ID returned when creating Story: {created}")
        self.wait_for_container(creation_id, timeout_seconds=wait_timeout)
        published = self.publish_container(creation_id)
        return {"creation_id": creation_id, "media_id": published.get("id"), "raw": published}

    def list_recent_media(self, limit: int = 10) -> List[Dict[str, Any]]:
        resp = self._request(
            "GET",
            f"{self.ig_user_id}/media",
            params={
                "fields": "id,caption,media_type,media_product_type,permalink,timestamp,comments_count,like_count",
                "limit": limit,
            },
        )
        return list(resp.get("data", []))

    def list_comments(self, media_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        resp = self._request(
            "GET",
            f"{media_id}/comments",
            params={
                "fields": "id,text,username,timestamp,replies{id,username,text,timestamp}",
                "limit": limit,
            },
        )
        return list(resp.get("data", []))

    def reply_to_comment(self, comment_id: str, message: str) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"{comment_id}/replies",
            data={"message": message},
        )

    def post_comment(self, media_id: str, message: str) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"{media_id}/comments",
            data={"message": message},
        )

    @staticmethod
    def exchange_long_lived_token(
        app_id: str,
        app_secret: str,
        short_lived_token: str,
        api_version: str = "v21.0",
        timeout_seconds: int = 30,
    ) -> Dict[str, Any]:
        params = urllib.parse.urlencode(
            {
                "grant_type": "fb_exchange_token",
                "client_id": app_id.strip(),
                "client_secret": app_secret.strip(),
                "fb_exchange_token": short_lived_token.strip(),
            }
        )
        url = f"https://graph.facebook.com/{api_version.strip('/')}/oauth/access_token?{params}"
        try:
            with urllib.request.urlopen(url, timeout=timeout_seconds) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raw_err = exc.read().decode("utf-8", errors="replace")
            raise InstagramAPIError(f"Token exchange failed ({exc.code}): {raw_err}", status_code=exc.code) from exc
