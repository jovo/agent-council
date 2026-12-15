"""Tests for commit-review. Run: python3 -m unittest discover tests"""
import importlib.machinery
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parent.parent / "bin"


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(BIN / name))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[loader.name] = mod
    loader.exec_module(mod)
    return mod


_had_runtime = "unified_review_runtime" in sys.modules
cr = load("commit-review")
if not _had_runtime:
    sys.modules.pop("unified_review_runtime", None)

ENV = {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "T",
       "GIT_COMMITTER_EMAIL": "t@example.com", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def run(folder, *args):
    subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True,
                   env={**os.environ, **ENV})


class VerdictTest(unittest.TestCase):
    def test_last_verdict_line_wins(self):
        self.assertEqual(cr.verdict("1. nit\nVERDICT: FAIL\nmore\nVERDICT: PASS\n"), "PASS")

    def test_bold_verdict_is_read(self):
        self.assertEqual(cr.verdict("**VERDICT: FAIL**"), "FAIL")

    def test_a_bug_finding_fails_a_pass_verdict(self):
        self.assertEqual(cr.verdict("1. [bug] a.py:3: wrong\nVERDICT: PASS\n"), "FAIL")

    def test_a_bold_bug_finding_fails_a_pass_verdict(self):
        self.assertEqual(cr.verdict("1. `a.py:3` — **bug**: wrong\n\nVERDICT: PASS"), "FAIL")

    def test_risks_and_nits_pass(self):
        self.assertEqual(cr.verdict("1. [risk] a.py:3\n2. [nit] b.py:1\nVERDICT: PASS"), "PASS")

    def test_no_verdict(self):
        self.assertIsNone(cr.verdict("looks fine, VERDICT: PASS in prose"))


class MainTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.repo = self.dir / "repo"
        self.repo.mkdir()
        run(self.repo, "init", "-q", "-b", "main")
        (self.repo / "AGENTS.md").write_text("Rules.\n")
        (self.repo / "a.py").write_text("x = 1\n")
        run(self.repo, "add", ".")
        run(self.repo, "commit", "-q", "-m", "base")
        run(self.repo, "tag", "base")
        self.state = self.dir / "state"
        self.old_state = cr.pr.STATE
        cr.pr.STATE = self.state
        self.addCleanup(setattr, cr.pr, "STATE", self.old_state)

    def fake_reviewer(self, text):
        """Make the reviewer a command that writes text as its review."""
        script = self.dir / "reviewer.py"
        script.write_text(f"import sys\nsys.stdout.write({text!r})\n")

        def cmd(reviewer, prompt, work, out, box):
            self.prompt = prompt
            return [sys.executable, str(script)], None

        old = cr.pr.reviewer_cmd
        cr.pr.reviewer_cmd = cmd
        self.addCleanup(setattr, cr.pr, "reviewer_cmd", old)

    def change(self):
        (self.repo / "a.py").write_text("x = 2\n")
        run(self.repo, "commit", "-qam", "Change x")

    def test_pass_writes_the_review_and_exits_zero(self):
        self.change()
        self.fake_reviewer("1. [nit] name\nVERDICT: PASS\n")
        out = self.dir / "review.md"
        self.assertEqual(cr.main([str(self.repo), "base", "--out", str(out)]), 0)
        text = out.read_text()
        self.assertIn("Verdict: PASS", text)
        self.assertIn("1. [nit] name", text)
        self.assertIn("Change x", self.prompt)
        self.assertIn("Rules.", self.prompt)
        self.assertIn("x = 2", self.prompt)

    def test_fail_exits_two(self):
        self.change()
        self.fake_reviewer("1. bug: wrong\nVERDICT: FAIL\n")
        out = self.dir / "review.md"
        self.assertEqual(cr.main([str(self.repo), "base", "--out", str(out)]), 2)
        self.assertIn("Verdict: FAIL", out.read_text())

    def test_no_verdict_writes_nothing_and_exits_one(self):
        self.change()
        self.fake_reviewer("no verdict here\n")
        out = self.dir / "review.md"
        self.assertEqual(cr.main([str(self.repo), "base", "--out", str(out)]), 1)
        self.assertFalse(out.exists())

    def test_no_changes_need_no_review(self):
        self.fake_reviewer("VERDICT: FAIL\n")
        out = self.dir / "review.md"
        self.assertEqual(cr.main([str(self.repo), "base", "--out", str(out)]), 0)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
