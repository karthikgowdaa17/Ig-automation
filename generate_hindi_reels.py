#!/usr/bin/env python3
"""Render 5 unique vertical (1080x1920) Hindi Instagram Reels using AI art, edge-tts Hindi voiceover, numpy ambient music, Pillow overlays, and ffmpeg."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
import wave
from pathlib import Path
from typing import Dict, List, Tuple

import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = Path(__file__).resolve().parent
PLAN_PATH = BASE_DIR / "hindi_reels_plan.json"
ART_DIR = BASE_DIR / "media" / "art"
BUILD_DIR = BASE_DIR / "media" / "build"
OUT_DIR = BASE_DIR / "media" / "reels"

W, H = 1080, 1920
FPS = 30
SR = 44100

FONT_COND = "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf"
FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_ROUND = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"

# Beat scripts: (hindi_devanagari_tts, badge, big_stat, hinglish_subtitle, motion)
REEL_BEATS: Dict[str, List[Tuple[str, str, str, str, str]]] = {
    "hi_reel_01_spotlight": [
        (
            "क्या आपको भी लगता है कि कमरे में घुसते ही हर कोई सिर्फ आपको ही घूर रहा है?",
            "STOP & THINK",
            "SAB DEKH RAHE HAIN?",
            "Kya room mein sab sirf aapko ghoor rahe hain?",
            "zoom_in",
        ),
        (
            "साइकोलॉजी में इसे स्पॉटलाइट इफेक्ट कहते हैं। आपका दिमाग आपको सबसे बड़ा सेंटर ऑफ अट्रैक्शन समझता है।",
            "PSYCHOLOGY FACT",
            "SPOTLIGHT EFFECT",
            "Aapka dimag khud ko center maanta hai!",
            "pan_right",
        ),
        (
            "कॉर्नेल यूनिवर्सिटी के एक टेस्ट में लोगों ने अजीब टीशर्ट पहनी। उन्हें लगा पचास परसेंट लोग देखेंगे, पर सच में सिर्फ तेईस परसेंट लोगों ने नोटिस किया।",
            "CORNELL STUDY",
            "50% vs 23%",
            "Laga 50% dekhenge — sirf 23% ne notice kiya!",
            "zoom_out",
        ),
        (
            "सच ये है कि हर इंसान अपनी ही लाइफ और अपनी टेंशन में बिजी है। अगली बार बेझिझक कॉन्फिडेंस से चलो, और ऐसे ही हिंदी माइंड ट्रिक्स के लिए फॉलो करो।",
            "MENTALISTT RULE",
            "BE FEARLESS",
            "Har koi apni life mein busy hai — Follow karo!",
            "zoom_in",
        ),
    ],
    "hi_reel_02_feet_truth": [
        (
            "इंसान का चेहरा झूठ बोल सकता है, लेकिन उसके पैर कभी झूठ नहीं बोलते।",
            "DARK PSYCHOLOGY",
            "FEET DON'T LIE",
            "Chehra jhooth bolega, par pair kabhi nahi!",
            "zoom_in",
        ),
        (
            "एफबीआई बॉडी लैंग्वेज एक्सपर्ट्स बात करते वक्त चेहरे से ज़्यादा पैरों की दिशा नोटिस करते हैं।",
            "EXPERT SECRET",
            "CHECK THE FEET",
            "Experts chehra nahi, pair ki direction dekhte hain.",
            "pan_left",
        ),
        (
            "अगर दोनों पैर आपकी तरफ हैं, तो सामने वाला सच में इंटरेस्टेड है। लेकिन अगर एक पैर दरवाजे की तरफ मुड़ा है, तो वो वहां से निकलना चाहता है।",
            "2 HIDDEN SIGNALS",
            "STAY vs EXIT",
            "Exit ki taraf pair = wo jaana chahta hai!",
            "pan_right",
        ),
        (
            "इस रील को सेव कर लो और अगली बार किसी दोस्त से बात करते वक्त चुपचाप नोटिस करना।",
            "TRY IT TODAY",
            "SAVE & TEST",
            "Save karo aur agli baat mein test karna!",
            "zoom_out",
        ),
    ],
    "hi_reel_03_zeigarnik": [
        (
            "क्या कभी सोचा है कि अधूरी बात, अधूरा काम या एक्स की याद दिमाग से निकलती क्यों नहीं?",
            "BRAIN MYSTERY",
            "KYUN NAHI BHOOLTE?",
            "Adhoori baat dimag se kyun nahi nikalti?",
            "zoom_in",
        ),
        (
            "इसे कहते हैं ज़िगार्निक इफेक्ट। हमारा दिमाग पूरे हुए काम को डिलीट कर देता है, पर अधूरे काम को लूप में चलाता रहता है।",
            "REAL SCIENCE",
            "ZEIGARNIK EFFECT",
            "Brain adhoori cheezon ko loop mein chalata hai!",
            "zoom_out",
        ),
        (
            "वेब सीरीज का क्लिफहैंगर भी यही ट्रिक यूज़ करता है, ताकि आप अगला एपिसोड बिना सोचे देख लो।",
            "NETFLIX TRICK",
            "CLIFFHANGER LOOP",
            "Isi trick se aap agla episode turant dekhte ho!",
            "pan_right",
        ),
        (
            "ओवरथिंकिंग रोकनी हो तो अगला स्टेप कागज़ पर लिख दो। और ऐसी ही स्मार्ट साइकोलॉजी के लिए हमें फॉलो करो।",
            "PRO HACK",
            "WRITE IT DOWN",
            "Overthinking rokni ho toh next step likh do!",
            "zoom_in",
        ),
    ],
    "hi_reel_04_mirroring": [
        (
            "सिर्फ तीस सेकंड में किसी भी अजनबी का भरोसा कैसे जीतें?",
            "RAPPORT HACK",
            "30 SECONDS",
            "30 second mein kisi ka bharosa kaise jeetein?",
            "zoom_in",
        ),
        (
            "इसे कहते हैं मिररिंग ट्रिक। जब आप किसी से बात करें, तो दो से तीन सेकंड बाद हल्का सा उनका पोस्चर या बैठने का तरीका मैच करें।",
            "CHAMELEON TRICK",
            "SUBTLE MIRROR",
            "2–3 second baad halka posture match karo.",
            "pan_right",
        ),
        (
            "ध्यान रहे, कॉपी मत लगना, बिल्कुल नेचुरल रखना। उनका दिमाग सबकॉन्शियसली सोचेगा कि आप बिल्कुल उनके जैसे हैं।",
            "GOLDEN RULE",
            "KEEP IT NATURAL",
            "Copy mat lagna — natural rakho, trust badhega!",
            "pan_left",
        ),
        (
            "इंटरव्यू, मीटिंग या पहली मुलाकात में इसे ट्राय करो और कमेंट में बताना क्या हुआ।",
            "POWER MOVE",
            "TRY & FOLLOW",
            "Interview ya meeting mein try karo!",
            "zoom_out",
        ),
    ],
    "hi_reel_05_overthinking": [
        (
            "रात को लाइट बंद होते ही क्या आपका दिमाग भी पुरानी गलतियों और फ्यूचर की टेंशन से भर जाता है?",
            "3 AM PROBLEM",
            "OVERTHINKING?",
            "Raat ko dimag purani baaton pe atak jaata hai?",
            "zoom_in",
        ),
        (
            "अगली बार तुरंत पाँच चार तीन दो एक ब्रेन रीसेट ट्रिक यूज़ करो।",
            "INSTANT CALM",
            "5-4-3-2-1 RESET",
            "Turant try karo: 5-4-3-2-1 Brain Reset!",
            "zoom_out",
        ),
        (
            "पाँच चीज़ें देखो, चार चीज़ें छूकर महसूस करो, तीन आवाज़ें सुनो, दो खुशबू पहचानो, और एक गहरी लंबी सांस लो।",
            "GROUNDING STEP",
            "PRESENT MOMENT",
            "5 dekho • 4 chhoo • 3 suno • 2 smell • 1 saans",
            "pan_right",
        ),
        (
            "सिर्फ साठ सेकंड में आपका दिमाग शांत होने लगेगा। इसे सेव करो और उस दोस्त को भेजो जो रात भर सोचता रहता है।",
            "SLEEP BETTER",
            "SAVE & SHARE",
            "60 second mein dimag shaant — Share karo!",
            "zoom_in",
        ),
    ],
}


def hex_rgb(value: str) -> Tuple[int, int, int]:
    s = value.lstrip("#")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    words = text.split()
    lines: List[str] = []
    cur = ""
    for w in words:
        cand = (cur + " " + w).strip()
        bbox = draw.textbbox((0, 0), cand, font=font)
        if bbox[2] - bbox[0] <= max_w or not cur:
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


async def synth_beats_tts(reel_id: str, voice: str, rate: str, beats_dir: Path) -> List[Tuple[Path, float]]:
    beats_dir.mkdir(parents=True, exist_ok=True)
    out: List[Tuple[Path, float]] = []
    for idx, (narration, *_rest) in enumerate(REEL_BEATS[reel_id], start=1):
        mp3_path = beats_dir / f"beat_{idx:02d}.mp3"
        if not mp3_path.exists() or mp3_path.stat().st_size == 0:
            last_err = None
            for attempt in range(3):
                try:
                    comm = edge_tts.Communicate(text=narration, voice=voice, rate=rate)
                    await comm.save(str(mp3_path))
                    if mp3_path.exists() and mp3_path.stat().st_size > 0:
                        last_err = None
                        break
                except Exception as exc:
                    last_err = exc
                    await asyncio.sleep(1.0 * (attempt + 1))
            if last_err is not None or not mp3_path.exists() or mp3_path.stat().st_size == 0:
                from gtts import gTTS
                gTTS(text=narration, lang="hi", slow=False).save(str(mp3_path))
        dur = audio_duration(mp3_path)
        out.append((mp3_path, dur))
    return out


def synth_ambient_music(wav_path: Path, duration: float, base_hz: float) -> None:
    """Copyright-free cinematic moody pad + soft pulse tailored to duration."""
    n = int((duration + 0.5) * SR)
    t = np.linspace(0, n / SR, n, endpoint=False, dtype=np.float32)

    # Minor ambient chord: root, minor 3rd, 5th, octave
    f1, f2, f3, f4 = base_hz, base_hz * 1.1892, base_hz * 1.4983, base_hz * 2.0
    lfo = 0.72 + 0.28 * np.sin(2 * np.pi * 0.14 * t)
    pad = (
        0.38 * np.sin(2 * np.pi * f1 * t)
        + 0.24 * np.sin(2 * np.pi * f2 * t + 0.7)
        + 0.22 * np.sin(2 * np.pi * f3 * t + 1.3)
        + 0.16 * np.sin(2 * np.pi * f4 * t * 1.002)
    ) * lfo

    # Subtle rhythmic suspense pulse (every 0.6s)
    beat_phase = np.mod(t, 0.60)
    pulse = np.exp(-beat_phase * 11.0) * np.sin(2 * np.pi * (base_hz * 0.5) * t) * 0.55

    sig = pad * 0.52 + pulse * 0.42
    # Fade in & out cleanly
    fade = np.minimum(1.0, t / 0.8) * np.minimum(1.0, (n / SR - t) / 1.0)
    sig = np.clip(sig * fade * 0.35, -0.95, 0.95)
    pcm = (sig * 32767.0).astype(np.int16)

    wav_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def mix_audio(beat_files: List[Tuple[Path, float]], music_wav: Path, mixed_m4a: Path, base_hz: float = 110.0) -> float:
    total_dur = sum(d for _, d in beat_files) + 0.25 * (len(beat_files) - 1) + 0.35
    concat_txt = mixed_m4a.parent / "concat.txt"
    sil_mp3 = mixed_m4a.parent / "silence.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "0.25", "-c:a", "libmp3lame", "-q:a", "6", str(sil_mp3)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    lines: List[str] = []
    for i, (mp3, _) in enumerate(beat_files):
        lines.append(f"file '{mp3}'")
        if i < len(beat_files) - 1:
            lines.append(f"file '{sil_mp3}'")
    concat_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")

    vo_wav = mixed_m4a.parent / "vo_full.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-ar", str(SR), "-ac", "1", str(vo_wav)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    synth_ambient_music(music_wav, total_dur, base_hz=base_hz)
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(vo_wav),
            "-i", str(music_wav),
            "-filter_complex",
            "[0:a]volume=1.18,acompressor=threshold=-18dB:ratio=3:attack=5:release=60[vo];"
            "[1:a]volume=0.16[bg];"
            "[vo][bg]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[out]",
            "-map", "[out]",
            "-c:a", "aac", "-b:a", "160k", "-ar", str(SR),
            str(mixed_m4a),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return audio_duration(mixed_m4a)


def prepare_bg_canvas(art_path: Path, bg_hex: str) -> Image.Image:
    """Scale artwork to fill a slightly oversized 1080x1920-ratio canvas for smooth Ken Burns."""
    target_w, target_h = int(W * 1.18), int(H * 1.18)
    if art_path.exists():
        img = Image.open(art_path).convert("RGB")
        iw, ih = img.size
        scale = max(target_w / iw, target_h / ih)
        img = img.resize((int(iw * scale) + 2, int(ih * scale) + 2), Image.LANCZOS)
        left = (img.width - target_w) // 2
        top = (img.height - target_h) // 2
        return img.crop((left, top, left + target_w, top + target_h))
    return Image.new("RGB", (target_w, target_h), hex_rgb(bg_hex))


def make_vignette() -> Image.Image:
    """Dark top/bottom gradient overlay so typography pops crisply over any artwork."""
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = overlay.load()
    for y in range(H):
        if y < 440:
            a = int(205 * (1.0 - y / 440.0) ** 1.35)
        elif y > 1120:
            a = int(230 * ((y - 1120) / (H - 1120)) ** 1.15)
        else:
            a = 35
        for x in range(W):
            px[x, y] = (6, 8, 16, a)
    return overlay


def build_static_overlay(reel: dict, beat_info: Tuple[str, str, str, str, str]) -> Image.Image:
    """Render crisp RGBA UI layer for a single beat (cached per beat for fast rendering)."""
    _, badge, big_stat, subtitle, _ = beat_info
    accent = hex_rgb(reel["theme"]["accent"])
    accent2 = hex_rgb(reel["theme"]["accent2"])

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    f_kicker = load_font(FONT_BOLD, 28)
    f_head = load_font(FONT_COND, 76)
    f_badge = load_font(FONT_BOLD, 29)
    f_stat = load_font(FONT_BLACK, 64)
    f_sub = load_font(FONT_ROUND, 44)
    f_wm = load_font(FONT_BOLD, 26)

    # Top kicker pill
    kicker = reel["top_kicker"]
    kb = draw.textbbox((0, 0), kicker, font=f_kicker)
    kw = kb[2] - kb[0] + 54
    kx = (W - kw) // 2
    draw.rounded_rectangle([kx, 96, kx + kw, 148], radius=26, fill=(*accent, 235))
    draw.text((W // 2, 122), kicker, font=f_kicker, fill=(10, 12, 18, 255), anchor="mm")

    # Top headline
    head_lines = wrap_text(draw, reel["top_headline"], f_head, W - 110)
    hy = 186
    for ln in head_lines[:2]:
        draw.text((W // 2 + 3, hy + 4), ln, font=f_head, fill=(0, 0, 0, 200), anchor="mt")
        draw.text((W // 2, hy), ln, font=f_head, fill=(255, 255, 255, 255), anchor="mt")
        hy += 76

    # Beat badge + glowing stat card in lower-middle safe zone
    bb = draw.textbbox((0, 0), badge, font=f_badge)
    bw = bb[2] - bb[0] + 48
    bx = (W - bw) // 2
    draw.rounded_rectangle([bx, 1218, bx + bw, 1272], radius=26, fill=(12, 16, 28, 225), outline=(*accent2, 230), width=3)
    draw.text((W // 2, 1245), badge, font=f_badge, fill=(*accent2, 255), anchor="mm")

    sb = draw.textbbox((0, 0), big_stat, font=f_stat)
    sw = min(W - 80, max(540, sb[2] - sb[0] + 84))
    sx = (W - sw) // 2
    draw.rounded_rectangle([sx, 1296, sx + sw, 1418], radius=28, fill=(10, 12, 22, 210), outline=(*accent, 235), width=4)
    draw.text((W // 2, 1357), big_stat, font=f_stat, fill=(*accent, 255), anchor="mm")

    # Hinglish subtitle box
    sub_lines = wrap_text(draw, subtitle, f_sub, W - 160)
    line_h = 56
    box_h = len(sub_lines) * line_h + 44
    sy = 1468
    draw.rounded_rectangle([72, sy, W - 72, sy + box_h], radius=26, fill=(8, 10, 18, 228))
    ty = sy + 22
    for ln in sub_lines:
        draw.text((W // 2 + 2, ty + 2), ln, font=f_sub, fill=(0, 0, 0, 190), anchor="mt")
        draw.text((W // 2, ty), ln, font=f_sub, fill=(255, 255, 255, 255), anchor="mt")
        ty += line_h

    # Subtle brand handle badge
    draw.text((W // 2, 1810), "@mentalistt.___", font=f_wm, fill=(255, 255, 255, 185), anchor="mm")
    return layer


def render_cover(reel: dict, art_path: Path, out_cover: Path) -> None:
    canvas = prepare_bg_canvas(art_path, reel["theme"]["bg"])
    left = (canvas.width - W) // 2
    top = (canvas.height - H) // 2
    img = canvas.crop((left, top, left + W, top + H)).convert("RGBA")
    img = Image.alpha_composite(img, make_vignette())

    draw = ImageDraw.Draw(img)
    accent = hex_rgb(reel["theme"]["accent"])
    f_l1 = load_font(FONT_BLACK, 118)
    f_l2 = load_font(FONT_BLACK, 126)
    f_badge = load_font(FONT_BOLD, 34)
    f_wm = load_font(FONT_BOLD, 30)

    draw.text((W // 2 + 5, 765), reel["cover_line1"], font=f_l1, fill=(0, 0, 0, 220), anchor="mm")
    draw.text((W // 2, 760), reel["cover_line1"], font=f_l1, fill=(255, 255, 255, 255), anchor="mm")
    draw.text((W // 2 + 5, 905), reel["cover_line2"], font=f_l2, fill=(0, 0, 0, 220), anchor="mm")
    draw.text((W // 2, 900), reel["cover_line2"], font=f_l2, fill=(*accent, 255), anchor="mm")

    badge = reel["cover_badge"]
    bb = draw.textbbox((0, 0), badge, font=f_badge)
    bw = bb[2] - bb[0] + 64
    bx = (W - bw) // 2
    draw.rounded_rectangle([bx, 1020, bx + bw, 1094], radius=36, fill=(*accent, 245))
    draw.text((W // 2, 1057), badge, font=f_badge, fill=(10, 12, 18, 255), anchor="mm")
    draw.text((W // 2, 1740), "@mentalistt.___", font=f_wm, fill=(255, 255, 255, 200), anchor="mm")

    out_cover.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_cover, quality=94)


def ken_burns_crop(big: Image.Image, progress: float, motion: str) -> Image.Image:
    bw, bh = big.size
    dx = bw - W
    dy = bh - H
    if motion == "zoom_in":
        z = 0.14 * progress
        cw, ch = int(W * (1.14 - z)), int(H * (1.14 - z))
        x = (bw - cw) // 2
        y = (bh - ch) // 2
        return big.crop((x, y, x + cw, y + ch)).resize((W, H), Image.BILINEAR)
    if motion == "zoom_out":
        z = 0.14 * (1.0 - progress)
        cw, ch = int(W * (1.14 - z)), int(H * (1.14 - z))
        x = (bw - cw) // 2
        y = (bh - ch) // 2
        return big.crop((x, y, x + cw, y + ch)).resize((W, H), Image.BILINEAR)
    if motion == "pan_right":
        x = int(dx * progress)
        y = dy // 2
        return big.crop((x, y, x + W, y + H))
    # pan_left
    x = int(dx * (1.0 - progress))
    y = dy // 2
    return big.crop((x, y, x + W, y + H))


def render_reel(reel: dict) -> Tuple[Path, Path, float]:
    rid = reel["id"]
    work = BUILD_DIR / rid
    beats_dir = work / "beats"
    art_path = ART_DIR / reel["image_file"]
    out_mp4 = OUT_DIR / f"{rid}.mp4"
    out_cover = OUT_DIR / f"{rid}_cover.png"

    print(f"[{rid}] Generating Hindi voiceover ({reel['voice']})...")
    beat_files = asyncio.run(synth_beats_tts(rid, reel["voice"], reel["voice_rate"], beats_dir))

    mixed_m4a = work / "mixed.m4a"
    music_wav = work / "music.wav"
    total_dur = mix_audio(beat_files, music_wav, mixed_m4a, base_hz=float(reel.get("music_key_hz", 110.0)))
    print(f"[{rid}] Audio mixed: {total_dur:.2f}s")

    big_bg = prepare_bg_canvas(art_path, reel["theme"]["bg"])
    vignette = make_vignette()
    accent = hex_rgb(reel["theme"]["accent"])

    overlays = [build_static_overlay(reel, b) for b in REEL_BEATS[rid]]
    beat_spans: List[Tuple[float, float, int]] = []
    cursor = 0.0
    for i, (_, d) in enumerate(beat_files):
        end = cursor + d + (0.25 if i < len(beat_files) - 1 else 0.35)
        beat_spans.append((cursor, end, i))
        cursor = end

    total_frames = int(round(total_dur * FPS))
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{W}x{H}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-i", str(mixed_m4a),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-shortest",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    print(f"[{rid}] Rendering {total_frames} frames @ {FPS}fps...")
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    # Render every 2nd frame and duplicate for speed (15 unique -> 30fps smooth Ken Burns)
    last_bytes = b""
    for fidx in range(total_frames):
        if fidx % 2 == 0 or not last_bytes:
            t_sec = fidx / FPS
            active_i = beat_spans[-1][2]
            b_start, b_end = beat_spans[-1][0], beat_spans[-1][1]
            for s, e, bi in beat_spans:
                if s <= t_sec <= e:
                    active_i, b_start, b_end = bi, s, e
                    break
            b_prog = max(0.0, min(1.0, (t_sec - b_start) / max(0.01, b_end - b_start)))
            motion = REEL_BEATS[rid][active_i][4]

            frame = ken_burns_crop(big_bg, b_prog, motion).convert("RGBA")
            frame = Image.alpha_composite(frame, vignette)
            frame = Image.alpha_composite(frame, overlays[active_i])

            # Top progress bar
            d = ImageDraw.Draw(frame)
            bar_w = int((W - 120) * (fidx / max(1, total_frames - 1)))
            d.rounded_rectangle([60, 56, W - 60, 68], radius=6, fill=(255, 255, 255, 70))
            if bar_w > 8:
                d.rounded_rectangle([60, 56, 60 + bar_w, 68], radius=6, fill=(*accent, 255))

            last_bytes = frame.convert("RGB").tobytes()
        proc.stdin.write(last_bytes)

    proc.stdin.close()
    stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed for {rid}:\n{stderr[-1000:]}")

    render_cover(reel, art_path, out_cover)
    print(f"[{rid}] Done -> {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB)")
    return out_mp4, out_cover, total_dur


def main() -> int:
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    results = []
    for reel in plan["reels"]:
        mp4, cov, dur = render_reel(reel)
        results.append({"id": reel["id"], "mp4": str(mp4), "cover": str(cov), "duration_s": round(dur, 2)})
    print(json.dumps({"rendered": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
