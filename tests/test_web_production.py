"""Static production-readiness checks for the web PWA (Task C).

No browser needed: these pin the resilience/offline/a11y/version wiring so
a future edit cannot silently drop it. privacy.html is created separately;
here we only assert the app links to it.
"""
import re
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"
VERSION = "1.0.0-rc.2"


def read(name):
    return (WEB / name).read_text(encoding="utf-8")


class TestGlobalErrorHandling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.resilience = read("resilience.js")
        cls.index = read("index.html")

    def test_resilience_loads_before_deferred_scripts(self):
        # Synchronous in <head> so it can catch errors from deferred scripts.
        head = self.index.split("</head>")[0]
        self.assertIn('<script src="resilience.js"></script>', head)

    def test_error_and_rejection_handlers(self):
        self.assertIn('addEventListener("error"', self.resilience)
        self.assertIn('addEventListener("unhandledrejection"', self.resilience)
        self.assertIn("friendlyToast", self.resilience)

    def test_local_capped_error_log_no_upload(self):
        self.assertIn("rishu-error-log-v1", self.resilience)
        self.assertIn("LOG_MAX = 20", self.resilience)
        self.assertNotIn("fetch(", self.resilience)
        self.assertNotIn("sendBeacon", self.resilience)

    def test_crash_safe_storage_helpers(self):
        for name in ("safeParse", "readJSON", "writeJSON", "storageGet", "storageSet"):
            self.assertIn(name, self.resilience)
        app = read("app.js")
        self.assertIn("normalizeState", app)
        self.assertIn("R.readJSON(KEY", app)
        parity = read("parity.js")
        self.assertIn("R.readJSON(KEY", parity)
        self.assertIn("Shape guard", parity)
        # Fallback parses (if resilience.js itself failed to load) stay guarded.
        self.assertIn("try{return JSON.parse(localStorage.getItem(KEY))}", app)
        self.assertRegex(parity, r"try \{[^}]*JSON\.parse\(localStorage")


class TestOfflineAndServiceWorker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sw = read("service-worker.js")
        cls.index = read("index.html")
        cls.css = read("styles.css")

    def test_offline_banner_markup_and_style(self):
        self.assertIn('id="offlineBanner"', self.index)
        self.assertIn('aria-live="polite"', self.index)
        self.assertIn(".offline-banner", self.css)
        resilience = read("resilience.js")
        self.assertIn('addEventListener("offline"', resilience)
        self.assertIn('addEventListener("online"', resilience)

    def test_cache_versioned_by_release(self):
        self.assertIn(f'const VERSION = "{VERSION}"', self.sw)
        self.assertIn('"rishu-shell-" + VERSION', self.sw)
        self.assertNotIn("rishu-shell-v11", self.sw)

    def test_precache_fault_tolerant_and_includes_new_assets(self):
        self.assertIn("Promise.allSettled", self.sw)
        for asset in ("resilience.js", "privacy.html", "index.html", "app.js"):
            self.assertIn(f'"{asset}"', self.sw)

    def test_offline_navigation_fallback(self):
        self.assertIn('req.mode === "navigate"', self.sw)
        self.assertIn("OFFLINE_HTML", self.sw)
        self.assertIn("stale-while-revalidate", self.sw)


class TestAccessibilityAndPerformance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = read("index.html")
        cls.css = read("styles.css")

    def test_skip_link_and_live_regions(self):
        self.assertIn('class="skip" href="#main"', self.index)
        self.assertIn('id="main" class="main" tabindex="-1"', self.index)
        self.assertIn('id="toast" role="status" aria-live="polite" aria-atomic="true"',
                      self.index)
        self.assertIn('id="voiceStatus" role="status" aria-live="polite"', self.index)

    def test_focus_visible_and_reduced_motion(self):
        self.assertIn(":focus-visible{outline:3px solid var(--accent)", self.css)
        self.assertIn("forced-colors", self.css)
        reduced = self.css.rsplit("prefers-reduced-motion:reduce", 1)[-1]
        self.assertIn("animation:none!important", reduced)
        self.assertIn("scroll-behavior:auto", reduced)

    def test_keyboard_escape_and_arrow_nav(self):
        resilience = read("resilience.js")
        self.assertIn('event.key === "Escape"', resilience)
        self.assertIn("ArrowDown", resilience)
        self.assertIn('[role="tab"]', resilience)

    def test_scripts_deferred_and_3d_lazy(self):
        body_scripts = re.findall(r'<script src="([^"]+)"([^>]*)>', self.index)
        for src, attrs in body_scripts:
            if src == "resilience.js":
                continue  # intentionally synchronous error catcher
            self.assertIn("defer", attrs, src)
        # Three.js/character3d no longer block first paint via script tags.
        self.assertNotIn('<script src="https://cdnjs.cloudflare.com', self.index)
        self.assertNotIn('<script src="character3d.js"', self.index)
        resilience = read("resilience.js")
        self.assertIn("requestIdleCallback", resilience)
        self.assertIn("character3d.js", resilience)
        self.assertIn("saveData", resilience)

    def test_images_decoding_and_lazy_below_fold(self):
        imgs = re.findall(r"<img [^>]*>", self.index)
        self.assertTrue(imgs)
        for img in imgs:
            self.assertIn('decoding="async"', img)
            self.assertRegex(img, r'width="\d+" height="\d+"')
        self.assertGreaterEqual(self.index.count('loading="lazy"'), 5)
        self.assertIn('fetchpriority="high"', self.index)


class TestPrivacyAndVersion(unittest.TestCase):
    def test_privacy_link_and_version_display(self):
        index = read("index.html")
        self.assertGreaterEqual(index.count('href="privacy.html"'), 2)
        self.assertIn(f'data-rishu-version>{VERSION}<', index)
        self.assertIn(f'<meta name="version" content="{VERSION}">', index)

    def test_version_consistent_everywhere(self):
        self.assertIn(f'var VERSION = "{VERSION}"', read("resilience.js"))
        self.assertIn(f'const VERSION = "{VERSION}"', read("service-worker.js"))


class TestQaRegressions(unittest.TestCase):
    def test_plans_render_guards_unknown_plan(self):
        app = read("app.js")
        self.assertIn("PLANS.find(p=>p.id===state.plan)||PLANS[0]", app)
        self.assertNotIn("18 of 100 messages", app)
        self.assertIn('id="moreBtn"', app)  # More sheet must be reachable


if __name__ == "__main__":
    unittest.main()
