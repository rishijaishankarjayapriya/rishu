import unittest

from rishu.language import (LANGUAGES, LanguagePreference, detect_language,
                            localized)


class DetectLanguageTests(unittest.TestCase):
    def test_tanglish_roman_tamil(self):
        d = detect_language("Enna daa, innaiku plan pannu, romba velai iruku")
        self.assertEqual(d.code, "tanglish")
        self.assertGreaterEqual(d.confidence, 0.45)

    def test_tamil_script(self):
        self.assertEqual(detect_language("வணக்கம், இன்று என்ன செய்யலாம்?").code, "ta")

    def test_english_default(self):
        self.assertEqual(detect_language("Please plan my day tomorrow").code, "en")

    def test_hindi_and_marathi_devanagari(self):
        self.assertEqual(detect_language("मुझे कल याद दिलाओ, कैसे हो?").code, "hi")
        self.assertEqual(detect_language("मला उद्या आठवण कर, कसे आहात?").code, "mr")

    def test_hinglish(self):
        self.assertEqual(detect_language("Bhai kal mera plan karo, mujhe chahiye").code, "hinglish")

    def test_indic_scripts(self):
        cases = {
            "te": "నమస్కారం, ఈరోజు ఏమి చేద్దాం?",
            "ml": "നമസ്കാരം, ഇന്ന് എന്ത് ചെയ്യാം?",
            "kn": "ನಮಸ್ಕಾರ, ಇಂದು ಏನು ಮಾಡೋಣ?",
            "bn": "নমস্কার, আজ কী করব?",
            "gu": "નમસ્તે, આજે શું કરીએ?",
            "pa": "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ, ਅੱਜ ਕੀ ਕਰੀਏ?",
        }
        for code, text in cases.items():
            with self.subTest(code=code):
                self.assertEqual(detect_language(text).code, code)

    def test_urdu_vs_arabic(self):
        self.assertEqual(detect_language("مجھے کل یاد دلاؤ، کیسے ہو؟").code, "ur")
        self.assertEqual(detect_language("مرحبا، كيف حالك اليوم؟").code, "ar")

    def test_spanish_french(self):
        self.assertEqual(detect_language("Hola, gracias, planifica mi día mañana").code, "es")
        self.assertEqual(detect_language("Bonjour, merci, planifie ma journée demain").code, "fr")

    def test_marathi_vs_hindi_devanagari(self):
        # Regression: combining marks must survive word counting, else
        # Marathi was misdetected as Hindi.
        self.assertEqual(detect_language("मला मदत हवी आहे").code, "mr")
        self.assertEqual(detect_language("मुझे कल का प्लान बनाओ").code, "hi")

    def test_clear_english_is_confident(self):
        d = detect_language("please plan my day tomorrow")
        self.assertEqual(d.code, "en")
        self.assertGreaterEqual(d.confidence, 0.45)

    def test_bcp47_and_direction(self):
        self.assertEqual(detect_language("வணக்கம்").bcp47, "ta-IN")
        self.assertEqual(detect_language("مرحبا كيف اليوم").direction, "rtl")


class PreferenceTests(unittest.TestCase):
    def test_auto_remembers_and_switches(self):
        pref = LanguagePreference()
        self.assertEqual(pref.observe("Enna daa, plan pannu"), "tanglish")
        self.assertEqual(pref.observe("Hola, gracias por favor"), "es")
        self.assertEqual(pref.preferred, "es")
        self.assertEqual(pref.bcp47, "es-ES")

    def test_fixed_ignores_detection(self):
        pref = LanguagePreference(mode="fixed", preferred="ta")
        self.assertEqual(pref.observe("Hello there friend"), "ta")
        self.assertEqual(pref.bcp47, "ta-IN")

    def test_all_languages_have_strings(self):
        self.assertGreaterEqual(len(LANGUAGES), 15)
        for code in LANGUAGES:
            for intent in ("greeting", "hello", "thanks", "fallback"):
                self.assertTrue(localized(intent, code), f"{code}/{intent}")


if __name__ == "__main__":
    unittest.main()
