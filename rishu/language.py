"""Multilingual interaction: detect the user's language/script and reply in
the same language, script and style — Tanglish and Hinglish included.

Mirrors web/language.js. Detection is deterministic and offline: Unicode
script ranges first, then romanized keyword scoring for Tanglish/Hinglish/
Spanish/French, defaulting to English.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# code -> (name, native name, BCP-47 tag, direction)
LANGUAGES: dict[str, tuple[str, str, str, str]] = {
    "tanglish": ("Tanglish", "Tanglish (Roman Tamil)", "ta-IN", "ltr"),
    "ta": ("Tamil", "தமிழ்", "ta-IN", "ltr"),
    "en": ("English", "English", "en-IN", "ltr"),
    "hi": ("Hindi", "हिन्दी", "hi-IN", "ltr"),
    "hinglish": ("Hinglish", "Hinglish (Roman Hindi)", "hi-IN", "ltr"),
    "te": ("Telugu", "తెలుగు", "te-IN", "ltr"),
    "ml": ("Malayalam", "മലയാളം", "ml-IN", "ltr"),
    "kn": ("Kannada", "ಕನ್ನಡ", "kn-IN", "ltr"),
    "bn": ("Bengali", "বাংলা", "bn-IN", "ltr"),
    "mr": ("Marathi", "मराठी", "mr-IN", "ltr"),
    "gu": ("Gujarati", "ગુજરાતી", "gu-IN", "ltr"),
    "pa": ("Punjabi", "ਪੰਜਾਬੀ", "pa-IN", "ltr"),
    "ur": ("Urdu", "اردو", "ur-IN", "rtl"),
    "es": ("Spanish", "Español", "es-ES", "ltr"),
    "fr": ("French", "Français", "fr-FR", "ltr"),
    "ar": ("Arabic", "العربية", "ar-SA", "rtl"),
}

_SCRIPTS = [
    ("ta", re.compile(r"[\u0B80-\u0BFF]")),
    ("te", re.compile(r"[\u0C00-\u0C7F]")),
    ("kn", re.compile(r"[\u0C80-\u0CFF]")),
    ("ml", re.compile(r"[\u0D00-\u0D7F]")),
    ("bn", re.compile(r"[\u0980-\u09FF]")),
    ("gu", re.compile(r"[\u0A80-\u0AFF]")),
    ("pa", re.compile(r"[\u0A00-\u0A7F]")),
    ("dev", re.compile(r"[\u0900-\u097F]")),
    ("arab", re.compile(r"[\u0600-\u06FF]")),
]
_MR = ["आहे", "मला", "उद्या", "कसे", "करा", "नाही", "माझा", "माझी", "हवे", "आठवण"]
_HI = ["है", "मुझे", "कल", "कैसे", "करो", "नहीं", "मेरा", "मेरी", "चाहिए", "याद"]
_UR = ["ہے", "مجھے", "کل", "کیسے", "نہیں", "میرا", "میری", "چاہیے", "شکریہ", "یاد", "کرو"]
_AR = ["مرحبا", "شكرا", "أريد", "غدا", "اليوم", "كيف", "من فضلك", "خطة"]
_LATIN = {
    "tanglish": ["daa", "epdi", "eppadi", "iruku", "irukku", "enna", "venum",
                 "pannu", "pannuren", "seri", "illa", "naalaikku", "nalaiku",
                 "innaiku", "inniki", "sollu", "paaru", "romba", "nalla",
                 "vanakkam", "nandri", "mudiyum", "mudiyala", "konjam",
                 "aprom", "apro", "ippo", "idhu", "adhu", "unakku", "enakku",
                 "namakku", "ketten", "paathen", "iruka", "iruken", "aagum",
                 "veikkuren", "maathuren", "pudikala", "pudichirukku"],
    "hinglish": ["kya", "nahi", "mera", "meri", "mujhe", "chahiye", "karo",
                 "karna", "bhai", "aaj", "abhi", "kaise", "kyun", "acha",
                 "accha", "theek", "bolo", "batao", "karunga", "yaar",
                 "matlab", "phir", "lekin", "kal"],
    "es": ["hola", "gracias", "quiero", "por favor", "mañana", "hoy",
           "planifica", "recuerda", "qué", "cómo", "buenos", "recuérdame"],
    "fr": ["bonjour", "merci", "je veux", "s'il vous plaît", "demain",
           "aujourd'hui", "rappelle", "planifie", "comment", "souviens"],
}

# Localized core replies: greeting / hello / thanks / fallback per language.
STRINGS: dict[str, dict[str, str]] = {
    "tanglish": {"greeting": "Vanakkam. Innaiku enna pannalaam?",
                 "hello": "Vanakkam! Sollu, innaiku enna help venum?",
                 "thanks": "Eppo venumnaalum da. Namma rendu perum serndhu mudikkalaam.",
                 "fallback": "Puriyudhu. Adha oru clear next step-aa maathalaam — task, reminder, illa memory. Edhu venum?"},
    "ta": {"greeting": "வணக்கம். இன்று என்ன செய்யலாம்?",
           "hello": "வணக்கம்! சொல்லுங்கள், இன்று என்ன உதவி வேண்டும்?",
           "thanks": "எப்போதும் உங்களுக்காக. சேர்ந்து முடிக்கலாம்.",
           "fallback": "புரிகிறது. அதை ஒரு தெளிவான அடுத்த படியாக மாற்றலாம் — பணி, நினைவூட்டல், அல்லது நினைவு. எது வேண்டும்?"},
    "en": {"greeting": "Hello. What shall we do today?",
           "hello": "Hello! What would help today — a plan, a memory, a reminder, or a goal?",
           "thanks": "Anytime. We'll get it done together.",
           "fallback": "Understood. I can turn that into a task, a reminder, or a memory — which would help most?"},
    "hi": {"greeting": "नमस्ते। आज क्या करें?",
           "hello": "नमस्ते! बताइए, आज क्या मदद चाहिए?",
           "thanks": "कभी भी। हम मिलकर पूरा करेंगे।",
           "fallback": "समझ गया। इसे एक साफ़ अगले कदम में बदल सकते हैं — काम, रिमाइंडर या याद। क्या चाहिए?"},
    "hinglish": {"greeting": "Namaste. Aaj kya karein?",
                 "hello": "Namaste! Bolo, aaj kya help chahiye?",
                 "thanks": "Kabhi bhi yaar. Hum milke kar lenge.",
                 "fallback": "Samajh gaya. Ise ek clear next step bana sakte hain — task, reminder ya memory. Kya chahiye?"},
    "te": {"greeting": "నమస్కారం. ఈరోజు ఏమి చేద్దాం?",
           "hello": "నమస్కారం! చెప్పండి, ఈరోజు ఏ సహాయం కావాలి?",
           "thanks": "ఎప్పుడైనా. కలిసి పూర్తి చేద్దాం.",
           "fallback": "అర్థమైంది. దీన్ని స్పష్టమైన తదుపరి అడుగుగా మార్చవచ్చు — పని, రిమైండర్ లేదా జ్ఞాపకం. ఏది కావాలి?"},
    "ml": {"greeting": "നമസ്കാരം. ഇന്ന് എന്ത് ചെയ്യാം?",
           "hello": "നമസ്കാരം! പറയൂ, ഇന്ന് എന്ത് സഹായം വേണം?",
           "thanks": "എപ്പോഴും. ഒരുമിച്ച് പൂർത്തിയാക്കാം.",
           "fallback": "മനസ്സിലായി. ഇതിനെ വ്യക്തമായ അടുത്ത ചുവടാക്കാം — ജോലി, റിമൈൻഡർ അല്ലെങ്കിൽ ഓർമ്മ. ഏത് വേണം?"},
    "kn": {"greeting": "ನಮಸ್ಕಾರ. ಇಂದು ಏನು ಮಾಡೋಣ?",
           "hello": "ನಮಸ್ಕಾರ! ಹೇಳಿ, ಇಂದು ಏನು ಸಹಾಯ ಬೇಕು?",
           "thanks": "ಯಾವಾಗಲೂ. ಒಟ್ಟಿಗೆ ಪೂರ್ಣಗೊಳಿಸೋಣ.",
           "fallback": "ಅರ್ಥವಾಯಿತು. ಇದನ್ನು ಸ್ಪಷ್ಟ ಮುಂದಿನ ಹೆಜ್ಜೆಯನ್ನಾಗಿ ಮಾಡಬಹುದು — ಕೆಲಸ, ರಿಮೈಂಡರ್ ಅಥವಾ ನೆನಪು. ಯಾವುದು ಬೇಕು?"},
    "bn": {"greeting": "নমস্কার। আজ কী করব?",
           "hello": "নমস্কার! বলো, আজ কী সাহায্য চাই?",
           "thanks": "যেকোনো সময়। একসাথে শেষ করব।",
           "fallback": "বুঝেছি। এটাকে পরিষ্কার পরের ধাপ বানানো যায় — কাজ, রিমাইন্ডার বা স্মৃতি। কোনটা চাই?"},
    "mr": {"greeting": "नमस्कार. आज काय करूया?",
           "hello": "नमस्कार! सांगा, आज काय मदत हवी?",
           "thanks": "कधीही. आपण मिळून पूर्ण करू.",
           "fallback": "समजले. याला स्पष्ट पुढचे पाऊल बनवू शकतो — काम, रिमाइंडर किंवा आठवण. काय हवे?"},
    "gu": {"greeting": "નમસ્તે. આજે શું કરીએ?",
           "hello": "નમસ્તે! કહો, આજે શું મદદ જોઈએ?",
           "thanks": "ક્યારેય પણ. સાથે મળીને પૂરું કરીશું.",
           "fallback": "સમજાયું. આને સ્પષ્ટ આગળનું પગલું બનાવી શકાય — કામ, રિમાઇન્ડર કે યાદ. શું જોઈએ?"},
    "pa": {"greeting": "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ। ਅੱਜ ਕੀ ਕਰੀਏ?",
           "hello": "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! ਦੱਸੋ, ਅੱਜ ਕੀ ਮਦਦ ਚਾਹੀਦੀ ਹੈ?",
           "thanks": "ਕਦੇ ਵੀ। ਮਿਲ ਕੇ ਪੂਰਾ ਕਰਾਂਗੇ।",
           "fallback": "ਸਮਝ ਗਿਆ। ਇਸ ਨੂੰ ਸਾਫ਼ ਅਗਲਾ ਕਦਮ ਬਣਾ ਸਕਦੇ ਹਾਂ — ਕੰਮ, ਰਿਮਾਈਂਡਰ ਜਾਂ ਯਾਦ। ਕੀ ਚਾਹੀਦਾ ਹੈ?"},
    "ur": {"greeting": "السلام علیکم۔ آج کیا کریں؟",
           "hello": "السلام علیکم! بتائیں، آج کیا مدد چاہیے؟",
           "thanks": "کبھی بھی۔ مل کر مکمل کریں گے۔",
           "fallback": "سمجھ گیا۔ اسے واضح اگلا قدم بنا سکتے ہیں — کام، ریمائنڈر یا یاد۔ کیا چاہیے؟"},
    "es": {"greeting": "Hola. ¿Qué hacemos hoy?",
           "hello": "¡Hola! ¿Qué te ayudaría hoy?",
           "thanks": "Cuando quieras. Lo lograremos juntos.",
           "fallback": "Entendido. Puedo convertirlo en tarea, recordatorio o recuerdo. ¿Qué prefieres?"},
    "fr": {"greeting": "Bonjour. Que faisons-nous aujourd'hui ?",
           "hello": "Bonjour ! Qu'est-ce qui t'aiderait aujourd'hui ?",
           "thanks": "Quand tu veux. On y arrivera ensemble.",
           "fallback": "Compris. Je peux en faire une tâche, un rappel ou un souvenir. Que préfères-tu ?"},
    "ar": {"greeting": "مرحباً. ماذا نفعل اليوم؟",
           "hello": "مرحباً! ما الذي يساعدك اليوم؟",
           "thanks": "في أي وقت. سننجزه معاً.",
           "fallback": "فهمت. يمكنني تحويله إلى مهمة أو تذكير أو ذاكرة. ما الذي تفضله؟"},
}


@dataclass(frozen=True)
class DetectedLanguage:
    code: str
    confidence: float
    script: str = "latin"

    @property
    def bcp47(self) -> str:
        return LANGUAGES[self.code][2]

    @property
    def direction(self) -> str:
        return LANGUAGES[self.code][3]


def _count_words(text: str, words: list[str]) -> int:
    padded = " " + re.sub(r"[\s.,!?;:()\"“”]+", " ", text.lower()) + " "
    return sum(1 for w in words if f" {w} " in padded or f" {w}" in padded)


def detect_language(text: str) -> DetectedLanguage:
    """Detect language/script of a user message (chat or voice transcript)."""
    text = (text or "").strip()
    if not text:
        return DetectedLanguage("en", 0.0)
    best, best_n = None, 0
    for code, pattern in _SCRIPTS:
        n = len(pattern.findall(text))
        if n > best_n:
            best, best_n = code, n
    letters = max(1, sum(1 for c in text if c.isalpha()))
    if best and best_n / letters >= 0.3:
        code = best
        if best == "dev":
            code = "mr" if _count_words(text, _MR) > _count_words(text, _HI) else "hi"
        elif best == "arab":
            ur = _count_words(text, _UR)
            code = "ur" if ur >= _count_words(text, _AR) and ur > 0 else "ar"
        return DetectedLanguage(code, min(1.0, 0.55 + best_n / letters / 2), best)
    scores = {code: _count_words(text, words) for code, words in _LATIN.items()}
    top_code, top_n = max(scores.items(), key=lambda kv: kv[1])
    if top_n >= 1:
        return DetectedLanguage(top_code, min(0.95, 0.45 + top_n * 0.18))
    return DetectedLanguage("en", 0.62 if len(text.split()) >= 3 else 0.4)


def localized(intent: str, code: str) -> str:
    """Core localized reply string for an intent in the given language."""
    return STRINGS.get(code, STRINGS["en"]).get(intent, STRINGS["en"][intent])


@dataclass
class LanguagePreference:
    """Remembered language choice: auto-detect (default) or a fixed language.

    In auto mode every confident detection updates the remembered language,
    so Rishu keeps replying — and listening/speaking — in the user's
    language until they switch.
    """

    mode: str = "auto"           # "auto" | "fixed"
    preferred: str = "tanglish"  # remembered language
    detected: str = "tanglish"   # last detected language

    def observe(self, text: str) -> str:
        """Return the language to reply in for this message."""
        if self.mode != "auto":
            return self.preferred
        found = detect_language(text)
        if found.confidence >= 0.45:
            self.detected = found.code
            self.preferred = found.code
        return self.detected

    @property
    def bcp47(self) -> str:
        code = self.detected if self.mode == "auto" else self.preferred
        return LANGUAGES.get(code, LANGUAGES["en"])[2]
