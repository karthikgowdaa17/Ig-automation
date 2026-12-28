#!/usr/bin/env python3
"""Render Dec 29 batch of 5 AI-illustrated Hindi Reels across top viral Indian niches."""

from __future__ import annotations

import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

import generate_hindi_reels as g

DEC29_REELS = [
    {
        "id": "hi_dec29_01_silence_power",
        "scheduled_slot_ist": "09:00",
        "voice": "hi-IN-MadhurNeural",
        "voice_rate": "+7%",
        "music_key_hz": 103.83,
        "theme": {"bg": "#0B0F1A", "accent": "#FFB703", "accent2": "#4CC9F0"},
        "top_kicker": "DARK PSYCHOLOGY • RESPECT",
        "top_headline": "CHUP REHNE KI POWER!",
        "cover_line1": "POWER OF",
        "cover_line2": "SILENCE",
        "cover_badge": "3-SEC RESPECT RULE",
        "image_file": "art_dec29_01_silence.png",
        "caption": "Kya aapko lagta hai zyada bolne se log sunte hain? Bilkul ulta hota hai! 🤫\n\nAgli baar jab koi rude baat bole ya debate ho, turant jawab mat do. Bas 3 second shant raho aur eye contact rakho — saamne wala khud ghabra jaata hai!\n\nSave karo aur kal try karna! 👇",
        "hashtags": "#DarkPsychologyHindi,#RespectTipsHindi,#ConfidenceHindi,#MentalismHindi,#HindiReels",
        "story_text": "3-Second Silence Rule try kiya hai kabhi? Reply karke batao!"
    },
    {
        "id": "hi_dec29_02_emi_trap",
        "scheduled_slot_ist": "12:00",
        "voice": "hi-IN-MadhurNeural",
        "voice_rate": "+7%",
        "music_key_hz": 98.0,
        "theme": {"bg": "#071813", "accent": "#FF595E", "accent2": "#52B788"},
        "top_kicker": "FINANCE TRUTH • INDIA",
        "top_headline": "NO-COST EMI KA ASLI SACH!",
        "cover_line1": "NO-COST",
        "cover_line2": "EMI TRAP",
        "cover_badge": "MIDDLE CLASS ALERT",
        "image_file": "art_dec29_02_emi.png",
        "caption": "No-Cost EMI free nahi hoti! 💳⚠️\n\n1. Bank processing fee + 18% GST chupke se kat jaata hai\n2. Card limit block ho jaati hai\n3. Mehengi cheezein 'sasti' lagne lagti hain aur aap over-spend kar dete ho!\n\nSave karo aur us dost ko bhejo jo har phone EMI pe leta hai! Educational info only.",
        "hashtags": "#FinanceHindi,#EMITrap,#MiddleClassIndia,#MoneyTipsIndia,#HindiReels",
        "story_text": "Phone ya gadgets EMI pe lena sahi hai ya galat? Reply karo!"
    },
    {
        "id": "hi_dec29_03_feynman_study",
        "scheduled_slot_ist": "15:00",
        "voice": "hi-IN-SwaraNeural",
        "voice_rate": "+6%",
        "music_key_hz": 123.47,
        "theme": {"bg": "#0B132B", "accent": "#38BDF8", "accent2": "#FFD166"},
        "top_kicker": "STUDY HACK • TOPPERS",
        "top_headline": "1 GHANTE MEIN POORA CHAPTER!",
        "cover_line1": "STUDY 3X",
        "cover_line2": "FASTER",
        "cover_badge": "FEYNMAN TECHNIQUE",
        "image_file": "art_dec29_03_feynman.png",
        "caption": "Ratta maar ke bhool jaate ho? Nobel Prize winner ka Feynman Trick try karo! 📚🧠\n\n1. Topic ko simple bhasha mein 10 saal ke bachche ko samjhao\n2. Jahan atak jao, wahi aapka weak point hai\n3. Sirf us part ko dobara padho — hamesha yaad rahega!\n\nSave karo aur exam se pehle zaroor use karna!",
        "hashtags": "#StudyTipsHindi,#FeynmanTechnique,#ExamTipsIndia,#ProductivityHindi,#HindiReels",
        "story_text": "Exam time ke liye best study trick — save kiya?"
    },
    {
        "id": "hi_dec29_04_phone_dopamine",
        "scheduled_slot_ist": "18:00",
        "voice": "hi-IN-MadhurNeural",
        "voice_rate": "+7%",
        "music_key_hz": 110.0,
        "theme": {"bg": "#0F0A1F", "accent": "#F72585", "accent2": "#4CC9F0"},
        "top_kicker": "BRAIN & FOCUS • TECH",
        "top_headline": "10 MIN SCROLL = FOCUS KHATAM?",
        "cover_line1": "DOPAMINE",
        "cover_line2": "TRAP",
        "cover_badge": "FOCUS RESET • HINDI",
        "image_file": "art_dec29_04_dopamine.png",
        "caption": "Socha tha sirf 5 minute phone dekhunga… aur 1 ghanta gayab ho gaya? 📱⚡\n\nHar swipe pe brain ko sasta dopamine milta hai — iske baad books, coding ya kaam bilkul boring lagta hai! Subah uthte hi pehle 30 minute phone door rakho aur focus wapas pao.\n\nComment mein 'FOCUS' likho agar kal se try karoge!",
        "hashtags": "#DopamineDetoxHindi,#FocusHacks,#PsychologyHindi,#TechTipsHindi,#HindiReels",
        "story_text": "Aapka daily screen time kitne ghante hai? Sach batao!"
    },
    {
        "id": "hi_dec29_05_real_friends",
        "scheduled_slot_ist": "21:00",
        "voice": "hi-IN-SwaraNeural",
        "voice_rate": "+5%",
        "music_key_hz": 92.5,
        "theme": {"bg": "#0E1424", "accent": "#FFD166", "accent2": "#8ECAE6"},
        "top_kicker": "HUMAN BEHAVIOR • LIFE",
        "top_headline": "ASLI vs FAKE DOST TEST!",
        "cover_line1": "REAL vs",
        "cover_line2": "FAKE",
        "cover_badge": "1-SECOND FRIEND TEST",
        "image_file": "art_dec29_05_friends.png",
        "caption": "Koi mushkil waqt mein kaam aaye ya nahi — usse bhi bada test hai apni GOOD NEWS share karke dekho! 💛\n\nFake dost jaldi topic badal deta hai ya jealousy dikhata hai. Asli dost aapki chhoti si win pe bhi khul ke khush hota hai.\n\nApne real dost ko tag karo ya use bhejo! ❤️",
        "hashtags": "#FriendshipHindi,#PsychologyHindi,#LifeLessonsHindi,#HumanBehaviorHindi,#HindiReels",
        "story_text": "Good news pe sabse pehle kaun khush hota hai? Unhe tag karo!"
    }
]

g.REEL_BEATS.update({
    "hi_dec29_01_silence_power": [
        ("क्या आपको लगता है ज़्यादा बोलने से लोग आपकी इज़्ज़त करते हैं? बिल्कुल उल्टा होता है।", "RESPECT SECRET", "LESS TALK = POWER", "Zyada bolne se respect nahi badhti!", "zoom_in"),
        ("कम बोलने वाले और शांत रहने वाले लोगों की बात हर कोई ध्यान से सुनता है।", "PSYCHOLOGY", "QUIET AUTHORITY", "Shant insaan ki baat sab dhyan se sunte hain.", "pan_right"),
        ("अगली बार जब कोई बहस करे या ताना मारे, तो तुरंत जवाब मत दो। बस तीन सेकंड चुप रहकर आँखों में देखो।", "3-SEC RULE", "PAUSE 3 SECONDS", "Turant jawab mat do — 3 sec chup raho!", "zoom_out"),
        ("सामने वाला खुद असहज हो जाएगा। ये ट्रिक सेव करो और ऐसे ही हिंदी माइंड ट्रिक्स के लिए फॉलो करो।", "TRY TODAY", "SAVE & COMMAND", "Save karo aur kal try karna!", "zoom_in"),
    ],
    "hi_dec29_02_emi_trap": [
        ("नो कॉस्ट ईएमआई देखकर खुश मत हो जाना — ये बिल्कुल फ्री नहीं होती।", "MONEY WARNING", "NOT FREE!", "No-Cost EMI free bilkul nahi hoti!", "zoom_in"),
        ("बैंक चुपके से प्रोसेसिंग फीस और अठारह परसेंट जीएसटी काट लेता है, और आपकी कार्ड लिमिट ब्लॉक हो जाती है।", "HIDDEN COST", "FEE + 18% GST", "Processing fee + 18% GST chupke se kat jaata hai!", "pan_left"),
        ("सबसे बड़ा नुकसान: महंगी चीज़ें सस्ती लगने लगती हैं और आप बिना ज़रूरत खर्च कर देते हो।", "REAL TRAP", "OVERSPENDING", "Mehengi cheez sasti lagti hai = over-spending!", "pan_right"),
        ("रील सेव करो और उस दोस्त को भेजो जो हर चीज़ ईएमआई पर लेता है।", "STAY SMART", "SAVE & SHARE", "Save karo aur EMI-lover dost ko bhejo!", "zoom_out"),
    ],
    "hi_dec29_03_feynman_study": [
        ("पूरा चैप्टर तीन बार पढ़ने के बाद भी भूल जाते हो? नोबेल प्राइज़ विनर का ये ट्रिक आज़माओ।", "STUDY HACK", "FEYNMAN TRICK", "Ratta chhodo — ye Nobel winner trick try karo!", "zoom_in"),
        ("इसे कहते हैं फेनमैन तकनीक। जो भी पढ़ो, उसे बिल्कुल आसान भाषा में एक बच्चे को समझाने की कोशिश करो।", "STEP 1", "EXPLAIN SIMPLE", "Topic ko 10 saal ke bachche jaise samjhao.", "pan_right"),
        ("जहाँ भी तुम अटको या भूलो, समझ जाओ वही तुम्हारा कमज़ोर पॉइंट है। सिर्फ उसे दोबारा पढ़ो।", "STEP 2", "FIX THE GAPS", "Jahan atak jao, bas wahi part dobara padho!", "zoom_out"),
        ("मेमोरी तीन गुना तेज़ होगी। अभी सेव करो और एग्ज़ाम में ज़रूर यूज़ करना।", "EXAM WIN", "SAVE & MASTER", "3x faster yaad — Save karo!", "zoom_in"),
    ],
    "hi_dec29_04_phone_dopamine": [
        ("सोचा था सिर्फ पाँच मिनट रील्स देखूंगा, और अचानक एक घंटा गायब हो गया?", "BRAIN TRAP", "5 MIN -> 1 HR", "Socha 5 min… aur 1 ghanta gayab?", "zoom_in"),
        ("हर स्वाइप आपके दिमाग को सस्ता डोपामिन देता है।", "SCIENCE", "CHEAP DOPAMINE", "Har swipe brain ko sasta dopamine deta hai.", "pan_right"),
        ("इसी वजह से इसके बाद पढ़ाई, काम या कोई भी ज़रूरी चीज़ बिल्कुल बोरिंग लगने लगती है।", "THE DAMAGE", "FOCUS DRAINED", "Iske baad books aur kaam boring lagne lagta hai!", "pan_left"),
        ("सुबह उठते ही पहले तीस मिनट फोन दूर रखो और अपना फोकस वापस पाओ। सेव करो और फॉलो करो।", "EASY RESET", "30 MIN NO PHONE", "Subah 30 min phone door rakho — Save karo!", "zoom_out"),
    ],
    "hi_dec29_05_real_friends": [
        ("असली दोस्त और फेक दोस्त पहचानने का सबसे आसान टेस्ट बुरा वक्त नहीं है।", "TRUTH BOMB", "REAL vs FAKE", "Asli dost pehchanne ka 1 simple test!", "zoom_in"),
        ("असली टेस्ट तब होता है जब आप उन्हें अपनी कोई बड़ी खुशखबरी या कामयाबी सुनाते हो।", "THE TEST", "SHARE GOOD NEWS", "Apni GOOD NEWS share karke unka reaction dekho!", "pan_right"),
        ("फेक दोस्त तुरंत टॉपिक बदल देता है या जलन दिखाता है। असली दोस्त आपकी छोटी जीत पर भी दिल से खुश होता है।", "WATCH CLOSE", "JOY vs JEALOUSY", "Asli dost aapki chhoti win pe bhi khush hota hai.", "zoom_out"),
        ("ये रील अपने सबसे असली दोस्त को भेजो और ऐसे ही साइकोलॉजी फैक्ट्स के लिए फॉलो करो।", "TAG THEM", "SEND TO REAL ONE", "Apne real dost ko send karo!", "zoom_in"),
    ],
})


def main() -> int:
    rendered = []
    for reel in DEC29_REELS:
        mp4, cov, dur = g.render_reel(reel)
        rendered.append({"id": reel["id"], "mp4": str(mp4), "cover": str(cov), "duration_s": round(dur, 2)})
    print(json.dumps({"rendered_dec29": rendered}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
