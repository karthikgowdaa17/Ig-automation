# Hindi Instagram Reels Automation (24/7 Cloud via GitHub Actions)

A **\$0/month** end-to-end Instagram Reels publishing and Hindi comment-reply automation pipeline powered by the **official Meta Instagram Graph API (`v27.0`)** and **GitHub Actions** — no Zapier, no paid SaaS schedulers, no laptop required to stay awake.

> **Security Model:** This repository contains **zero API keys, zero access tokens, and zero `.env` files**. All Meta credentials are injected exclusively at runtime via encrypted **GitHub Actions Secrets** (`IG_ACCESS_TOKEN`, `IG_USER_ID`, `PUBLIC_MEDIA_BASE_URL`).

---

## Architecture

```mermaid
flowchart TD
    A["Content Plan<br/>(config.json + hindi_reels_plan.json)"] --> B["Media Pipeline<br/>(generate_hindi_reels.py)"]
    B --> B1["9:16 AI Artwork"]
    B --> B2["Hindi Neural TTS<br/>(edge-tts: Madhur / Swara)"]
    B --> B3["Procedural Ambient Music<br/>(numpy)"]
    B1 --> B4["Compositor & Encoder<br/>(Pillow + ffmpeg H.264/AAC)"]
    B2 --> B4
    B3 --> B4
    B4 --> C["Public HTTPS Media CDN<br/>(GitHub Releases: ig-media-cdn)"]
    B4 --> D["Queue State<br/>(queue/posts.json)"]
    C --> D

    GH["GitHub Actions Cron (24/7 Cloud)<br/>9 AM · 12 PM · 3 PM · 6 PM · 9 PM IST"] --> R["CLI Runner (run.py)"]
    SEC["GitHub Actions Secrets<br/>(encrypted at rest)"] --> R
    D --> R
    R --> G["Meta Graph API Client<br/>(ig_client.py — stdlib only)"]
    G --> IG["Instagram Graph API v27.0<br/>(graph.facebook.com)"]
    IG --> ACC["Instagram Professional Account"]
    R --> H["State & Audit Logs<br/>(history.jsonl + replied_comments.json)"]
    H -->|"auto-commit [skip ci]"| D
```

---

## Why Direct Meta Graph API + GitHub Actions?

| Feature | Zapier Free Plan | This Pipeline |
|---|---|---|
| Monthly Cost | \$0 (100 tasks/mo) → **\$19.99–\$29.99/mo** paid | **\$0/month forever** |
| Daily Volume | Exceeds cap at 3–5 Reels/day | **100 posts / 24h** API quota |
| Triggers / Features | No native "New Comment" trigger | Reels, Stories & comment replies |
| 24/7 Reliability | Depends on Zapier task quota | Runs in the cloud on GitHub Actions |
| Core Dependencies | SaaS lock-in | **Zero third-party packages** (Python stdlib) |

---

## Repository Structure

| Path | Purpose |
|---|---|
| `ig_client.py` | Zero-dependency Meta Instagram Graph API `v27.0` client (2-step async Reel/Story publishing, status polling, comment fetch/reply, quota check, token exchange, explicit `5258005` / `190` / rate-limit error diagnostics). |
| `content_engine.py` | Pure queue & safety logic: JSON/JSONL persistence, hashtag normalization/deduplication, HTTPS URL validation, FIFO selection, spam filtering, Hinglish rule-based replies. |
| `run.py` | Single CLI entry point (`status`, `verify`, `exchange-token`, `add-post`, `publish-next`, `fetch-comments`, `reply-comment`, `auto-reply`, `prep-video`, `daily-report`). |
| `generate_hindi_reels.py` | Offline media generator: Hindi neural TTS (`edge-tts`), synthesized minor-chord ambient music (`numpy`), Ken Burns motion + kinetic overlays (`Pillow`), `1080×1920` H.264/AAC encoding (`ffmpeg`), and cover PNG generation. |
| `video_builder.py` | Normalizes any raw video into Instagram Reels specs (`1080×1920`, 9:16, 30 fps, `yuv420p`, `+faststart`). |
| `config.json` | Single source of truth for niche, Hindi voice defaults, peak IST schedule, hashtags, and spam/reply rules. |
| `hindi_reels_plan.json` | Structured metadata for the 5-Reel Hindi psychology/mentalism batch. |
| `queue/posts.json` | Persistent queue tracking `needs_media`, `pending`, `published`, and `failed` posts. |
| `state/` | Append-only audit log (`history.jsonl`) and deduplication set (`replied_comments.json`). |
| `tests/test_smoke.py` | Offline `unittest` suite (10 tests) mocking Graph API 2-step flows — zero live network calls. |
| `.github/workflows/publish.yml` | 24/7 scheduled cloud publisher (5 peak IST slots daily + manual dispatch with `dry_run_publish`, `verify_only`, `status_only`, and `publish_and_reply`). |
| `.github/workflows/ci.yml` | Automated syntax checks, unit tests, and git-tracked secret scanning on every push/PR. |
| `.env.example` | Safe placeholder template for local development (real `.env` is strictly git-ignored). |
| `requirements-media.txt` | Optional packages only needed if running `generate_hindi_reels.py` locally. |

---

## Peak Indian Schedule (IST → UTC)

GitHub Actions schedules run in **UTC**. Since India (`Asia/Kolkata`, `UTC+05:30`) has no daylight saving time:

| India Time (IST) | UTC Cron Expression |
|---|---|
| **09:00 AM IST** | `30 3 * * *` |
| **12:00 PM IST** | `30 6 * * *` |
| **03:00 PM IST** | `30 9 * * *` |
| **06:00 PM IST** | `30 12 * * *` |
| **09:00 PM IST** | `30 15 * * *` |

Each scheduled run:
1. Runs offline unit tests first (`tests/test_smoke.py`).
2. Verifies the live Instagram connection (`run.py verify`).
3. Publishes the next `pending` Reel/Story with a valid HTTPS URL (`run.py publish-next`).
4. Fetches unreplied comments, skips spam/links/own comments, and posts safe Hindi/Hinglish replies (`run.py auto-reply`).
5. Commits updated state (`queue/posts.json`, `state/history.jsonl`, `state/replied_comments.json`) back to `main` with `[skip ci]` so cloud runs never double-post or double-reply.

---

## Security Design

- **No secrets in Git:** `.gitignore` blocks `.env`, `.env.*` (except `.env.example`), `*.pem`, `*.key`, `*.secret`, and all raw media/build artifacts.
- **Least-privilege secrets:** Only `IG_ACCESS_TOKEN`, `IG_USER_ID`, and `PUBLIC_MEDIA_BASE_URL` are stored in GitHub Actions Secrets. `META_APP_SECRET` is never uploaded to GitHub.
- **Automated CI secret gate:** `.github/workflows/ci.yml` fails immediately if any `.env` file or known token pattern (`EAA...`, `ghp_...`, `gho_...`, `github_pat_...`, `AKIA...`, private keys) appears in tracked files.
- **No retry storms:** Hard Meta errors (`code 190` token expired, `code 200 / subcode 5258005` API access blocked) abort cleanly with readable diagnostics instead of spamming retries.
- **Concurrency lock:** `concurrency: { group: ig-publisher, cancel-in-progress: false }` prevents overlapping cloud runs from publishing the same Reel twice.

---

## Required GitHub Actions Secrets

Under **Settings → Secrets and variables → Actions → Repository secrets**:

| Secret Name | Value |
|---|---|
| `IG_ACCESS_TOKEN` | Your Meta Unified Login / System-User Access Token |
| `IG_USER_ID` | Your numeric Instagram Business/Creator Account ID |
| `PUBLIC_MEDIA_BASE_URL` | Base public HTTPS URL for hosted `.mp4` / cover files |

---

## Local Usage (Optional)

```bash
# 1. Configure local env (never commit .env)
cp .env.example .env

# 2. Check readiness & run tests
python3 -m unittest discover -s tests -v
python3 run.py status
python3 run.py verify

# 3. Preview next Reel without posting
python3 run.py publish-next --dry-run

# 4. Generate 5 new Hindi Reels locally (optional)
pip install -r requirements-media.txt
python3 generate_hindi_reels.py
```

### Manual Cloud Trigger
In GitHub: **Actions → Instagram Cloud Publisher (24/7) → Run workflow**, choose one of:
- `verify_only` — test live API auth using GitHub Secrets
- `status_only` — print queue & config summary
- `dry_run_publish` — preview the next queued Reel without posting
- `publish_and_reply` — publish next ready Reel + auto-reply to comments + persist state

---

## License / Notes
- Built with zero third-party dependencies in the core publishing engine (`Python 3.9+` compatible).
- Remember to enable **2FA** on your Facebook admin and Instagram accounts to avoid automated Meta security flags (`subcode 5258005`).
- Media files (`.mp4`, `.png`) are intentionally excluded from Git history and served from **GitHub Releases** instead.
