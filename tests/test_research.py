import unittest
from unittest.mock import Mock

from openproof.research import work_status
from openproof.work import Hub


def task(number, *labels, parent=None, state="open"):
    url = "https://api.github.com/repos/org/repo"
    return dict(number=number, title=f"Task {number}", state=state, repository_url=url,
                labels=[{"name": tag} for tag in labels],
                parent_issue_url=f"{url}/issues/{parent}" if parent else None)


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.gh = Mock(login="volunteer")
        self.hub = Hub(self.gh)
        self.gh.api.return_value = [
            task(1, "ready", "domain:physics", "difficulty:advanced"),
            task(2, "ready", "difficulty:beginner", parent=1),
            task(3, "ready", "target:triple-six"), task(4, "ready", parent=3),
            task(5, "ready", "domain:astronomy", state="closed"),
            task(6, parent=2),
        ]

    def test_discover_starters_and_inherit_pilot_domain(self):
        questions = self.hub.list_questions("physics", "beginner")["questions"]
        self.assertEqual([q["number"] for q in questions], [1])
        self.assertEqual(questions[0]["tasks"][0]["number"], 2)
        self.assertEqual(self.hub.list_questions("mathematics")["questions"][0]["number"], 3)
        self.assertEqual(self.hub.list_questions(status="closed")["questions"][0]["number"], 5)

    def test_select_work_at_correct_level_across_nested_tasks(self):
        self.hub.get_context = Mock(side_effect=lambda n: {"number": n, "status":"available"})
        self.assertEqual(self.hub.next_work(domain="physics", question=1, difficulty="beginner")["number"], 2)
        self.assertFalse(self.hub.next_work(domain="physics", question=3)["available"])
        self.assertEqual(self.hub.next_work("triage", question=1)["number"], 6)

    def test_review_filter_selects_the_referenced_task(self):
        pulls = [{"draft": False, "user":{"login":"other"}, "number": n, "body": f"Refs #{n}"}
                 for n in [4, 2]]
        self.gh.api.side_effect = [self.gh.api.return_value, pulls]
        self.hub._review_context = Mock(return_value={"reviews":[], "number":2})
        self.assertEqual(self.hub.next_work("review", domain="physics")["number"], 2)
        self.gh.review_decision.assert_called_once_with(2)

    def test_partial_work_and_unverified_closures(self):
        root = task(1, "ready")
        pr = dict(state="open", completes=False, status="verified")
        self.assertEqual(work_status(root, [], None, [pr]), "available")
        pr["completes"] = True
        self.assertEqual(work_status(root, [], None, [pr]), "verified")
        self.assertEqual(work_status(root, [task(2)], None, [pr]), "blocked")
        self.assertEqual(work_status(task(3), [], None, []), "proposed")
        self.assertEqual(work_status(root, [], {"login":"another"}, []), "in-progress")
        root["state"] = "closed"
        self.assertEqual(work_status(root, [], None, [pr]), "closed")
        pr.update(status="accepted", state="closed")
        self.assertEqual(work_status(root, [], None, [pr]), "accepted")

    def test_claim_rechecks_closing_pull_request(self):
        self.hub._ready = Mock()
        self.hub._comments = Mock(return_value=[])
        self.hub._prs = Mock(return_value=[dict(state="open", completes=True)])
        with self.assertRaisesRegex(ValueError, "already completing"):
            self.hub.claim(1)
        self.gh.api.assert_not_called()
