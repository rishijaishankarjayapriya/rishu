import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from rishu.memory import MemoryStore
from rishu.models import (AgentResponse, ApprovalRequest, Briefing, Goal,
                          MemoryItem, MemoryScope, Message, PermissionLevel,
                          Plan, PlanStep, Priority, Reminder, Role, Task,
                          ToolCall, UserProfile)

NOW = datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc)


class TestModels(unittest.TestCase):
    def test_message_validation(self):
        with self.assertRaises(ValueError):
            Message(role=Role.USER, content="   ")

    def test_message_role_coercion_and_roundtrip(self):
        msg = Message(role="user", content="hello")
        self.assertIs(msg.role, Role.USER)
        restored = Message.from_dict(msg.to_dict())
        self.assertEqual(restored.content, "hello")
        self.assertIs(restored.role, Role.USER)
        self.assertEqual(restored.created_at, msg.created_at)

    def test_memory_item_validation(self):
        with self.assertRaises(ValueError):
            MemoryItem(content="")
        with self.assertRaises(ValueError):
            MemoryItem(content="x", importance=1.5)

    def test_memory_tags_normalized(self):
        item = MemoryItem(content="x", tags=[" Work ", "work", "HOME"])
        self.assertEqual(item.tags, ["home", "work"])

    def test_task_lifecycle(self):
        task = Task(title="Ship it", priority="high")
        self.assertTrue(task.is_open)
        self.assertIs(task.priority, Priority.HIGH)
        task.complete(NOW)
        self.assertFalse(task.is_open)
        self.assertEqual(task.completed_at, NOW)

    def test_goal_progress_validation(self):
        with self.assertRaises(ValueError):
            Goal(title="g", progress=2.0)

    def test_reminder_validation(self):
        with self.assertRaises(ValueError):
            Reminder(title="r", due_at="tomorrow")  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            Reminder(title="r", due_at=NOW, interval=0)

    def test_toolcall_validation(self):
        with self.assertRaises(ValueError):
            ToolCall(tool_name="")
        with self.assertRaises(ValueError):
            ToolCall(tool_name="x", arguments=[1])  # type: ignore[arg-type]

    def test_approval_decide(self):
        req = ApprovalRequest(tool_call=ToolCall(tool_name="note_create"),
                              permission=PermissionLevel.WRITE)
        req.decide(True, NOW)
        self.assertEqual(req.status.value, "approved")
        self.assertEqual(req.decided_at, NOW)
        restored = ApprovalRequest.from_dict(req.to_dict())
        self.assertEqual(restored.tool_call.tool_name, "note_create")
        self.assertIs(restored.permission, PermissionLevel.WRITE)

    def test_plan_ready_steps_and_risk(self):
        a = PlanStep(title="A")
        b = PlanStep(title="B", depends_on=[a.id])
        plan = Plan(objective="obj", steps=[a, b])
        self.assertEqual([s.title for s in plan.ready_steps()], ["A"])
        a.status = "done"  # type: ignore[assignment]
        from rishu.models import TaskStatus
        a.status = TaskStatus.DONE
        self.assertEqual([s.title for s in plan.ready_steps()], ["B"])
        self.assertEqual(plan.total_estimated_minutes, 60)

    def test_plan_roundtrip_nested(self):
        plan = Plan(objective="obj", steps=[PlanStep(title="A")])
        restored = Plan.from_dict(plan.to_dict())
        self.assertEqual(restored.steps[0].title, "A")
        self.assertEqual(restored.objective, "obj")

    def test_briefing_render(self):
        briefing = Briefing(headline="Hi", summary="All good",
                            priorities=["[high] X"], suggested_focus="X")
        text = briefing.render()
        self.assertIn("Top priorities", text)
        self.assertIn("Suggested focus: X", text)

    def test_agent_response_roundtrip(self):
        resp = AgentResponse(text="hi", plan=Plan(objective="o"))
        restored = AgentResponse.from_dict(resp.to_dict())
        self.assertEqual(restored.plan.objective, "o")

    def test_user_profile_validation(self):
        with self.assertRaises(ValueError):
            UserProfile(name=" ")
        self.assertEqual(UserProfile().timezone, "Asia/Kolkata")

    def test_priority_weights(self):
        self.assertGreater(Priority.URGENT.weight, Priority.LOW.weight)
        self.assertTrue(PermissionLevel.EXTERNAL.requires_approval)
        self.assertFalse(PermissionLevel.READ.requires_approval)


class TestMemoryStore(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()
        self.store.add("Prefers morning deep work", tags=["work"], importance=0.8)
        self.store.add("Loves filter coffee", tags=["food"], importance=0.4)
        self.store.add("Passport renewal due in March", tags=["admin"],
                       importance=0.9)

    def test_add_and_len(self):
        self.assertEqual(len(self.store), 3)

    def test_search_relevance(self):
        results = self.store.search("coffee")
        self.assertEqual(results[0].content, "Loves filter coffee")

    def test_search_no_match_returns_empty(self):
        self.assertEqual(self.store.search("quantum entanglement"), [])

    def test_search_by_tag(self):
        results = self.store.search("", tags=["admin"])
        self.assertEqual(len(results), 1)
        self.assertIn("Passport", results[0].content)

    def test_pinned_boosts_ranking(self):
        store = MemoryStore()
        store.add("alpha topic note", importance=0.9)
        pinned = store.add("alpha topic pinned", importance=0.1, pinned=True)
        results = store.search("alpha topic")
        self.assertEqual(results[0].id, pinned.id)

    def test_pin_and_forget(self):
        item = self.store.all()[0]
        self.assertTrue(self.store.pin(item.id))
        self.assertTrue(self.store.get(item.id).pinned)
        self.assertTrue(self.store.forget(item.id))
        self.assertFalse(self.store.forget(item.id))
        self.assertEqual(len(self.store), 2)

    def test_forget_by_tag(self):
        self.assertEqual(self.store.forget_by_tag("food"), 1)
        self.assertEqual(len(self.store), 2)

    def test_privacy_scopes(self):
        self.store.add("Secret diary entry", scope=MemoryScope.PRIVATE,
                       importance=1.0)
        public = self.store.search("", scopes=[MemoryScope.SHARED,
                                               MemoryScope.PERSONAL])
        self.assertNotIn("Secret diary entry", [m.content for m in public])
        private = self.store.all(scopes=[MemoryScope.PRIVATE])
        self.assertEqual(len(private), 1)

    def test_decay_prefers_recent(self):
        store = MemoryStore(decay_half_life_days=10)
        old = MemoryItem(content="project status", importance=0.5,
                         created_at=NOW - timedelta(days=60))
        new = MemoryItem(content="project status", importance=0.5,
                         created_at=NOW)
        store.add_item(old)
        store.add_item(new)
        results = store.search("project status", now=NOW)
        self.assertEqual(results[0].id, new.id)

    def test_access_tracking(self):
        item = self.store.search("coffee")[0]
        self.assertEqual(item.access_count, 1)

    def test_update_importance(self):
        item = self.store.all()[0]
        self.assertTrue(self.store.update_importance(item.id, 0.1))
        with self.assertRaises(ValueError):
            self.store.update_importance(item.id, 5)
        self.assertFalse(self.store.update_importance("nope", 0.5))

    def test_json_persistence_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "mem.json"
            self.store.save_json(path)
            loaded = MemoryStore.load_json(path)
            self.assertEqual(len(loaded), 3)
            self.assertEqual(loaded.search("coffee")[0].content,
                             "Loves filter coffee")

    def test_dict_roundtrip(self):
        loaded = MemoryStore.from_dict(self.store.to_dict())
        self.assertEqual(len(loaded), 3)


if __name__ == "__main__":
    unittest.main()
