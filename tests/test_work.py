import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

from openproof.work import CLAIM, HANDOFF, Hub, active_claim

NOW = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)


def note(number, minutes, author, body):
    return dict(id=number, created_at=(NOW + timedelta(minutes=minutes)).isoformat(), user={"login": author}, body=body)


def issue(number=1, state="open"):
    return dict(id=100+number, number=number, state=state, title="Question", body="",
                labels=[{"name": "ready"}], html_url=f"https://github.com/test/hub/issues/{number}")


class CoordinationTests(unittest.TestCase):
    def setUp(self):
        self.gh = Mock(repo="test/hub", login="volunteer")
        self.hub = Hub(self.gh)

    def test_claim_order_expiry_and_release(self):
        records = [note(1, -55, "alice", CLAIM), note(2, -54, "bob", CLAIM),
                   note(3, -52, "bob", HANDOFF), note(4, -45, "alice", CLAIM)]
        self.assertEqual(active_claim(records, NOW)["login"], "alice")
        self.assertIsNone(active_claim(records, NOW + timedelta(minutes=6)))
        records.extend([note(5, -10, "alice", HANDOFF), note(6, -5, "bob", CLAIM)])
        self.assertEqual(active_claim(records[::-1], NOW)["login"], "bob")

    def test_claim_retry_does_not_post_again(self):
        self.hub._ready = Mock(return_value=issue())
        self.hub._comments = Mock(return_value=[dict(id=5, created_at=datetime.now(timezone.utc).isoformat(),
                                                      user={"login": "volunteer"}, body=CLAIM)])
        self.assertTrue(self.hub.claim(1)["yours"])
        self.gh.api.assert_not_called()

    def test_public_proposal_and_permission_boundary(self):
        self.gh.api.return_value = issue()
        self.hub.propose("Pendulum", "What does the data show?", "Measured residuals", parent=4, blockers=[5])
        submission = self.gh.api.call_args.kwargs["data"]
        self.assertIn("#4", submission["body"])
        self.assertNotIn("labels", submission)
        self.gh.api.reset_mock()
        self.gh.api.return_value = {"permissions": {"pull": True}}
        with self.assertRaises(PermissionError):
            self.hub.triage(1)
        self.assertEqual(self.gh.api.call_count, 1)

    def test_queue_skips_blocked_claimed_and_pr_work(self):
        self.gh.api.return_value = [issue(n) for n in range(1, 5)]
        free = {"blockers": [], "claim": None, "pull_requests": []}
        self.hub.get_context = Mock(side_effect=[dict(free, blockers=[issue(9)]),
            dict(free, claim={"login":"alice"}), dict(free, pull_requests=[dict(issue(8), completes=True)]),
            dict(free, number=4, pull_requests=[dict(issue(7), completes=False)])])
        self.assertEqual(self.hub.next_work()["number"], 4)

    def test_handoff_is_visible_in_recovered_context(self):
        notes = []
        def api(path, **kwargs):
            if path == "/issues/1/comments":
                c = note(5, 0, "alice", kwargs["data"]["body"])
                c["html_url"] = "https://github.com/test/hub/issues/1#issuecomment-5"
                notes.append(c)
                return c
            if path == "/issues/1":
                return issue()
            if path == "/issues/1/parent":
                return issue(9)
            if path.startswith("/issues/1/comments?"):
                return notes
            return []
        self.gh.api.side_effect = api
        self.hub.handoff(1, "The sign changed in run 2.", "Inspect the calibration.")
        context = self.hub.get_context(1)
        self.assertEqual(context["parent"]["number"], 9)
        self.assertIn("Inspect the calibration", context["notes"][0]["body"])

    def test_submission_retry_returns_same_pr_even_after_merge(self):
        pr = dict(issue(8, "closed"), body="Closes #1", merged_at="now")
        self.gh.api.side_effect = [issue(1, "closed"), {"default_branch":"main"}, [pr]]
        self.assertEqual(self.hub.submit_result(1, "alice:proof", "Result", "Evidence", True)["number"], 8)
        self.assertFalse(any(c.kwargs.get("method") == "POST" for c in self.gh.api.call_args_list))

    def test_partial_pr_keeps_parent_open(self):
        self.gh.api.side_effect = [issue(), {"default_branch":"main"}, [], issue(8)]
        self.hub.submit_result(1, "alice:route", "Partial route", "Conditional proof")
        self.assertTrue(self.gh.api.call_args.kwargs["data"]["body"].startswith("Refs #1"))

    def test_partial_pr_can_be_completed_after_prerequisites_land(self):
        partial = dict(issue(8), body="Refs #1\n\nDetailed findings")
        self.gh.api.side_effect = [issue(), {"default_branch":"main"}, [partial], issue(), [], partial]
        self.hub.submit_result(1, "alice:route", "Complete", "Evidence", True)
        self.assertEqual(self.gh.api.call_args.kwargs["data"]["body"], "Closes #1\n\nDetailed findings")

    def test_stale_and_self_review_rejected(self):
        pr = {"state":"open", "head":{"sha":"abc"}, "user":{"login":"volunteer"}}
        self.gh.api.return_value = pr
        with self.assertRaises(ValueError):
            self.hub.review_pr(2,"old","approve","Checked")
        with self.assertRaises(PermissionError):
            self.hub.review_pr(2,"abc","approve","Checked")
        self.assertFalse(any(c.kwargs.get("method") == "POST" for c in self.gh.api.call_args_list))

    def test_trusted_review_pins_commit(self):
        self.gh.api.side_effect = [{"state":"open", "head":{"sha":"abc"}, "user":{"login":"other"}},
                                    {"permissions":{"push":True}}, {"html_url":"review", "state":"APPROVED"}]
        result = self.hub.review_pr(2,"abc","approve","Reran the registered protocol")
        self.assertEqual(result["state"], "APPROVED")
        self.assertEqual(self.gh.api.call_args.kwargs["data"]["commit_id"], "abc")

    def test_failed_prerequisite_does_not_publish_to_queue(self):
        def api(path, **kwargs):
            if path == "":
                return {"permissions":{"triage":True}}
            if path == "/labels/ready":
                return {}
            if path.startswith("/issues/1/dependencies/blocked_by?"):
                return []
            if path == "/issues/1/dependencies/blocked_by":
                raise RuntimeError("dependency could not be attached")
            return issue()
        self.gh.api.side_effect = api
        with self.assertRaises(RuntimeError):
            self.hub.triage(1, blockers=[2])
        self.assertFalse(any(c.args[0] == "/issues/1/labels" for c in self.gh.api.call_args_list))
