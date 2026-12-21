"""Zero-cost upgrade pass: free-tier LLM router + web upgrade layer."""
import os
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from rishu.cost_guard import CostGuard
from rishu.free_llm import FREE_PROVIDERS, FreeLLMRouter, default_provider
from rishu.models import Message, Role
from rishu.providers import MockLLMProvider
from rishu.subscriptions import Plan

ROOT = Path(__file__).resolve().parents[1]
MSG = [Message(role=Role.USER, content="hello daa")]


class FakeProvider:
    def __init__(self, text=None, exc=None):
        self.text, self.exc, self.calls = text, exc, 0

    def generate(self, messages, context=None):
        self.calls += 1
        if self.exc:
            raise self.exc
        return self.text


def router_with(fakes, **kw):
    return FreeLLMRouter(
        cost_guard=CostGuard(daily_budget_inr=0, monthly_budget_inr=0,
                             trailing_revenue_inr=0),
        provider_factory=lambda spec, model: fakes[spec.id], **kw)


class FreeLLMRouterTests(unittest.TestCase):
    def test_no_keys_local_fallback_honest(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            router = FreeLLMRouter()
            self.assertEqual(router.configured(), [])
            self.assertFalse(router.status()["any_configured"])
            self.assertIsInstance(default_provider(), MockLLMProvider)
            out = router.generate(MSG)
            self.assertTrue(out)
            self.assertEqual(router.last_source, "local")

    def test_free_provider_used_at_zero_cost(self):
        fakes = {"gemini": FakeProvider("Vanakkam daa! Real free reply.")}
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=True):
            router = router_with(fakes)
            self.assertEqual(router.generate(MSG), "Vanakkam daa! Real free reply.")
            self.assertEqual(router.last_source, "gemini")
            status = router.cost_guard.budget_status()
            self.assertEqual(status["monthly_spent_inr"], 0)
            self.assertNotIn("test-key", str(router.status()))

    def test_429_cooldown_falls_through_to_next_free(self):
        err = urllib.error.HTTPError("u", 429, "quota", None, None)
        fakes = {"gemini": FakeProvider(exc=err),
                 "groq": FakeProvider("Groq free reply")}
        env = {"GEMINI_API_KEY": "k", "GROQ_API_KEY": "k"}
        with mock.patch.dict(os.environ, env, clear=True):
            router = router_with(fakes)
            self.assertEqual(router.generate(MSG), "Groq free reply")
            self.assertTrue(router.status()["providers"][0]["cooling_down"])

    def test_all_providers_fail_local_fallback(self):
        fakes = {"groq": FakeProvider(exc=RuntimeError("down"))}
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "k"}, clear=True):
            router = router_with(fakes)
            self.assertTrue(router.generate(MSG))
            self.assertEqual(router.last_source, "local")

    def test_non_free_model_override_refused(self):
        env = {"OPENROUTER_API_KEY": "k",
               "RISHU_OPENROUTER_MODEL": "openai/gpt-4o"}  # paid id
        with mock.patch.dict(os.environ, env, clear=True):
            router = FreeLLMRouter()
            self.assertEqual(router.configured(), [])
            row = [p for p in router.status()["providers"]
                   if p["id"] == "openrouter"][0]
            self.assertTrue(row["model_refused"])

    def test_hard_cap_blocks_free_call_too(self):
        fakes = {"gemini": FakeProvider("should not run")}
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "k"}, clear=True):
            router = router_with(fakes)
            out = router.generate(MSG, {"plan": Plan.FREE,
                                        "used_this_month": 30})
            self.assertEqual(fakes["gemini"].calls, 0)
            self.assertEqual(router.last_source, "local")
            self.assertTrue(out)

    def test_registry_is_free_tier_only(self):
        ids = {s.id for s in FREE_PROVIDERS}
        self.assertEqual(ids, {"gemini", "groq", "openrouter"})
        for spec in FREE_PROVIDERS:
            self.assertIn(spec.default_model, spec.free_models)
            self.assertTrue(spec.signup_url.startswith("https://"))


class WebUpgradeLayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.upgrade = (ROOT / "web" / "upgrade.js").read_text()
        cls.index = (ROOT / "web" / "index.html").read_text()
        cls.app = (ROOT / "web" / "app.js").read_text()
        cls.sw = (ROOT / "web" / "service-worker.js").read_text()

    def test_upgrade_loaded_and_cached(self):
        self.assertIn("upgrade.js", self.index)
        self.assertIn('"upgrade.js"', self.sw)

    def test_personality_applies_to_replies(self):
        self.assertIn("RishuPersonality", self.upgrade)
        self.assertIn("RishuPersonality.apply(reply)", self.app)
        self.assertIn("p.emoji === 0", self.upgrade)
        self.assertIn("p.pro >= 3", self.upgrade)

    def test_focus_trap_and_escape(self):
        self.assertIn('e.key !== "Tab"', self.upgrade)
        self.assertIn('e.key === "Escape"', self.upgrade)
        self.assertIn("aria-modal", self.upgrade)

    def test_reminder_notifications_honest(self):
        self.assertIn("Notification.requestPermission", self.upgrade)
        self.assertIn("showNotification", self.upgrade)
        self.assertIn("no server, no cost", self.upgrade)

    def test_library_content_and_spaces_templates(self):
        self.assertIn("MAX_CONTENT", self.upgrade)
        self.assertIn("data-lib-open", self.upgrade)
        for tpl in ("habit", "budget", "study", "workout", "jobs", "content"):
            self.assertIn(f'"{tpl}"', self.upgrade)

    def test_import_and_backend_chat_fallback(self):
        self.assertIn("Import my data", self.upgrade)
        self.assertIn('backend+"/chat"', self.app)
        self.assertIn("finishChat(replyFor(text,lang))", self.app)
        self.assertIn("/llm/status", self.upgrade)

    def test_voice_speed_slider_used(self):
        self.assertIn("u.rate", self.app)
        self.assertIn("personality?.speed", self.app)


if __name__ == "__main__":
    unittest.main()
