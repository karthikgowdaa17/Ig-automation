#!/usr/bin/env python3
"""V2 High-Retention Multi-Scene Hindi Reel Renderer (15–19s, 4 scene cuts, clean minimal captions, seamless loop, Story card)."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
import wave
from pathlib import Path
from typing import List, Tuple

import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
SCENES_DIR = BASE_DIR / "media" / "v2_replaced"
BUILD_DIR = BASE_DIR / "media" / "build_v2"
OUT_DIR = BASE_DIR / "media" / "reels"

W, H = 1080, 1920
FPS = 30
SR = 44100

FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

REEL_ID = "v2_01_secretly_replaced"
VOICE = "hi-IN-MadhurNeural"
RATE = "+14%"

# (hindi_tts, scene_file, caption_line1, caption_accent, motion)
SCENES = [
    (
        "ये तीन साइन बताते हैं कि किसी ने तुम्हें चुपचाप रिप्लेस कर दिया है।",
        "scene1.jpg",
        "TUM REPLACE",
        "HO CHUKE HO.",
        "zoom_in",
    ),
    (
        "एक: उनके रिप्लाई अचानक छोटे और ठंडे हो गए हैं।",
        "scene2.jpg",
        "1. SHORT & COLD",
        "REPLIES",
        "pan_right",
    ),
    (
        "दो: वो अब पहले मैसेज नहीं करते, बस तुम्हारे इंतज़ार में रहते हैं।",
        "scene3.jpg",
        "2. NO FIRST",
        "TEXTS",
        "zoom_out",
    ),
    (
        "तीन: एनर्जी कभी झूठ नहीं बोलती। जो चला गया उसके पीछे मत भागो।",
        "scene4.jpg",
        "3. ENERGY NEVER",
        "LIES.",
        "zoom_in",
    ),
]


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def audio_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        text=True,
    ).strip()
    return max(0.4, float(out))


async def synth_scene_tts(work: Path) -> List[Tuple[Path, float]]:
    work.mkdir(parents=True, exist_ok=True)
    res: List[Tuple[Path, float]] = []
    for i, (text, *_rest) in enumerate(SCENES, start=1):
        mp3 = work / f"s{i:02d}.mp3"
        if not mp3.exists() or mp3.stat().st_size == 0:
            last_err = None
            for attempt in range(3):
                try:
                    await edge_tts.Communicate(text=text, voice=VOICE, rate=RATE).save(str(mp3))
                    if mp3.exists() and mp3.stat().st_size > 0:
                        last_err = None
                        break
                except Exception as exc:
                    last_err = exc
                    await asyncio.sleep(0.8 * (attempt + 1))
            if last_err is not None or not mp3.exists() or mp3.stat().st_size == 0:
                from gtts import gTTS
                gTTS(text=text, lang="hi", slow=False).save(str(mp3))
        res.append((mp3, audio_duration(mp3)))
    return res


def synth_cinematic_pulse(wav_path: Path, duration: float) -> None:
    """Tension dark sub-bass heartbeat + soft shimmer (clean under Hindi voiceover)."""
    n = int((duration + 0.3) * SR)
    t = np.linspace(0, n / SR, n, endpoint=False, dtype=np.float32)
    f1, f2, f3 = 73.42, 110.0, 146.83  # D minor deep cinematic bed
    pad = (0.45 * np.sin(2 * np.pi * f1 * t) + 0.25 * np.sin(2 * np.pi * f2 * t) + 0.18 * np.sin(2 * np.pi * f3 * t))
    beat = np.exp(-np.mod(t, 0.50) * 14.0) * np.sin(2 * np.pi * 55.0 * t) * 0.70
    sig = pad * 0.42 + beat * 0.48
    fade = np.minimum(1.0, t / 0.2) * np.minimum(1.0, (n / SR - t) / 0.35)
    pcm = (np.clip(sig * fade * 0.38, -0.95, 0.95) * 32767.0).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def mix_audio(scene_audio: List[Tuple[Path, float]], work: Path) -> Tuple[Path, float]:
    gap = 0.08  # snappy fast jump-cuts!
    sil = work / "sil.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", str(gap), "-c:a", "libmp3lame", "-q:a", "6", str(sil)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    concat = work / "concat.txt"
    lines: List[str] = []
    for i, (mp3, _) in enumerate(scene_audio):
        lines.append(f"file '{mp3}'")
        if i < len(scene_audio) - 1:
            lines.append(f"file '{sil}'")
    concat.write_text("\n".join(lines) + "\n", encoding="utf-8")
    vo = work / "vo.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-ar", str(SR), "-ac", "1", str(vo)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    total = sum(d for _, d in scene_audio) + gap * (len(scene_audio) - 1) + 0.15
    music = work / "music.wav"
    synth_cinematic_pulse(music, total)
    mixed = work / "mixed.m4a"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(vo), "-i", str(music),
            "-filter_complex",
            "[0:a]volume=1.22,acompressor=threshold=-16dB:ratio=3.5:attack=4:release=50[vo];"
            "[1:a]volume=0.18[bg];"
            "[vo][bg]amix=inputs=2:duration=first:dropout_transition=1,alimiter=limit=0.95[out]",
            "-map", "[out]", "-c:a", "aac", "-b:a", "160k", "-ar", str(SR), str(mixed),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return mixed, audio_duration(mixed)


def load_oversized(path: Path) -> Image.Image:
    tw, th = int(W * 1.18), int(H * 1.18)
    img = Image.open(path).convert("RGB")
    s = max(tw / img.width, th / img.height)
    img = img.resize((int(img.width * s) + 2, int(img.height * s) + 2), Image.LANCZOS)
    lx, ly = (img.width - tw) // 2, (img.height - th) // 2
    return img.crop((lx, ly, lx + tw, ly + th))


def ken_burns(big: Image.Image, p: float, motion: str) -> Image.Image:
    bw, bh = big.size
    if motion == "zoom_in":
        z = 0.14 * p
        cw, ch = int(W * (1.14 - z)), int(H * (1.14 - z))
        return big.crop(((bw - cw) // 2, (bh - ch) // 2, (bw + cw) // 2, (bh + ch) // 2)).resize((W, H), Image.BILINEAR)
    if motion == "zoom_out":
        z = 0.14 * (1.0 - p)
        cw, ch = int(W * (1.14 - z)), int(H * (1.14 - z))
        return big.crop(((bw - cw) // 2, (bh - ch) // 2, (bw + cw) // 2, (bh + ch) // 2)).resize((W, H), Image.BILINEAR)
    dx = bw - W
    x = int(dx * p) if motion == "pan_right" else int(dx * (1.0 - p))
    y = (bh - H) // 2
    return big.crop((x, y, x + W, y + H))


def make_clean_overlay(line1: str, line2: str, accent_rgb: Tuple[int, int, int]) -> Image.Image:
    """Minimal viral single-focus eye-level typography — zero cluttered boxes!"""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Subtle center readability band
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    for y in range(620, 1280):
        dist = abs(y - 950) / 330.0
        a = int(115 * max(0.0, 1.0 - dist ** 1.7))
        bd.line([(0, y), (W, y)], fill=(4, 6, 12, a))
    ov = Image.alpha_composite(ov, band)
    d = ImageDraw.Draw(ov)

    f1 = load_font(FONT_BLACK, 88)
    f2 = load_font(FONT_BLACK, 104)
    fwm = load_font(FONT_BOLD, 28)

    # Line 1 (pure white, strong shadow)
    for ox, oy in ((0, 7), (4, 5), (-4, 5)):
        d.text((W // 2 + ox, 885 + oy), line1, font=f1, fill=(0, 0, 0, 215), anchor="mm")
    d.text((W // 2, 885), line1, font=f1, fill=(255, 255, 255, 255), anchor="mm")

    # Line 2 (bold accent punchline)
    for ox, oy in ((0, 8), (5, 6), (-5, 6)):
        d.text((W // 2 + ox, 1005 + oy), line2, font=f2, fill=(0, 0, 0, 225), anchor="mm")
    d.text((W // 2, 1005), line2, font=f2, fill=(*accent_rgb, 255), anchor="mm")

    d.text((W // 2, 1790), "@mentalistt.___", font=fwm, fill=(255, 255, 255, 175), anchor="mm")
    return ov


def make_story_card(scene1: Path, out_story: Path) -> None:
    bg = load_oversized(scene1)
    img = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width + W) // 2, (bg.height + H) // 2)).convert("RGBA")
    shade = Image.new("RGBA", (W, H), (5, 8, 16, 145))
    img = Image.alpha_composite(img, shade)
    d = ImageDraw.Draw(img)

    f_pill = load_font(FONT_BOLD, 34)
    f_big = load_font(FONT_BLACK, 86)
    f_sub = load_font(FONT_BOLD, 42)

    d.rounded_rectangle([320, 620, 760, 694], radius=37, fill=(255, 183, 3, 245))
    d.text((W // 2, 657), "NEW REEL LIVE", font=f_pill, fill=(10, 12, 18, 255), anchor="mm")

    d.text((W // 2, 850), "3 SIGNS TUM", font=f_big, fill=(255, 255, 255, 255), anchor="mm")
    d.text((W // 2, 955), "REPLACE", font=f_big, fill=(255, 183, 3, 255), anchor="mm")
    d.text((W // 2, 1060), "HO CHUKE HO", font=f_big, fill=(255, 255, 255, 255), anchor="mm")

    d.text((W // 2, 1250), "1 = Notice kiya  •  2 = Never", font=f_sub, fill=(142, 202, 230, 255), anchor="mm")
    d.text((W // 2, 1340), "Reply karke batao!", font=f_sub, fill=(255, 255, 255, 220), anchor="mm")
    d.text((W // 2, 1760), "@mentalistt.___", font=f_pill, fill=(255, 255, 255, 195), anchor="mm")
    img.convert("RGB").save(out_story, quality=93)


def main() -> int:
    work = BUILD_DIR / REEL_ID
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    scene_audio = asyncio.run(synth_scene_tts(work))
    mixed, total_dur = mix_audio(scene_audio, work)
    print(f"[{REEL_ID}] Total tight duration: {total_dur:.2f}s (4 distinct scenes!)")

    bgs = [load_oversized(SCENES_DIR / s[1]) for s in SCENES]
    accents = [(76, 201, 240), (255, 107, 107), (255, 183, 3), (255, 209, 102)]
    overlays = [make_clean_overlay(s[2], s[3], accents[i]) for i, s in enumerate(SCENES)]

    spans: List[Tuple[float, float, int]] = []
    cur = 0.0
    for i, (_, d) in enumerate(scene_audio):
        end = cur + d + (0.08 if i < len(scene_audio) - 1 else 0.15)
        spans.append((cur, end, i))
        cur = end

    out_mp4 = OUT_DIR / f"{REEL_ID}.mp4"
    out_cover = OUT_DIR / f"{REEL_ID}_cover.png"
    out_story = OUT_DIR / f"{REEL_ID}_story.png"

    total_frames = int(round(total_dur * FPS))
    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
        "-i", str(mixed),
        "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "144k", "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    cover_saved = False
    for fidx in range(total_frames):
        t = fidx / FPS
        si, s_start, s_end = spans[-1][2], spans[-1][0], spans[-1][1]
        for s, e, idx in spans:
            if s <= t <= e:
                si, s_start, s_end = idx, s, e
                break
        p = max(0.0, min(1.0, (t - s_start) / max(0.01, s_end - s_start)))
        frame = ken_burns(bgs[si], p, SCENES[si][4]).convert("RGBA")

        # Subtle bright flash pulse on first 3 frames of each cut (scroll-stopping energy!)
        local_f = int((t - s_start) * FPS)
        if si > 0 and local_f < 3:
            flash = Image.new("RGBA", (W, H), (255, 255, 255, 42 - local_f * 14))
            frame = Image.alpha_composite(frame, flash)

        frame = Image.alpha_composite(frame, overlays[si])
        pd = ImageDraw.Draw(frame, "RGBA")
        bar_w = int((W - 100) * (fidx / max(1, total_frames - 1)))
        pd.rounded_rectangle([50, 56, W - 50, 66], radius=5, fill=(255, 255, 255, 65))
        if bar_w > 8:
            pd.rounded_rectangle([50, 56, 50 + bar_w, 66], radius=5, fill=(*accents[si], 255))

        rgb = frame.convert("RGB")
        if not cover_saved and fidx == 6:
            rgb.save(out_cover, quality=94)
            cover_saved = True
        proc.stdin.write(rgb.tobytes())

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed:\n{err[-800:]}")

    make_story_card(SCENES_DIR / "scene1.jpg", out_story)
    print(json.dumps({
        "mp4": str(out_mp4),
        "cover": str(out_cover),
        "story": str(out_story),
        "duration_s": round(total_dur, 2),
        "size_mb": round(out_mp4.stat().st_size / 1e6, 2),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
