import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

from rishu.briefing import BriefingGenerator
from rishu.conversation import (RISHU_PERSONA, ConversationManager,
                                summarize_messages)
from rishu.memory import MemoryStore
from rishu.models import (Goal, MemoryScope, Message, Priority, Role, Task,
                          UserProfile)
from rishu.providers import (MockLLMProvider, OpenAICompatibleProvider,
                             ProviderConfig)
from rishu.scheduler import Scheduler

NOW = datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc)


def user(text):
    return [Message(role=Role.USER, content=text)]


class TestMockProvider(unittest.TestCase):
    def setUp(self):
        self.provider = MockLLMProvider()

    def test_greeting_uses_name(self):
        reply = self.provider.generate(user("hello"), {"user_name": "Asha"})
        self.assertIn("Asha", reply)
        self.assertIn("Rishu", reply)

    def test_tanglish_greeting(self):
        reply = self.provider.generate(user("vaa daa, enna panra?"),
                                       {"user_name": "Asha"})
        # Tanglish fallback or greeting — either way it responds in kind.
        self.assertTrue(any(w in reply.lower()
                            for w in ("daa", "namma", "vanakkam", "seri")))

    def test_identity(self):
        reply = self.provider.generate(user("who are you?"))
        self.assertIn("Rishu", reply)

    def test_memory_grounded_answer(self):
        reply = self.provider.generate(
            user("what do you remember about my coffee?"),
            {"memories": ["Takes coffee black"]})
        self.assertIn("coffee black", reply)

    def test_task_grounded_answer(self):
        reply = self.provider.generate(
            user("what tasks do I have?"),
            {"open_tasks": ["Write report", "Call bank"]})
        self.assertIn("2 open task", reply)
        self.assertIn("Write report", reply)

    def test_deterministic(self):
        first = self.provider.generate(user("help me focus"))
        second = self.provider.generate(user("help me focus"))
        self.assertEqual(first, second)

    def test_fallback_is_honest_about_offline(self):
        reply = self.provider.generate(user("write a poem about monsoons"))
        self.assertIn("Offline mode", reply)


class TestOpenAICompatibleProvider(unittest.TestCase):
    def setUp(self):
        self.provider = OpenAICompatibleProvider(
            ProviderConfig(model="test-model", api_key_env="RISHU_TEST_KEY"))

    def test_build_payload(self):
        payload = self.provider.build_payload(
            user("hi"), {"system_prompt": "You are Rishu."})
        self.assertEqual(payload["model"], "test-model")
        self.assertEqual(payload["messages"][0]["role"], "system")
        self.assertEqual(payload["messages"][1],
                         {"role": "user", "content": "hi"})

    def test_build_payload_no_duplicate_system(self):
        messages = [Message(role=Role.SYSTEM, content="sys")] + user("hi")
        payload = self.provider.build_payload(messages,
                                              {"system_prompt": "other"})
        systems = [m for m in payload["messages"] if m["role"] == "system"]
        self.assertEqual(len(systems), 1)

    def test_parse_response(self):
        data = {"choices": [{"message": {"content": "  hello there "}}]}
        self.assertEqual(self.provider.parse_response(data), "hello there")

    def test_parse_response_rejects_bad_shape(self):
        with self.assertRaises(ValueError):
            self.provider.parse_response({"choices": []})
        with self.assertRaises(ValueError):
            self.provider.parse_response(
                {"choices": [{"message": {"content": "  "}}]})

    def test_generate_without_key_raises_clear_error(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(self.provider.is_configured)
            with self.assertRaises(RuntimeError) as ctx:
                self.provider.generate(user("hi"))
            self.assertIn("RISHU_TEST_KEY", str(ctx.exception))


class TestConversation(unittest.TestCase):
    def test_session_starts_with_persona(self):
        manager = ConversationManager()
        history = manager.history("s1")
        self.assertIs(history[0].role, Role.SYSTEM)
        self.assertIn("Rishu", history[0].content)

    def test_persona_is_original_and_principled(self):
        self.assertEqual(RISHU_PERSONA.name, "Rishu")
        self.assertIn("Ask before external", RISHU_PERSONA.system_prompt)

    def test_context_trimming_keeps_system_and_recent(self):
        manager = ConversationManager(max_messages=6, max_chars=100000)
        for i in range(10):
            manager.add_message("s", Role.USER, f"message {i}")
        history = manager.history("s")
        self.assertLessEqual(len(history), 6)
        self.assertIs(history[0].role, Role.SYSTEM)
        self.assertEqual(history[-1].content, "message 9")

    def test_trimming_produces_summary(self):
        manager = ConversationManager(max_messages=4, max_chars=100000)
        for i in range(8):
            manager.add_message("s", Role.USER, f"Topic {i} matters.")
        context = manager.context_messages("s")
        self.assertTrue(any("Summary of earlier" in m.content
                            for m in context))

    def test_char_budget_trimming(self):
        manager = ConversationManager(max_messages=1000, max_chars=600)
        for _ in range(10):
            manager.add_message("s", Role.USER, "x" * 200)
        total = sum(len(m.content) for m in manager.history("s"))
        # System prompt + at most a couple of user turns survive.
        self.assertLess(len(manager.history("s")), 6)
        self.assertGreater(total, 0)

    def test_summarize_messages(self):
        summary = summarize_messages([
            Message(role=Role.USER, content="I like tea. Also coffee."),
            Message(role=Role.ASSISTANT, content="Noted. Anything else?"),
        ])
        self.assertIn("I like tea.", summary)

    def test_clear_session(self):
        manager = ConversationManager()
        manager.add_message("s", Role.USER, "hi")
        self.assertTrue(manager.clear("s"))
        self.assertFalse(manager.clear("s"))


class TestBriefing(unittest.TestCase):
    def _briefing(self):
        memory = MemoryStore()
        memory.add("Morning deep work works best", importance=0.9)
        memory.add("Private diary thought", scope=MemoryScope.PRIVATE,
                   importance=1.0)
        scheduler = Scheduler()
        scheduler.add("Take vitamins", NOW - timedelta(minutes=10))
        tasks = [
            Task(title="Low thing", priority=Priority.LOW),
            Task(title="Urgent overdue", priority=Priority.URGENT,
                 due_at=NOW - timedelta(hours=2)),
        ]
        goals = [Goal(title="Run a 10k", progress=0.4)]
        return BriefingGenerator().generate(
            UserProfile(name="Asha"), tasks, goals, memory, scheduler, now=NOW)

    def test_briefing_contents(self):
        briefing = self._briefing()
        self.assertIn("Asha", briefing.headline)
        self.assertIn("Urgent overdue", briefing.priorities[0])
        self.assertIn("overdue", briefing.priorities[0])
        self.assertTrue(any("vitamins" in r for r in briefing.reminders_due))
        self.assertTrue(any("40%" in g for g in briefing.goal_updates))
        self.assertIn("Urgent overdue", briefing.suggested_focus)

    def test_briefing_excludes_private_memories(self):
        briefing = self._briefing()
        self.assertNotIn("Private diary thought", briefing.memory_highlights)
        self.assertIn("Morning deep work works best",
                      briefing.memory_highlights)

    def test_empty_briefing(self):
        briefing = BriefingGenerator().generate(
            UserProfile(name="Asha"), [], [], MemoryStore(), Scheduler(),
            now=NOW)
        self.assertIn("clear", briefing.summary)
        self.assertTrue(briefing.suggested_focus)


if __name__ == "__main__":
    unittest.main()
