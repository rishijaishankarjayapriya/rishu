# Languages — Rishu speaks your language

Rishu auto-detects the language and script you type or speak, and replies
in the same language, script and style — like a friend who mirrors you.

## Supported (16)
Tanglish (Roman Tamil), Tamil, English, Hindi, Hinglish (Roman Hindi),
Telugu, Malayalam, Kannada, Bengali, Marathi, Gujarati, Punjabi, Urdu,
Spanish, French, Arabic. Urdu/Arabic render right-to-left.

## How it works
- **Detection** (`web/language.js`, `rishu/language.py`): Unicode script
  ranges first (Tamil, Telugu, Kannada, Malayalam, Bengali, Gujarati,
  Gurmukhi, Devanagari → Hindi/Marathi by keywords, Arabic script →
  Urdu/Arabic by keywords), then romanized keyword scoring for
  Tanglish/Hinglish/Spanish/French, defaulting to English.
- **Auto mode (default):** every confident detection updates the remembered
  language; greetings, quick prompts, nav labels, presence status and demo
  replies localize instantly.
- **Fixed mode:** Settings → Language picks one language; Rishu stays there.
- **Onboarding** asks your language first; auto-detect stays on afterwards.
- **Voice:** speech recognition and speech synthesis use the detected
  language's BCP-47 tag (e.g. `ta-IN`, `hi-IN`, `es-ES`, `ar-SA`).
- **Core:** `detect_language()`, `LanguagePreference.observe()` and
  `localized(intent, code)` in `rishu/language.py`, covered by
  `tests/test_language.py`.
