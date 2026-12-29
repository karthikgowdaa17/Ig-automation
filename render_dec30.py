#!/usr/bin/env python3
"""Render Dec 30 flagship batch of 5 AI-illustrated Hindi Mentalism/Psychology Reels for @mentalistt.___."""

from __future__ import annotations

import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

import generate_hindi_reels as g

DEC30_REELS = [
    {
        "id": "hi_dec30_01_spot_liar",
        "scheduled_slot_ist": "09:00",
        "voice": "hi-IN-MadhurNeural",
        "voice_rate": "+7%",
        "music_key_hz": 98.0,
        "theme": {"bg": "#0A0E17", "accent": "#FFB703", "accent2": "#4CC9F0"},
        "top_kicker": "LIE DETECTION • PSYCHOLOGY",
        "top_headline": "JHOOTH PAKADNE KE 3 SIGNS!",
        "cover_line1": "SPOT ANY",
        "cover_line2": "LIAR",
        "cover_badge": "3 DARK PSYCHOLOGY SIGNS",
        "image_file": "art_dec30_01_liar.png",
        "caption": "Koi aapse jhooth bol raha hai? Chehra nahi, ye 3 hidden signs dekho! 🕵️‍♂️\n\n1. Gale ya gardan ko bar-bar chhoona (stress calming reflex)\n2. Sawal ka jawab dene se pehle wahi sawal repeat karna (time khareedna)\n3. Extra unnecessary details dena bina poochhe!\n\nSave karo — next time koi bhi jhooth pakad loge! 👇",
        "hashtags": "#DarkPsychologyHindi,#LieDetectionHindi,#BodyLanguageHindi,#MentalismHindi,#HindiReels",
        "story_text": "Kaunsa sign aapne sabse zyada notice kiya hai — 1, 2 ya 3?"
    },
    {
        "id": "hi_dec30_02_name_charisma",
        "scheduled_slot_ist": "12:00",
        "voice": "hi-IN-SwaraNeural",
        "voice_rate": "+6%",
        "music_key_hz": 110.0,
        "theme": {"bg": "#081617", "accent": "#2EC4B6", "accent2": "#FFD166"},
        "top_kicker": "CHARISMA SECRET • MIND",
        "top_headline": "KISI KA FAVORITE BANEIN!",
        "cover_line1": "INSTANT",
        "cover_line2": "CHARISMA",
        "cover_badge": "THE NAME TRICK • HINDI",
        "image_file": "art_dec30_02_name.png",
        "caption": "Insaan ke dimag ko poori duniya mein sabse pyari aawaaz kya lagti hai? Uska apna NAAM! ✨\n\nPehli mulaqat mein:\n• Naam sunte hi turant smile ke saath ek baar repeat karo\n• Bye bolte waqt phir naam lo — trust aur likability 2x ho jaati hai!\n\nSave karo aur kal try karna! 👇",
        "hashtags": "#CharismaHindi,#PsychologyHindi,#SocialSkillsHindi,#MentalismHindi,#HindiReels",
        "story_text": "Kya aapko bhi kisi ke naam yaad rakhne mein mushkil hoti hai?"
    },
    {
        "id": "hi_dec30_03_calm_voice",
        "scheduled_slot_ist": "15:00",
        "voice": "hi-IN-MadhurNeural",
        "voice_rate": "+6%",
        "music_key_hz": 92.5,
        "theme": {"bg": "#110B14", "accent": "#F4A261", "accent2": "#E63946"},
        "top_kicker": "POWER MOVE • STOIC",
        "top_headline": "BEHES JEETNE KI CALM TRICK!",
        "cover_line1": "WIN EVERY",
        "cover_line2": "ARGUMENT",
        "cover_badge": "LOWER VOICE PSYCHOLOGY",
        "image_file": "art_dec30_03_voice.png",
        "caption": "Argument mein jo chillata hai, wo subconsciously HAAR jaata hai! 🤫🔥\n\nAgli baar jab koi tez bole, aap apni aawaaz 20% dheemi aur neechi kar do. Logon ko sunne ke liye jhukna padta hai — aur power aapke haath mein aa jaati hai!\n\nAgree karte ho? Comment mein 'CALM' likho! 👇",
        "hashtags": "#DarkPsychologyHindi,#StoicHindi,#RespectTipsHindi,#MentalismHindi,#HindiReels",
        "story_text": "Chillana vs calm tone — kaun jeetta hai?"
    },
    {
        "id": "hi_dec30_04_curiosity_gap",
        "scheduled_slot_ist": "18:00",
        "voice": "hi-IN-MadhurNeural",
        "voice_rate": "+7%",
        "music_key_hz": 103.83,
        "theme": {"bg": "#0C0F24", "accent": "#FFD166", "accent2": "#4CC9F0"},
        "top_kicker": "MIND CONTROL • ATTRACTION",
        "top_headline": "KISI KO SOCHNE PE MAJBOOR KARO!",
        "cover_line1": "MAGNETIC",
        "cover_line2": "MYSTERY",
        "cover_badge": "INFORMATION GAP TRICK",
        "image_file": "art_dec30_04_curiosity.png",
        "caption": "Ek baar mein apni poori kitab khol ke mat rakh do — thoda mystery chhodo! 🚪✨\n\nIse kehte hain Information Gap Theory: insaan ka dimag sirf usi cheez ke baare mein baar-baar sochta hai jo adhoori ho.\n\nHar baat 100% explain karne ke bajaye 10% curiosity chhod do — log khud aapse dobara baat karenge!",
        "hashtags": "#DarkPsychologyHindi,#AttractionPsychology,#MindTricksHindi,#MentalismHindi,#HindiReels",
        "story_text": "Mystery zyada attract karta hai ya openness? Reply karo!"
    },
    {
        "id": "hi_dec30_05_secret_crush",
        "scheduled_slot_ist": "21:00",
        "voice": "hi-IN-SwaraNeural",
        "voice_rate": "+5%",
        "music_key_hz": 123.47,
        "theme": {"bg": "#150D24", "bg2": "#0A0E1A", "accent": "#FF70A6", "accent2": "#FFD166"},
        "top_kicker": "MIND READING • CRUSH",
        "top_headline": "KOI SECRETLY PASAND KARTA HAI?",
        "cover_line1": "SECRET",
        "cover_line2": "ATTRACTION",
        "cover_badge": "3 SUBTLE SIGNS • HINDI",
        "image_file": "art_dec30_05_likes_you.png",
        "caption": "Kaise pata chale koi aapko secretly pasand karta hai? Ye 3 subconscious signs notice karo! 👀💗\n\n1. Aapke bina bolne pe bhi aankh milte hi smile aa jaana\n2. Chhoti-chhoti baatein yaad rakhna jo aap khud bhool gaye the\n3. Bheed mein bhi unke pair aur shoulders aapki taraf mudna!\n\nUs dost ko bhejo jo hamesha overthink karta hai! ❤️",
        "hashtags": "#MindReadingHindi,#AttractionPsychology,#BodyLanguageHindi,#MentalismHindi,#HindiReels",
        "story_text": "Teeno mein se kaunsa sign sabse strong hota hai? 1, 2 ya 3?"
    }
]

g.REEL_BEATS.update({
    "hi_dec30_01_spot_liar": [
        ("कोई आपसे झूठ बोल रहा है या सच? ये तीन छुपी हुई निशानियाँ आज सीख लो।", "LIE DETECTION", "3 HIDDEN SIGNS", "Jhooth pakadne ke 3 instant signs!", "zoom_in"),
        ("पहला: बोलते वक्त बार-बार गर्दन या गले को छूना — ये स्ट्रेस शांत करने का रिफ्लेक्स है।", "SIGN #1", "NECK TOUCHING", "1. Garden ya gala chhoona (stress reflex).", "pan_right"),
        ("दूसरा: सवाल का जवाब देने से पहले वही सवाल दोहराना, ताकि दिमाग झूठी कहानी गढ़ सके।", "SIGN #2", "REPEATS QUESTION", "2. Time lene ke liye sawal repeat karna!", "pan_left"),
        ("तीसरा: बिना पूछे ज़रूरत से ज़्यादा डिटेल देना। सेव करो और ऐसे ही मेंटलिज़्म सीक्रेट्स के लिए फॉलो करो।", "SIGN #3", "OVER-EXPLAINING", "3. Bina poochhe extra details dena — Save karo!", "zoom_out"),
    ],
    "hi_dec30_02_name_charisma": [
        ("इंसान को पूरी दुनिया में सबसे प्यारी आवाज़ कौन सी लगती है? उसका अपना नाम।", "CHARISMA TRUTH", "SWEETEST SOUND", "Insaan ko sabse pyari cheez: apna NAAM!", "zoom_in"),
        ("पहली मुलाकात में ज़्यादातर लोग पाँच सेकंड में नाम भूल जाते हैं।", "COMMON ERROR", "5-SEC FORGET", "90% log 5 second mein naam bhool jaate hain.", "pan_right"),
        ("अगली बार नाम सुनते ही मुस्कुराकर एक बार दोहराओ, और बाय बोलते वक्त फिर नाम लो।", "NAME TRICK", "REPEAT TWICE", "Start mein 1 baar + bye pe 1 baar naam lo!", "zoom_out"),
        ("भरोसा और आकर्षण दोनों दोगुना हो जाएंगे। सेव करो और कल ट्राय करो।", "2X LIKABILITY", "TRY TOMORROW", "Save karo aur kal try karke dekho!", "zoom_in"),
    ],
    "hi_dec30_03_calm_voice": [
        ("बहस में जो इंसान चिल्लाता है, वो सच में उसी पल हार जाता है।", "POWER TRUTH", "SHOUTING = LOSS", "Argument mein chillana matlab haar jaana!", "zoom_in"),
        ("साइकोलॉजी कहती है: गुस्से का मुकाबला गुस्से से मत करो, धीमी और शांत आवाज़ से करो।", "STOIC HACK", "DROP YOUR VOLUME", "Chillane ke bajaye aawaaz 20% slow & low karo.", "pan_left"),
        ("जब तुम धीरे और गहरी आवाज़ में बोलते हो, तो सबको सुनने के लिए झुकना पड़ता है।", "PSYCHOLOGY", "COMMAND ROOM", "Logon ko sunne ke liye jhukna padta hai!", "pan_right"),
        ("पावर हमेशा शांत इंसान के पास रहती है। कमेंट में काम लिखो और फॉलो करो।", "MENTALISTT", "STAY CALM", "Power = Calm voice. Save & Follow karo!", "zoom_out"),
    ],
    "hi_dec30_04_curiosity_gap": [
        ("जो लोग अपनी पूरी कहानी पहली ही मुलाकात में सुना देते हैं, लोग उनसे जल्दी बोर हो जाते हैं।", "MYSTERY RULE", "STOP OVERSHARING", "Pehli hi baat mein sab kuch mat batao!", "zoom_in"),
        ("साइकोलॉजी में इसे इंफॉर्मेशन गैप कहते हैं। दिमाग अधूरी बात के बारे में बार-बार सोचता है।", "REAL SCIENCE", "INFO GAP THEORY", "Brain adhoori cheez pe baar-baar sochta hai!", "pan_right"),
        ("पूरी कहानी बताने के बजाय दस परसेंट मिस्ट्री छोड़ दो — लोग खुद आगे बढ़कर बात करेंगे।", "10% RULE", "LEAVE MYSTERY", "10% curiosity chhodo — attraction badhega!", "zoom_out"),
        ("ये रील सेव करो और ऐसी ही स्मार्ट साइकोलॉजी के लिए फॉलो करो।", "MENTALISTT", "SAVE & APPLY", "Save karo aur follow karo!", "zoom_in"),
    ],
    "hi_dec30_05_secret_crush": [
        ("कैसे पता चले कि कोई इंसान आपको चुपचाप पसंद करता है?", "MIND READING", "SECRET CRUSH?", "Koi aapko secretly pasand karta hai?", "zoom_in"),
        ("पहला: नज़र मिलते ही बिना किसी वजह हल्की मुस्कान आ जाना।", "SIGN #1", "EYE + SMILE", "1. Aankh milte hi instant smile aa jaana.", "pan_right"),
        ("दूसरा: आपकी छोटी-छोटी बातें याद रखना जो शायद आप खुद भी भूल गए हो।", "SIGN #2", "SMALL DETAILS", "2. Aapki chhoti baatein yaad rakhna!", "pan_left"),
        ("तीसरा: भीड़ में भी उनके पैर और कंधे आपकी तरफ मुड़े रहना। उस दोस्त को भेजो जिसे इसकी ज़रूरत है।", "SIGN #3", "FEET & SHOULDERS", "3. Pair aur kandhe aapki taraf mudna!", "zoom_out"),
    ],
})


def main() -> int:
    rendered = []
    for reel in DEC30_REELS:
        mp4, cov, dur = g.render_reel(reel)
        rendered.append({"id": reel["id"], "mp4": str(mp4), "cover": str(cov), "duration_s": round(dur, 2)})
    print(json.dumps({"rendered_dec30": rendered}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
