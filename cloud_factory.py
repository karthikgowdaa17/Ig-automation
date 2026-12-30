#!/usr/bin/env python3
"""Zero-cost 24/7 Cloud Reel Factory (works on Ubuntu GitHub Actions & macOS).

When the queue has no pending Reels with media, automatically picks the next
unused viral Hindi topic from topic_bank.json, generates Hindi neural voiceover
(edge-tts), synthesizes ambient music (numpy), renders a sleek 1080x1920
kinetic dark-neon animated Reel + cover PNG (Pillow + ffmpeg), uploads both to
a public GitHub Release (`daily-auto`), queues the post in queue/posts.json,
and records the used topic in state/used_topics.json so topics never repeat.
"""

from __future__ import annotations

import asyncio
import json
import math
import os
import subprocess
import sys
import wave
from pathlib import Path
from typing import Dict, List, Tuple

import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from content_engine import create_queue_item, load_json, resolve_media_url, save_json

BANK_PATH = BASE_DIR / "topic_bank.json"
USED_PATH = BASE_DIR / "state" / "used_topics.json"
CONFIG_PATH = BASE_DIR / "config.json"
BUILD_DIR = BASE_DIR / "media" / "build_cloud"
OUT_DIR = BASE_DIR / "media" / "reels"

W, H = 1080, 1920
FPS = 24
SR = 44100


def find_font(candidates: List[str], size: int) -> ImageFont.FreeTypeFont:
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


FONT_BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Black.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]
FONT_COND_CANDIDATES = [
    "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]
FONT_SUB_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]


def hex_rgb(value: str) -> Tuple[int, int, int]:
    s = value.lstrip("#")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    words = text.split()
    lines: List[str] = []
    cur = ""
    for w in words:
        cand = (cur + " " + w).strip()
        bb = draw.textbbox((0, 0), cand, font=font)
        if bb[2] - bb[0] <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def audio_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        text=True,
    ).strip()
    return max(0.5, float(out))


async def synth_beats(beats: List[List[str]], voice: str, rate: str, beats_dir: Path) -> List[Tuple[Path, float]]:
    beats_dir.mkdir(parents=True, exist_ok=True)
    res: List[Tuple[Path, float]] = []
    for i, beat in enumerate(beats, start=1):
        mp3 = beats_dir / f"beat_{i:02d}.mp3"
        last_err = None
        for attempt in range(3):
            try:
                comm = edge_tts.Communicate(text=beat[0], voice=voice, rate=rate)
                await comm.save(str(mp3))
                if mp3.exists() and mp3.stat().st_size > 0:
                    last_err = None
                    break
            except Exception as exc:
                last_err = exc
                await asyncio.sleep(1.0 * (attempt + 1))
        if last_err is not None or not mp3.exists() or mp3.stat().st_size == 0:
            from gtts import gTTS
            gTTS(text=beat[0], lang="hi", slow=False).save(str(mp3))
        res.append((mp3, audio_duration(mp3)))
    return res


def synth_music(wav_path: Path, duration: float, base_hz: float = 110.0) -> None:
    n = int((duration + 0.5) * SR)
    t = np.linspace(0, n / SR, n, endpoint=False, dtype=np.float32)
    lfo = 0.72 + 0.28 * np.sin(2 * np.pi * 0.16 * t)
    pad = (
        0.38 * np.sin(2 * np.pi * base_hz * t)
        + 0.24 * np.sin(2 * np.pi * base_hz * 1.1892 * t + 0.7)
        + 0.22 * np.sin(2 * np.pi * base_hz * 1.4983 * t + 1.3)
        + 0.16 * np.sin(2 * np.pi * base_hz * 2.0 * t * 1.002)
    ) * lfo
    phase = np.mod(t, 0.58)
    pulse = np.exp(-phase * 11.5) * np.sin(2 * np.pi * (base_hz * 0.5) * t) * 0.5
    sig = pad * 0.52 + pulse * 0.42
    fade = np.minimum(1.0, t / 0.6) * np.minimum(1.0, (n / SR - t) / 0.8)
    pcm = (np.clip(sig * fade * 0.34, -0.95, 0.95) * 32767.0).astype(np.int16)
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def mix_audio(beat_files: List[Tuple[Path, float]], work: Path, base_hz: float) -> float:
    total = sum(d for _, d in beat_files) + 0.22 * (len(beat_files) - 1) + 0.35
    sil = work / "sil.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "0.22", "-c:a", "libmp3lame", "-q:a", "6", str(sil)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    concat = work / "concat.txt"
    entries: List[str] = []
    for i, (mp3, _) in enumerate(beat_files):
        entries.append(f"file '{mp3}'")
        if i < len(beat_files) - 1:
            entries.append(f"file '{sil}'")
    concat.write_text("\n".join(entries) + "\n", encoding="utf-8")
    vo = work / "vo.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-ar", str(SR), "-ac", "1", str(vo)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    music = work / "music.wav"
    synth_music(music, total, base_hz=base_hz)
    mixed = work / "mixed.m4a"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(vo), "-i", str(music),
            "-filter_complex",
            "[0:a]volume=1.2,acompressor=threshold=-18dB:ratio=3:attack=5:release=60[vo];"
            "[1:a]volume=0.16[bg];"
            "[vo][bg]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[out]",
            "-map", "[out]", "-c:a", "aac", "-b:a", "144k", "-ar", str(SR), str(mixed),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return audio_duration(mixed)


def make_gradient_bg(bg1: Tuple[int, int, int], bg2: Tuple[int, int, int]) -> Image.Image:
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    for c in range(3):
        arr[:, :, c] = np.clip(bg1[c] * (1.0 - y) + bg2[c] * y, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def build_beat_overlay(topic: Dict, beat: List[str]) -> Image.Image:
    _, badge, big_stat, subtitle = beat
    accent = hex_rgb(topic["theme"]["accent"])
    accent2 = hex_rgb(topic["theme"]["accent2"])

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f_kicker = find_font(FONT_BOLD_CANDIDATES, 30)
    f_head = find_font(FONT_COND_CANDIDATES, 76)
    f_badge = find_font(FONT_BOLD_CANDIDATES, 30)
    f_stat = find_font(FONT_BOLD_CANDIDATES, 74)
    f_sub = find_font(FONT_SUB_CANDIDATES, 44)
    f_wm = find_font(FONT_BOLD_CANDIDATES, 28)

    kicker = topic["niche"]
    kb = d.textbbox((0, 0), kicker, font=f_kicker)
    kw = kb[2] - kb[0] + 60
    d.rounded_rectangle([(W - kw) // 2, 118, (W + kw) // 2, 174], radius=28, fill=(*accent, 240))
    d.text((W // 2, 146), kicker, font=f_kicker, fill=(10, 12, 18, 255), anchor="mm")

    hy = 230
    for ln in wrap_text(d, topic["headline"], f_head, W - 120)[:2]:
        d.text((W // 2 + 3, hy + 4), ln, font=f_head, fill=(0, 0, 0, 190), anchor="mt")
        d.text((W // 2, hy), ln, font=f_head, fill=(255, 255, 255, 255), anchor="mt")
        hy += 88

    # Center spotlight punchline card
    bb = d.textbbox((0, 0), badge, font=f_badge)
    bw = bb[2] - bb[0] + 54
    d.rounded_rectangle([(W - bw) // 2, 820, (W + bw) // 2, 878], radius=29, fill=(12, 16, 28, 225), outline=(*accent2, 235), width=3)
    d.text((W // 2, 849), badge, font=f_badge, fill=(*accent2, 255), anchor="mm")

    sb = d.textbbox((0, 0), big_stat, font=f_stat)
    sw = min(W - 90, max(620, sb[2] - sb[0] + 92))
    d.rounded_rectangle([(W - sw) // 2, 914, (W + sw) // 2, 1084], radius=34, fill=(10, 12, 24, 215), outline=(*accent, 245), width=5)
    d.text((W // 2, 999), big_stat, font=f_stat, fill=(*accent, 255), anchor="mm")

    # Hinglish subtitle card
    sub_lines = wrap_text(d, subtitle, f_sub, W - 160)
    bh = len(sub_lines) * 58 + 52
    sy = 1290
    d.rounded_rectangle([72, sy, W - 72, sy + bh], radius=28, fill=(8, 10, 18, 225))
    ty = sy + 26
    for ln in sub_lines:
        d.text((W // 2, ty), ln, font=f_sub, fill=(255, 255, 255, 255), anchor="mt")
        ty += 58

    d.text((W // 2, 1785), "@mentalistt.___", font=f_wm, fill=(255, 255, 255, 190), anchor="mm")
    return layer


def render_topic(topic: Dict) -> Tuple[Path, Path, float]:
    tid = topic["id"]
    work = BUILD_DIR / tid
    work.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    beat_files = asyncio.run(synth_beats(topic["beats"], topic.get("voice", "hi-IN-MadhurNeural"), "+6%", work / "beats"))
    base_hz = 98.0 + (abs(hash(tid)) % 5) * 8.0
    total_dur = mix_audio(beat_files, work, base_hz=base_hz)

    bg_base = make_gradient_bg(hex_rgb(topic["theme"]["bg1"]), hex_rgb(topic["theme"]["bg2"]))
    accent = hex_rgb(topic["theme"]["accent"])
    accent2 = hex_rgb(topic["theme"]["accent2"])
    overlays = [build_beat_overlay(topic, b) for b in topic["beats"]]

    spans: List[Tuple[float, float, int]] = []
    cur = 0.0
    for i, (_, dur) in enumerate(beat_files):
        end = cur + dur + (0.22 if i < len(beat_files) - 1 else 0.35)
        spans.append((cur, end, i))
        cur = end

    # Deterministic floating glow particles
    rng = np.random.default_rng(abs(hash(tid)) % (2**31))
    particles = [(rng.uniform(80, W - 80), rng.uniform(220, H - 220), rng.uniform(14, 42), rng.uniform(0.3, 1.2), rng.uniform(0, 6.28)) for _ in range(18)]

    out_mp4 = OUT_DIR / f"{tid}.mp4"
    out_cover = OUT_DIR / f"{tid}_cover.png"
    total_frames = int(round(total_dur * FPS))

    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
        "-i", str(work / "mixed.m4a"),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    cover_saved = False
    for fidx in range(total_frames):
        t = fidx / FPS
        bi = spans[-1][2]
        for s, e, idx in spans:
            if s <= t <= e:
                bi = idx
                break
        frame = bg_base.convert("RGBA")
        anim = ImageDraw.Draw(frame, "RGBA")

        # Animated concentric glowing rings behind center card
        for r_idx, base_r in enumerate((260, 380, 500)):
            r = base_r + 22 * math.sin(t * 1.4 + r_idx * 1.1)
            col = accent if r_idx % 2 == 0 else accent2
            alpha = 48 - r_idx * 12
            anim.ellipse([W // 2 - r, 980 - r, W // 2 + r, 980 + r], outline=(*col, alpha), width=4)

        # Floating bokeh particles
        for px, py, pr, spd, ph in particles:
            yy = (py - t * spd * 38) % (H - 200) + 100
            xx = px + 18 * math.sin(t * 0.9 + ph)
            anim.ellipse([xx - pr, yy - pr, xx + pr, yy + pr], fill=(*accent2, 22))

        frame = Image.alpha_composite(frame, overlays[bi])
        pd = ImageDraw.Draw(frame, "RGBA")
        bar_w = int((W - 120) * (fidx / max(1, total_frames - 1)))
        pd.rounded_rectangle([60, 64, W - 60, 76], radius=6, fill=(255, 255, 255, 65))
        if bar_w > 8:
            pd.rounded_rectangle([60, 64, 60 + bar_w, 76], radius=6, fill=(*accent, 255))

        rgb = frame.convert("RGB")
        if not cover_saved and fidx == min(12, total_frames - 1):
            rgb.save(out_cover, quality=92)
            cover_saved = True
        proc.stdin.write(rgb.tobytes())

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed for {tid}:\n{err[-800:]}")
    return out_mp4, out_cover, total_dur


def upload_to_release(repo: str, tag: str, files: List[Path]) -> str:
    view = subprocess.run(["gh", "release", "view", tag, "--repo", repo], capture_output=True, text=True)
    if view.returncode != 0:
        subprocess.run(
            ["gh", "release", "create", tag, "--repo", repo, "--title", "Auto-Generated Daily Hindi Reels", "--notes", "Public HTTPS media assets auto-generated by GitHub Actions."],
            check=True,
        )
    subprocess.run(
        ["gh", "release", "upload", tag, "--repo", repo, "--clobber"] + [str(f) for f in files],
        check=True,
    )
    return f"https://github.com/{repo}/releases/download/{tag}"


def main() -> int:
    cfg = load_json(CONFIG_PATH, {})
    queue_path = BASE_DIR / cfg.get("paths", {}).get("queue_file", "queue/posts.json")
    queue = load_json(queue_path, [])
    pending_ready = [x for x in queue if x.get("status") == "pending" and resolve_media_url(x)]
    if pending_ready and "--force" not in sys.argv:
        print(json.dumps({"refilled": False, "reason": "queue_has_pending_reels", "pending_count": len(pending_ready)}))
        return 0

    bank = load_json(BANK_PATH, {"topics": []}).get("topics", [])
    used = set(load_json(USED_PATH, []))
    available = [t for t in bank if t["id"] not in used]
    if not available:
        # Cycle cleanly if all topics were used
        used = set()
        available = list(bank)
    if not available:
        print("Error: topic_bank.json is empty.", file=sys.stderr)
        return 1

    topic = available[0]
    mp4, cover, dur = render_topic(topic)
    repo = os.environ.get("GITHUB_REPOSITORY", "karthikgowdaa17/Ig-automation")
    tag = "daily-auto"
    base_url = upload_to_release(repo, tag, [mp4, cover])

    item = create_queue_item(
        post_type="reel",
        caption=topic["caption"],
        hashtags=topic["hashtags"],
        default_hashtags=cfg.get("default_hashtags", []),
        max_hashtags=int(cfg.get("max_hashtags", 5)),
        media_url=f"{base_url}/{mp4.name}",
        cover_url=f"{base_url}/{cover.name}",
        story_image_url=f"{base_url}/{cover.name}",
        first_comment=topic.get("first_comment", "Sacchi batao: ye aapne kabhi notice kiya hai? 1 = YES · 2 = NEVER 👇"),
        script=f"Auto Hindi ({topic['voice']}): {topic['headline']}",
    )
    item["id"] = topic["id"]
    queue.insert(0, item)
    save_json(queue_path, queue)

    used.add(topic["id"])
    save_json(USED_PATH, sorted(used))
    print(json.dumps({"refilled": True, "topic_id": topic["id"], "duration_s": round(dur, 2), "media_url": item["media_url"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
