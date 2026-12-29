"""Run: python -m unittest discover -s tests -v   (stdlib only, no installs)"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from job_hunt_swarm import Blackboard, Matcher, Scout, Tracker  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PROFILE = json.loads((ROOT / "data" / "sample_profile.json").read_text())
ROLES = json.loads((ROOT / "data" / "sample_roles.json").read_text())


class SwarmTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "blackboard.json"
        self.board = Blackboard(self.path)
        self.board.start_session("test")
        self.board.set_profile(PROFILE)

    def tearDown(self):
        self.tmp.cleanup()

    def test_end_to_end_and_resume(self):
        scout, matcher, tracker = Scout(), Matcher(), Tracker()
        for role in ROLES[:3]:
            self.assertTrue(scout.ingest(self.board, role))
        for role in ROLES[:3]:
            matcher.score(self.board, role["id"])
            tracker.decide(self.board, role["id"])
        self.board.save()

        # A brand-new session reloads the same state and resumes.
        resumed = Blackboard(self.path)
        resumed.start_session("test resume")
        self.assertEqual(len(resumed.state["roles"]), 3)
        self.assertEqual(resumed.unprocessed_roles(), [])
        pending = {a["role_id"] for a in resumed.pending_actions()}
        self.assertIn("role-001", pending)       # strong match, shortlisted
        self.assertNotIn("role-003", pending)    # senior role, skipped

        # New posting in session 2 is the only unprocessed one.
        self.assertTrue(scout.ingest(resumed, ROLES[3]))
        self.assertEqual(resumed.unprocessed_roles(), ["role-004"])

    def test_duplicate_posting_and_entry_dedupe(self):
        scout = Scout()
        self.assertTrue(scout.ingest(self.board, ROLES[0]))
        self.assertFalse(scout.ingest(self.board, ROLES[0]))  # same company+title
        entry = self.board.post("gap", "matcher", "role-001",
                                {"missing_skills": []}, 0.5, "test")
        again = self.board.post("gap", "matcher", "role-001",
                                {"missing_skills": []}, 0.5, "test")
        self.assertIsNotNone(entry)
        self.assertIsNone(again)

    def test_scoring_order(self):
        scout, matcher = Scout(), Matcher()
        scores = {}
        for role in ROLES:
            scout.ingest(self.board, role)
            scores[role["id"]] = matcher.score(self.board, role["id"])["score"]
        self.assertGreater(scores["role-001"], scores["role-002"])
        self.assertGreater(scores["role-002"], scores["role-003"])
        self.assertLess(scores["role-003"], 50)


if __name__ == "__main__":
    unittest.main()
