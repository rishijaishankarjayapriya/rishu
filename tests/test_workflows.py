"""Workflow engine tests: real local, mocked connectors, honest prepare."""
import unittest

from rishu.workflows import CATALOG, WorkflowEngine, parse_amount


class FakeConnectors:
    def __init__(self, state="connected", fail=False):
        self.state, self.fail, self.writes = state, fail, []

    def status(self, user_id):
        return [{"id": c, "state": self.state}
                for c in ("gmail", "calendar", "drive", "github", "spotify")]

    def run_read(self, user_id, connector_id, action, params):
        if self.fail:
            raise RuntimeError("provider down")
        return {"connector": connector_id, "action": action, "items": [1]}

    def prepare_write(self, connector_id, action, params):
        return {"connector_id": connector_id, "action": action,
                "params": params, "needs_approval": True, "summary": action}

    def run_write(self, user_id, connector_id, action, params, approved=False):
        assert approved
        self.writes.append((connector_id, action, params))
        return {"ok": True}


class WorkflowTests(unittest.TestCase):
    def test_catalog_26_modes(self):
        self.assertEqual(len(CATALOG), 26)
        modes = {m for m, _ in CATALOG.values()}
        self.assertEqual(modes, {"connector", "local", "prepare_only"})

    def test_local_document_really_saved(self):
        e = WorkflowEngine()
        r = e.run("documents", "Pitch deck for my startup")
        self.assertEqual(r["status"], "completed")
        self.assertEqual(len(e.store.documents), 1)

    def test_learning_creates_tasks(self):
        e = WorkflowEngine()
        r = e.run("learning", "Learn LangGraph", {"days": 14})
        self.assertEqual(r["result"]["tasks_created"], 14)
        self.assertEqual(len(e.store.tasks), 14)

    def test_finance_split_and_amount_parse(self):
        self.assertEqual(parse_amount("under ₹3,000"), 3000)
        self.assertEqual(parse_amount("2 lakh"), 200000)
        r = WorkflowEngine().run("finance", "Budget ₹30,000")
        self.assertEqual(r["result"]["split"]["savings_20"], 6000)

    def test_research_lite_honest_no_live_web(self):
        e = WorkflowEngine()
        e.store.add("memories", {"text": "Budget phone camera notes"})
        r = e.run("research", "best budget phone cameras")
        self.assertEqual(r["result"]["mode"], "research_lite_no_live_web")
        self.assertTrue(r["result"]["memory_hits"])

    def test_prepare_only_never_executes(self):
        e = WorkflowEngine()
        for kind in ("flights", "food", "wallet", "calls", "shopping"):
            r = e.run(kind, "Chennai to Dubai under ₹20,000")
            self.assertEqual(r["status"], "prepared", kind)
            self.assertFalse(r["result"]["executed"])
            self.assertIn("no booking", r["result"]["note"])

    def test_connector_unavailable_honest_with_draft(self):
        e = WorkflowEngine(connector_service=FakeConnectors("setup_needed"))
        r = e.run("email", "Summarize today's mail")
        self.assertEqual(r["status"], "unavailable")
        self.assertIn("not connected", r["result"]["note"])
        e2 = WorkflowEngine()  # no backend at all
        self.assertEqual(e2.run("music", "focus")["status"], "unavailable")

    def test_connector_read_runs_real(self):
        e = WorkflowEngine(connector_service=FakeConnectors())
        r = e.run("email", "Summarize mail", {"query": "invoice"})
        self.assertEqual(r["status"], "completed")
        self.assertEqual(r["result"]["action"], "search_messages")
        r = e.run("music", "my top tracks")
        self.assertEqual(r["result"]["action"], "top_tracks")

    def test_connector_write_needs_approval_then_executes(self):
        fake = FakeConnectors()
        e = WorkflowEngine(connector_service=fake)
        r = e.run("email", "send mail to recruiter",
                  {"to": "a@b.com", "subject": "Hi", "body": "Hello"})
        self.assertEqual(r["status"], "needs_approval")
        self.assertEqual(fake.writes, [])  # nothing sent before approval
        done = e.approve(r["id"])
        self.assertEqual(done["status"], "completed")
        self.assertEqual(fake.writes[0][1], "send_message")

    def test_decline_cancels_without_write(self):
        fake = FakeConnectors()
        e = WorkflowEngine(connector_service=fake)
        r = e.run("calendar", "create event",
                  {"summary": "Mentor", "start": "2026-12-22T10:00:00+05:30",
                   "end": "2026-12-22T10:30:00+05:30"})
        self.assertEqual(e.decline(r["id"])["status"], "cancelled")
        self.assertEqual(fake.writes, [])

    def test_provider_error_recorded_not_raised(self):
        e = WorkflowEngine(connector_service=FakeConnectors(fail=True))
        r = e.run("files", "find resume")
        self.assertEqual(r["status"], "failed")
        self.assertIn("provider down", r["error"])

    def test_history_and_validation(self):
        e = WorkflowEngine()
        e.run("documents", "Deck")
        e.run("flights", "Chennai Dubai")
        hist = e.history()
        self.assertEqual([h["kind"] for h in hist], ["flights", "documents"])
        with self.assertRaises(KeyError):
            e.run("nope", "x")
        with self.assertRaises(ValueError):
            e.run("documents", "  ")


if __name__ == "__main__":
    unittest.main()
