"""Tests for pr-review and pr-review-hook. Run: python3 -m unittest discover tests"""
import importlib.machinery
import importlib.util
import sys
import tempfile
import time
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


pr = load("pr-review")
hook = load("pr-review-hook")


def fake(body):
    """A command that runs the Python code in body."""
    return [sys.executable, "-c", body]


class Watchdog(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.out, self.err = self.dir / "r.md", self.dir / "r.err"

    def run_fake(self, body, **kw):
        args = dict(ready="session id:", startup=2, stall=2, total=20, poll=0.2,
                    session_log=lambda err: None, env=None)
        args.update(kw)
        t = time.monotonic()
        o = pr.run_watched(fake(body), str(self.dir), self.out, self.err, **args)
        return o, time.monotonic() - t

    def test_stdin_is_closed(self):
        # The old hang: a reviewer that reads stdin must see EOF at once.
        body = ("import sys; sys.stderr.write('session id: 1\\n'); sys.stderr.flush(); "
                f"d = sys.stdin.read(); open({str(self.out)!r}, 'w').write('stdin had %d bytes' % len(d))")
        o, took = self.run_fake(body)
        self.assertTrue(o.ok, o.reason)
        self.assertEqual(o.text, "stdin had 0 bytes")
        self.assertLess(took, 5)

    def test_no_session_header_is_killed(self):
        o, took = self.run_fake("import sys,time; sys.stderr.write('Reading additional input from stdin...\\n'); "
                                "sys.stderr.flush(); time.sleep(60)")
        self.assertFalse(o.ok)
        self.assertIn("no session header", o.reason)
        self.assertIn("Reading additional input", o.reason)
        self.assertLess(took, 6)

    def test_stall_after_start_is_killed(self):
        o, took = self.run_fake("import sys,time; sys.stderr.write('session id: 1\\n'); sys.stderr.flush(); "
                                "time.sleep(60)", startup=10)
        self.assertFalse(o.ok)
        self.assertIn("no progress", o.reason)
        self.assertLess(took, 6)

    def test_steady_progress_is_not_a_stall(self):
        body = ("import sys,time\nsys.stderr.write('session id: 1\\n')\n"
                "for i in range(15):\n sys.stderr.write('.'); sys.stderr.flush(); time.sleep(0.25)\n"
                f"open({str(self.out)!r}, 'w').write('1. a finding')")
        o, _ = self.run_fake(body, stall=1.5)
        self.assertTrue(o.ok, o.reason)
        self.assertEqual(o.text, "1. a finding")

    def test_overall_timeout(self):
        body = ("import sys,time\nsys.stderr.write('session id: 1\\n')\n"
                "while True:\n sys.stderr.write('.'); sys.stderr.flush(); time.sleep(0.2)")
        o, took = self.run_fake(body, total=2, stall=10)
        self.assertFalse(o.ok)
        self.assertIn("still running", o.reason)
        self.assertLess(took, 6)

    def test_failure_and_empty_output(self):
        o, _ = self.run_fake("import sys; sys.stderr.write('session id: 1 boom'); sys.exit(3)")
        self.assertFalse(o.ok)
        self.assertIn("exit code 3", o.reason)
        o, _ = self.run_fake("import sys; sys.stderr.write('session id: 1')")
        self.assertFalse(o.ok)
        self.assertIn("no review", o.reason)

    def test_session_log_counts_as_progress(self):
        log = self.dir / "rollout.jsonl"
        body = ("import sys,time\nsys.stderr.write('session id: 1\\n'); sys.stderr.flush()\n"
                f"for i in range(12):\n open({str(log)!r}, 'a').write('x'); time.sleep(0.25)\n"
                f"open({str(self.out)!r}, 'w').write('ok')")
        o, _ = self.run_fake(body, stall=1.5, session_log=lambda err: log)
        self.assertTrue(o.ok, o.reason)


class Parsing(unittest.TestCase):
    def test_parse_ref(self):
        self.assertEqual(pr.parse_ref("https://github.com/neurodata/prolearn/pull/165"), ("neurodata/prolearn", 165))
        self.assertEqual(pr.parse_ref("neurodata/prolearn#7"), ("neurodata/prolearn", 7))
        with self.assertRaises(ValueError):
            pr.parse_ref("165")

    def test_pick_reviewer(self):
        self.assertEqual(pr.pick_reviewer("🤖 Generated with [Claude Code](https://claude.com)", "x", []), "codex")
        self.assertEqual(pr.pick_reviewer("", "x", ["msg\n\nCo-Authored-By: Claude Opus 5.5 <n@a.com>"]), "codex")
        self.assertEqual(pr.pick_reviewer("", "codex/fix-thing", []), "gemini")
        self.assertEqual(pr.pick_reviewer("Generated with [Codex](https://openai.com/codex)", "x", []), "gemini")
        self.assertEqual(pr.pick_reviewer("", "feature", []), "codex")

    def test_a_crash_before_the_review_is_posted(self):
        posted = []
        saved = pr.gh, pr.post, pr.STATE

        def broken(*a, **k):
            raise RuntimeError("gh pr view failed")

        pr.gh, pr.STATE = broken, Path(tempfile.mkdtemp())
        pr.post = lambda repo, n, body, label, box: posted.append((repo, n, label, body))
        try:
            self.assertEqual(pr.main(["o/r#5"]), 1)
            self.assertEqual(pr.main(["o/r#5", "--no-post"]), 1)
        finally:
            pr.gh, pr.post, pr.STATE = saved
        self.assertEqual(len(posted), 1)
        self.assertEqual(posted[0][:3], ("o/r", 5, "review-failed"))
        self.assertIn("gh pr view failed", posted[0][3])

    def test_repo_lock_serializes(self):
        import threading
        saved = pr.STATE
        pr.STATE = Path(tempfile.mkdtemp())
        order = []

        def hold(tag):
            with pr.repo_lock("o/r"):
                order.append(tag + "+")
                time.sleep(0.3)
                order.append(tag + "-")

        try:
            ts = [threading.Thread(target=hold, args=(t,)) for t in "ab"]
            for t in ts:
                t.start()
            for t in ts:
                t.join()
        finally:
            pr.STATE = saved
        self.assertIn(order, (["a+", "a-", "b+", "b-"], ["b+", "b-", "a+", "a-"]))

    def test_hook_triggers(self):
        self.assertEqual(hook.wants_review('gh pr create --title "a; b" --body-file x'), "create")
        self.assertEqual(hook.wants_review("cd repo && gh pr create --fill"), "create")
        self.assertIsNone(hook.wants_review("gh pr create --draft --fill"))
        self.assertIsNone(hook.wants_review("gh pr create -d --fill"))
        self.assertIsNone(hook.wants_review('gh pr create --title "a; b" --draft'))
        self.assertIsNone(hook.wants_review('gh pr create --title "a && b" -d'))
        self.assertEqual(hook.wants_review("git push && gh pr create --fill | cat"), "create")
        self.assertIsNone(hook.wants_review('gh pr create --title "unclosed'))
        self.assertEqual(hook.wants_review("gh pr ready 165"), "ready")
        self.assertIsNone(hook.wants_review("gh pr ready 165 --undo"))
        self.assertIsNone(hook.wants_review("gh pr view 165"))
        self.assertIsNone(hook.wants_review("echo gh pr create"))

    def test_hook_finds_the_url(self):
        url = "https://github.com/neurodata/prolearn/pull/165"
        self.assertEqual(hook.pr_url("create", url + "\n", "", "."), url)
        self.assertEqual(hook.pr_url("ready", "", "✓ Pull request neurodata/prolearn#165 is marked as \"ready for review\"\n", "."), url)
        self.assertEqual(hook.label(url), "review neurodata/prolearn#165")
        # A failed `gh pr ready` prints no URL and no success line: queue nothing.
        self.assertIsNone(hook.pr_url("ready", "", "GraphQL: Could not resolve to a PullRequest", "."))


if __name__ == "__main__":
    unittest.main()
