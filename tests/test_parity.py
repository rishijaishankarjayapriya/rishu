import unittest

from rishu.parity import (ConnectorStatus, OptionsWidget, ParityHub, Reaction,
                          TaskPhase, VoiceNote)


class TestParity(unittest.TestCase):
    def test_connector_lifecycle_and_permissions(self):
        hub = ParityHub()
        gmail = hub.connectors.get("gmail")
        self.assertFalse(gmail.can_read)
        gmail.connect("r•••@gmail.com")
        self.assertTrue(gmail.can_read)
        gmail.pause()
        self.assertFalse(gmail.can_read)
        gmail.disconnect()
        self.assertIs(gmail.status, ConnectorStatus.NOT_CONNECTED)
        self.assertEqual(gmail.account_hint, "")

    def test_feed_generate_save_dismiss(self):
        hub = ParityHub()
        fresh = hub.feed.generate(open_tasks=3, goals=["Ship Rishu"], memories=5)
        self.assertGreaterEqual(len(fresh), 3)
        hub.feed.save(fresh[0].id)
        self.assertTrue(fresh[0].saved)
        hub.feed.dismiss(fresh[1].id)
        self.assertNotIn(fresh[1], hub.feed.visible())

    def test_people_library_spaces_ideas(self):
        hub = ParityHub()
        hub.people.add("Amma", "family", "Call on Sundays")
        self.assertEqual(len(hub.people.search("amma")), 1)
        hub.library.add("resume.pdf", "document", 2048)
        self.assertEqual(len(hub.library.search("resume")), 1)
        self.assertGreaterEqual(len(hub.spaces.all()), 6)
        idea = hub.ideas.add("New idea")
        self.assertTrue(hub.ideas.act(idea.id).acted)

    def test_background_task_progress(self):
        hub = ParityHub()
        task = hub.tasks.delegate("Research topic", ["a", "b"])
        self.assertEqual(task.progress, 0)
        task.advance()
        self.assertIs(task.phase, TaskPhase.RUNNING)
        task.advance()
        self.assertIs(task.phase, TaskPhase.DONE)
        self.assertEqual(task.progress, 1.0)
        self.assertEqual(hub.tasks.active(), [])

    def test_vault_never_stores_secret_and_approval_once(self):
        hub = ParityHub()
        entry = hub.vault.add_entry("GitHub", "Personal login")
        self.assertEqual(entry.masked_hint, "••••")
        card = hub.vault.request_approval("Send email", "Draft to recruiter")
        self.assertEqual(len(hub.vault.pending()), 1)
        self.assertTrue(card.decide(True))
        self.assertFalse(card.decide(False))
        self.assertEqual(hub.vault.pending(), [])

    def test_widgets_voice_reactions_personality(self):
        self.assertEqual(OptionsWidget([" A ", "", "B"]).options, ["A", "B"])
        with self.assertRaises(ValueError):
            OptionsWidget([])
        note = VoiceNote(4.2, "vanakkam", [2, 0.5])
        self.assertEqual(note.waveform, [1.0, 0.5])
        with self.assertRaises(ValueError):
            Reaction("m1", "💥")
        hub = ParityHub()
        hub.react("m1", "🔥")
        hub.personality.emoji_level = 9
        hub.personality.__post_init__()
        self.assertEqual(hub.personality.emoji_level, 3)
        self.assertIn("spaces", hub.summary())


if __name__ == "__main__":
    unittest.main()


class TestWorkflows(unittest.TestCase):
    def test_catalog_covers_a_to_z(self):
        from rishu.parity import WorkflowEngine
        kinds = {w.kind for w in WorkflowEngine().catalog()}
        for expected in ("shopping", "flights", "hotels", "restaurants", "food",
                         "groceries", "travel", "documents", "research", "image",
                         "video", "audio", "messaging", "calls", "notifications",
                         "wallet", "browser", "email", "calendar", "music",
                         "social", "files", "health", "finance", "learning", "home"):
            self.assertIn(expected, kinds)

    def test_payment_workflow_pauses_for_approval_never_fakes(self):
        from rishu.parity import TaskPhase, WorkflowEngine
        run = WorkflowEngine().start("flights", "Chennai to Dubai next Friday")
        for _ in range(10):
            run.advance()
        self.assertIs(run.phase, TaskPhase.WAITING_APPROVAL)
        run.approve()
        run.advance()
        self.assertIs(run.phase, TaskPhase.DONE)
        self.assertIn("No real order/booking/message/charge", run.result)

    def test_local_workflow_completes_without_approval(self):
        from rishu.parity import TaskPhase, WorkflowEngine
        run = WorkflowEngine().start("documents", "Pitch deck for Rishu")
        for _ in range(10):
            run.advance()
        self.assertIs(run.phase, TaskPhase.DONE)
