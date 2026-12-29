import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from openproof.research import work_status
from openproof.snapshot import result_status, snapshot
from openproof.work import CLAIM, HANDOFF

ROOT = Path(__file__).resolve().parents[1]
SUCCESS = dict(context="openproof/verify", state="success", creator={"login": "github-actions[bot]"})
ISSUE = dict(number=1, title="Does the interval agree?", state="open",
             labels=[{"name": "ready"}, {"name": "target:pendulum"}],
             html_url="https://github.com/test/hub/issues/1", user={"login": "a"},
             body="## Question\r\n\r\nCheck measurements.", created_at="2026-01-01T00:00:00Z")
PR = dict(ISSUE, number=2, body="Closes #1", base={"ref": "main"}, head={"sha": "head"})
ARTIFACT = "results/pendulum/result.json"


class SnapshotTests(unittest.TestCase):
    def test_evidence_and_current_review_are_both_required(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        spec = root / "research/pendulum/spec.toml"
        spec.parent.mkdir(parents=True)
        spec.write_text('kind = "reproduction"')
        self.assertEqual(result_status(root, ISSUE, PR, set(), [SUCCESS], []), "under-review")
        failed = dict(SUCCESS, state="failure")
        self.assertEqual(result_status(root, ISSUE, PR, {ARTIFACT}, [failed, SUCCESS], []), "under-review")
        self.assertEqual(result_status(root, ISSUE, PR, {ARTIFACT}, [SUCCESS], []), "verified")
        merged = dict(PR, state="closed", merged_at="now")
        review = dict(user={"login": "b"}, commit_id="head", author_association="COLLABORATOR", state="APPROVED")

        def status(*reviews):
            return result_status(root, ISSUE, merged, {ARTIFACT}, [SUCCESS], reviews)

        self.assertEqual(status(review), "closed")
        (root / ARTIFACT).parent.mkdir(parents=True)
        (root / ARTIFACT).touch()
        self.assertEqual(status(dict(review, commit_id="old")), "closed")
        self.assertEqual(status(dict(review, user={"login": "a"})), "closed")
        self.assertEqual(status(review, dict(review, state="CHANGES_REQUESTED")), "closed")
        self.assertEqual(status(review), "accepted")
        closed = dict(ISSUE, state="closed")
        self.assertEqual(work_status(closed, [], None, []), "closed")
        self.assertEqual(work_status(closed, [], None, [dict(status=status(review), completes=True)]), "accepted")

    def test_live_graph_and_contribution_history(self):
        gh = Mock(repo="test/hub")
        child = dict(ISSUE, number=3, repository_url="https://api.github.com/repos/test/hub",
                     parent_issue_url="https://api.github.com/repos/test/hub/issues/1", labels=[{"name": "ready"}],
                     issue_dependencies_summary={"total_blocked_by": 1})
        comment = dict(ISSUE, id=10, issue_url=child["parent_issue_url"], body=CLAIM)
        rows = {"/issues": [ISSUE, child, dict(PR, pull_request={})],
                "/issues/comments": [comment, dict(comment, id=11, body=HANDOFF + "\nCheck the timing")],
                "/pulls": [PR], "/pulls/2/files": [{"filename": ARTIFACT, "status": "added"}],
                "/pulls/2/reviews": [], "/commits/head/statuses": [SUCCESS],
                "/issues/3/dependencies/blocked_by": [ISSUE]}
        gh.api.side_effect = lambda path, *, pages: rows[path.split("?")[0]]
        data = snapshot(ROOT, gh, "main")
        q = next(q for q in data["questions"] if q["slug"] == "pendulum")
        self.assertEqual(q["summary"], "Check measurements.")
        self.assertEqual(q["status"], "verified")
        root, task = q["tasks"]
        self.assertIsNone(root["claim"])
        self.assertEqual(len(root["notes"]), 1)
        self.assertEqual(task["parent"], 1)
        self.assertEqual(task["blockers"], [1])
        self.assertEqual(task["status"], "blocked")
        self.assertEqual(data["contributors"][0]["handoffs"], 1)
        self.assertEqual(data["contributors"][0]["contributions"], 1)

    def test_offline_pages_use_relative_project_links(self):
        output = Path(self.enterContext(TemporaryDirectory()))
        subprocess.run([sys.executable, "site/build.py", "--offline", "--output", output], cwd=ROOT, check=True)
        data = json.loads((output / "data/catalog.json").read_text())
        self.assertGreaterEqual(len(data["questions"]), 12)
        self.assertTrue((output / "assets/site.js").is_file())
        for question in data["questions"]:
            self.assertEqual(question["status"], "proposed")
            self.assertIsNone(question["number"])
            page = (output / "research" / question["slug"] / "index.html").read_text()
            self.assertIn('src="../../assets/site.js"', page)
        for route in ("", "research", "get-started", "activity", "contributors"):
            self.assertNotIn("__BASE__", (output / route / "index.html").read_text())
