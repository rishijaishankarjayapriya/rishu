"""Audit regression tests (2026-12-22): auth CSP, payment QR, caps, honesty.

Static checks pin wiring that previously broke silently in production:
the login script was inline and blocked by the page CSP, and the UPI QR
image host was missing from img-src, so neither worked live.
"""
import hashlib
import base64
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"


def read(name):
    return (WEB / name).read_text(encoding="utf-8")


class TestAuthAndCsp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = read("index.html")
        cls.auth = read("auth.js")

    def test_auth_is_external_and_loaded_before_autopay(self):
        self.assertIn('<script src="auth.js" defer></script>', self.index)
        self.assertLess(self.index.index("auth.js"), self.index.index("autopay.js"))
        self.assertIn('"auth.js"', read("service-worker.js"))

    def test_only_hashed_inline_script_remains(self):
        inline = re.findall(r"<script>(.*?)</script>", self.index, re.S)
        self.assertEqual(len(inline), 1)  # theme-before-paint only
        digest = base64.b64encode(
            hashlib.sha256(inline[0].encode()).digest()).decode()
        self.assertIn("sha256-" + digest, self.index)

    def test_qr_host_allowed_by_csp(self):
        self.assertIn("img-src 'self' data: blob: https://api.qrserver.com;",
                      self.index)

    def test_auth_escapes_and_hashes(self):
        self.assertIn("esc(s.name)", self.auth)
        self.assertIn("salt", self.auth)
        self.assertIn("validPhone", self.auth)
        # login accepts email or phone
        self.assertIn("x.phone === phone", self.auth)
        self.assertIn("data-account", self.index)  # reachable entry point


class TestPaymentFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.autopay = read("autopay.js")
        cls.index = read("index.html")

    def test_upi_prices_and_payverify(self):
        self.assertIn('PAY_UPI = "9047070597@fam"', self.autopay)
        self.assertIn("PRICES = { plus: 299, pro: 699 }", self.autopay)
        self.assertIn('"PAYVERIFY\\nAPP: rishu\\nORDER_ID: "', self.autopay)
        self.assertIn("Pending Verification", self.autopay)
        self.assertIn("9047070597@fam", self.index)

    def test_order_persisted_before_payment_and_resumable(self):
        self.assertIn("persisted before payment: reload-safe", self.autopay)
        self.assertIn('x.status === "created"', self.autopay)
        self.assertIn("autopayCancelOrder", self.autopay)

    def test_code_checks_plan_and_expiry(self):
        self.assertIn("payload.plan !== x.plan", self.autopay)
        self.assertIn("payload.exp * 1000", self.autopay)
        self.assertIn("no demo upgrade", read("app.js"))


class TestCapsAndHonesty(unittest.TestCase):
    def test_free_caps_enforced(self):
        app = read("app.js")
        self.assertIn("PLAN_CAPS={free:30,plus:2000,pro:null}", app)
        self.assertIn("MEMORY_CAPS={free:50,plus:5000,pro:null}", app)
        self.assertIn("VOICE_CAPS={free:600,plus:36000,pro:null}", app)
        self.assertIn("localDay", app)  # local, not UTC, reset

    def test_workflows_use_live_state_bridge(self):
        self.assertIn("window.RishuState", read("app.js"))
        self.assertIn("RishuState.addTask", read("workflows.js"))

    def test_privacy_matches_behaviour(self):
        p = read("privacy.html")
        for needle in ("PAYVERIFY", "FamApp", "api.qrserver.com",
                       "salted", "local account", "cdnjs", "speech service",
                       "rishuapp.official@gmail.com", "Clear storage",
                       "uninstall"):
            self.assertIn(needle, p, needle)
        self.assertNotIn("nothing can be purchased", p)

    def test_version_consistent(self):
        for name in ("index.html", "resilience.js", "service-worker.js"):
            self.assertIn("1.0.0-rc.3", read(name), name)
        self.assertIn('"version": "1.0.0-rc.3"',
                      (ROOT / "package.json").read_text())


@unittest.skipUnless(shutil.which("node"), "node required")
class TestLanguageDetectionNode(unittest.TestCase):
    def test_detect_cases(self):
        script = """
global.window = global;
require(process.argv[1] + "/language.js");
const d = window.RishuLang.detect;
const cases = [
  ["Vanakkam daa, epdi iruka?", "tanglish"],
  ["innaiku enna pannalaam", "tanglish"],
  ["hello", "en"],
  ["This is a serious plan please", "en"],
  ["serious", "en"],
  ["merci beaucoup", "fr"],
  ["mujhe kal jana hai", "hinglish"],
];
for (const [text, want] of cases) {
  const got = d(text).code;
  if (got !== want) { console.error(text, "got", got, "want", want); process.exit(1); }
}
"""
        result = subprocess.run(
            ["node", "-e", script, str(WEB)],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
