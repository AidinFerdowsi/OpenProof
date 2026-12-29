import contextlib
import io
from collections import Counter
from pathlib import Path
import unittest
from unittest.mock import patch

from openproof.catalog import catalog_issues, load_catalog
from scripts.sync_catalog import sync

CATALOG = load_catalog(Path(__file__).resolve().parents[1] / "research")


class FakeRepo:
    repo = "example/lab"

    def __init__(self):
        self.issues = []
        self.labels = []
        self.fail_link = False

    def api(self, path, *, method="GET", data=None, pages=False):
        if method == "GET":
            return self.issues if path.startswith("/issues?") else self.labels
        if path == "/labels":
            self.labels.append(data)
        elif path == "/issues":
            n = len(self.issues) + 1
            issue = dict(**data, author_association="OWNER", number=n, id=n, state="open",
                         repository_url="https://api.github.com/repos/example/lab", labels=[])
            self.issues.append(issue)
            return issue
        else:
            number = int(path.split("/")[2])
            issue = self.issues[number - 1]
            if path.endswith("/sub_issues"):
                if self.fail_link:
                    raise RuntimeError("Link failed")
                child = self.issues[data["sub_issue_id"] - 1]
                child["parent_issue_url"] = issue["repository_url"] + f"/issues/{number}"
            elif path.endswith("/labels"):
                issue["labels"] = [{"name": name} for name in data["labels"]]
            else:
                issue.update(data)


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("scripts.sync_catalog.time.sleep"))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.gh = FakeRepo()
        self.sample = {"prime-gap-limit-points": CATALOG["prime-gap-limit-points"]}

    def test_release_includes_four_fields_and_multiple_entry_points(self):
        domains = Counter(q["domain"] for q in CATALOG.values())
        self.assertEqual(len(domains), 4)
        self.assertGreaterEqual(min(domains.values()), 3)
        self.assertTrue(all(len(q["tasks"]) >= 2 for q in CATALOG.values()))

    def test_preview_retry_and_preserve_manual_state(self):
        self.assertEqual(sync(self.gh, self.sample, "main"), 0)
        self.assertEqual(self.gh.issues, [])
        self.gh.fail_link = True
        with self.assertRaises(RuntimeError):
            sync(self.gh, self.sample, "main", apply=True)
        self.assertEqual(self.gh.issues[1]["labels"], [])
        self.gh.fail_link = False
        sync(self.gh, self.sample, "main", apply=True)
        root, child, other = self.gh.issues
        self.assertTrue(child["parent_issue_url"].endswith("/1"))
        child["state"] = "closed"
        root["body"] += "\nManual notes"
        other["labels"].remove({"name":"ready"})
        self.assertEqual(sync(self.gh, self.sample, "main", apply=True), 0)
        sync(self.gh, self.sample, "new-ref", apply=True)
        self.assertIn("Manual notes", root["body"])
        self.assertIn("new-ref", root["body"])
        self.assertEqual(child["state"], "closed")
        self.assertNotIn({"name":"ready"}, other["labels"])
        self.assertEqual(len(self.gh.issues), 3)

    def test_foreign_or_duplicate_markers(self):
        sync(self.gh, self.sample, "main", apply=True)
        root = self.gh.issues[0]
        self.assertEqual(catalog_issues([dict(root, author_association="NONE")]), {})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            catalog_issues([root, root])
