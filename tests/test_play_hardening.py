"""Play Store rejection-risk regression tests.

These guard the honest-claims contract: demo/preview labelling, no
purchasable-subscription claim before Play Billing ships, minimal
permissions, no third-party trademark in product naming, privacy
disclosures matching behaviour, and XSS escaping of user text.
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(p):
    return (ROOT / p).read_text(encoding="utf-8", errors="ignore")


class TestClaimsHonesty(unittest.TestCase):
    def test_no_muse_trademark_in_app(self):
        for f in ["web/app.js", "web/parity.js", "web/workflows.js", "web/index.html"]:
            self.assertNotIn("Muse Mail", read(f), f)
            self.assertNotIn("muse-mail", read(f), f)

    def test_listing_no_purchasable_subscription_claim(self):
        listing = read("docs/PLAY_STORE_LISTING.md")
        self.assertIn("cannot be purchased yet", listing)
        self.assertNotIn("Subscriptions are billed through Google Play", listing)

    def test_paywall_honest_no_demo_upgrade(self):
        app = read("web/app.js")
        self.assertIn("no demo upgrade", app)
        self.assertNotIn("Demo upgrade to", app)
        self.assertIn("Preview only on web", read("web/index.html"))
        self.assertIn("rishu_plus", read("web/billing.js"))

    def test_connectors_labelled_demo(self):
        self.assertIn("Preview only", read("web/parity.js"))

    def test_no_guarantee_claims(self):
        for f in ["web/index.html", "docs/PLAY_STORE_LISTING.md"]:
            t = read(f).lower()
            for bad in ["guaranteed income", "guaranteed views", "100% safe", "never reject"]:
                self.assertNotIn(bad, t, f)


class TestAndroidConfig(unittest.TestCase):
    def test_minimal_permissions(self):
        m = read("android/app/src/main/AndroidManifest.xml")
        perms = re.findall(r'uses-permission android:name="([^"]+)"', m)
        self.assertEqual(
            sorted(perms),
            ["android.permission.INTERNET", "android.permission.RECORD_AUDIO"],
        )

    def test_backup_and_cleartext_off(self):
        m = read("android/app/src/main/AndroidManifest.xml")
        self.assertIn('android:allowBackup="false"', m)
        self.assertIn('android:usesCleartextTraffic="false"', m)

    def test_only_launcher_exported(self):
        m = read("android/app/src/main/AndroidManifest.xml")
        self.assertEqual(m.count('android:exported="true"'), 1)
        self.assertIn('android:exported="false"', m)  # FileProvider


class TestPrivacyTruth(unittest.TestCase):
    def test_privacy_discloses_cdn_and_speech(self):
        p = read("web/privacy.html")
        self.assertIn("cdnjs", p)
        self.assertIn("speech service", p)
        self.assertIn("preview", p)
        self.assertIn("rishuapp.official@gmail.com", p)

    def test_privacy_deletion_instructions(self):
        p = read("web/privacy.html")
        self.assertIn("Clear storage", p)
        self.assertIn("uninstall", p)


class TestWebSafety(unittest.TestCase):
    def test_no_eval_or_document_write(self):
        for f in pathlib.Path(ROOT / "web").glob("*.js"):
            t = f.read_text(errors="ignore")
            self.assertNotIn("eval(", t, f.name)
            self.assertNotIn("document.write", t, f.name)

    def test_escape_helper_exists_and_used(self):
        app = read("web/app.js")
        self.assertRegex(app, r"const esc=|function esc")
        self.assertIn("esc(m.text)", app)


if __name__ == "__main__":
    unittest.main()
