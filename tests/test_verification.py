import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import verify
from verify_pr import stage

FIXTURES = ROOT / "tests/fixtures/results"


class ReproductionTests(unittest.TestCase):
    def test_reference_accepts_reproducible_negative_result(self):
        reported = json.loads((FIXTURES / "pendulum/result.json").read_text())
        reference = json.loads(subprocess.check_output([sys.executable, str(ROOT / "research/pendulum/check.py"),
                                                         str(ROOT / "research/pendulum/data")]))
        verify.match(reference, reported, 1e-9)
        self.assertTrue(all(r["outcome"] == "outside" for r in reported["runs"]))
        reported["runs"][0]["median_s"] += 0.001
        with self.assertRaises(ValueError):
            verify.match(reference, reported, 1e-9)

    def test_changed_dataset_rejected_before_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / "research/pendulum", root / "research/pendulum")
            (root / "research/pendulum/data/len1_cond1_1.csv").write_text("changed")
            with patch.object(verify, "ROOT", root), self.assertRaisesRegex(ValueError, "checksum"):
                verify.verify("pendulum", FIXTURES)

    def test_rerun_must_agree_with_submitted_output(self):
        with patch.object(verify.subprocess, "check_output", return_value=b'{"answer": 42}'):
            with self.assertRaises(ValueError):
                verify.verify("pendulum", FIXTURES)

    def test_nonfinite_values_and_bools_rejected(self):
        for value in (float("nan"), float("inf"), True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                verify.match(1.0, value, 1e-9)


class StagingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        original = Path.cwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, original)
        self.git("init", "-q", "-b", "main")
        Path("README.md").write_text("trusted")
        self.base = self.commit()
        self.out = self.root / "staged"
        self.out.mkdir()

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                                        "-c", "commit.gpgsign=false", *args], text=True).strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def test_root_closure_requires_root_artifact(self):
        shutil.copytree(FIXTURES / "triple-even", "results/triple-even")
        head = self.commit()
        issue = {"number": 1, "labels": {"nodes": [{"name":"target:triple-six"}]}}
        with self.assertRaisesRegex(ValueError, "Closing #1"):
            stage(self.base, head, self.out, [issue])
        self.assertEqual(stage(self.base, head, self.out, []), ["triple-even"])

    def test_rechecks_importers(self):
        shutil.copytree(FIXTURES, "results", ignore=shutil.ignore_patterns("__pycache__"))
        previous = self.commit()
        with Path("results/triple-even/Solution.lean").open("a") as f:
            f.write("\n")
        self.assertEqual(stage(previous, self.commit(), self.out, []), ["triple-even", "triple-six"])

    def test_untrusted_files_cannot_replace_rules_or_be_symlinks(self):
        path = Path("results/triple-even")
        path.mkdir(parents=True)
        (path / "Solution.lean").symlink_to("../../README.md")
        head = self.commit()
        with self.assertRaisesRegex(ValueError, "regular"):
            stage(self.base, head, self.out, [])
        Path("README.md").write_text("rewritten rules")
        with self.assertRaisesRegex(ValueError, "separately"):
            stage(self.base, self.commit(), self.out, [])
