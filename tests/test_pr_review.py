"""Tests for pr-review and pr-review-hook. Run: python3 -m unittest discover tests"""
import importlib.machinery
import importlib.util
import shutil
import sys
import tempfile
import threading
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


_had_runtime = "unified_review_runtime" in sys.modules
pr = load("pr-review")
hook = load("pr-review-hook")
if not _had_runtime:
    # unified_review_runtime reads the environment once, at import. Drop it, so
    # test_unified_review imports it again under its own stubbed environment.
    del sys.modules["unified_review_runtime"]


def fake(body):
    """A command that runs the Python code in body."""
    return [sys.executable, "-c", body]


def tmpdir(case):
    d = Path(tempfile.mkdtemp())
    case.addCleanup(shutil.rmtree, d, ignore_errors=True)
    return d


class Watchdog(unittest.TestCase):
    def setUp(self):
        self.dir = tmpdir(self)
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

    def test_silent_run_without_a_header_is_not_a_stall(self):
        # agy prints nothing until it ends, so only the overall limit applies.
        body = f"import time; time.sleep(3); open({str(self.out)!r}, 'w').write('1. late finding')"
        o, _ = self.run_fake(body, ready=None, stall=1)
        self.assertTrue(o.ok, o.reason)
        o, took = self.run_fake("import time; time.sleep(60)", ready=None, stall=1, total=2)
        self.assertFalse(o.ok)
        self.assertIn("still running", o.reason)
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

    def test_session_log_counts_as_progress_and_is_looked_up_once(self):
        log = self.dir / "rollout.jsonl"
        calls = []

        def find(err):
            calls.append(err)
            return log

        body = ("import sys,time\nsys.stderr.write('session id: 1\\n'); sys.stderr.flush()\n"
                f"for i in range(12):\n open({str(log)!r}, 'a').write('x'); time.sleep(0.25)\n"
                f"open({str(self.out)!r}, 'w').write('ok')")
        o, _ = self.run_fake(body, stall=1.5, session_log=find)
        self.assertTrue(o.ok, o.reason)
        self.assertEqual(len(calls), 1)

    def test_codex_session_log_finds_the_rollout(self):
        sid = "01a236fe-6697-7312-b120-4bc843e0940d"
        root = self.dir / "sessions"
        (root / "2026/12/02").mkdir(parents=True)
        rollout = root / "2026/12/02" / f"rollout-2026-12-02T08-42-52-{sid}.jsonl"
        rollout.write_text("{}")
        self.err.write_text(f"OpenAI Codex\n--------\nsession id: {sid}\n")
        self.assertEqual(pr.codex_session_log(self.err, root), rollout)
        self.err.write_text("Reading additional input from stdin...\n")
        self.assertIsNone(pr.codex_session_log(self.err, root))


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
        self.assertEqual(pr.pick_reviewer("", "x", ["m\n\nCo-Authored-By: OpenAI Codex <c@o.com>"]), "gemini")
        # A Codex branch that quotes a Claude footer is still Codex's.
        self.assertEqual(pr.pick_reviewer("Generated with [Claude Code]", "codex/x", []), "gemini")
        # A Claude PR that only talks about Codex stays with Codex.
        self.assertEqual(pr.pick_reviewer("Gemini for a Codex-written PR", "feature", []), "codex")
        self.assertEqual(pr.pick_reviewer("🤖 Generated with [Codex](https://openai.com/codex)", "x", []), "gemini")
        quote = "From the Codex review: a 'Generated with [Codex]' footer picked Codex."
        self.assertEqual(pr.pick_reviewer("Generated with [Claude Code]", "x", [quote]), "codex")
        self.assertEqual(pr.pick_reviewer("> Generated with [Codex]", "x", []), "codex")
        self.assertEqual(pr.pick_reviewer("", "feature", []), "codex")

    def test_is_light(self):
        pats = "# prose and the plan\n^docs/\n\n^experiments/plan\\.toml$\n^[^/]*\\.md$\n"
        self.assertTrue(pr.is_light(pats, ["docs/a.md", "experiments/plan.toml", "README.md"]))
        self.assertFalse(pr.is_light(pats, ["docs/a.md", "src/x.py"]))
        self.assertFalse(pr.is_light(pats, ["src/README.md"]))
        self.assertFalse(pr.is_light(pats, []))
        self.assertFalse(pr.is_light("# only a comment\n", ["docs/a.md"]))

    def test_a_crash_before_the_review_is_posted(self):
        posted = []
        saved = pr.gh, pr.post, pr.STATE

        def broken(*a, **k):
            raise RuntimeError("gh pr view failed")

        pr.gh, pr.STATE = broken, tmpdir(self)
        pr.post = lambda repo, n, body, label, box: posted.append((repo, n, label, body))
        try:
            self.assertEqual(pr.main(["o/r#5"]), 1)
            self.assertEqual(pr.main(["o/r#5", "--no-post"]), 1)
        finally:
            pr.gh, pr.post, pr.STATE = saved
        self.assertEqual(len(posted), 1)
        self.assertEqual(posted[0][:3], ("o/r", 5, "review-failed"))
        self.assertIn("No review was written", posted[0][3])
        self.assertIn("gh pr view failed", posted[0][3])

    def test_a_failed_failure_post_still_returns(self):
        saved = pr.gh, pr.post, pr.STATE

        def broken(*a, **k):
            raise RuntimeError("network down")

        pr.gh, pr.post, pr.STATE = broken, broken, tmpdir(self)
        try:
            self.assertEqual(pr.main(["o/r#5"]), 1)
        finally:
            pr.gh, pr.post, pr.STATE = saved

    def test_repo_lock_serializes(self):
        saved = pr.STATE
        pr.STATE = tmpdir(self)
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
        self.assertEqual(hook.wants_review("gh pr create \\\n  --title x \\\n  --draft"), "create")
        self.assertEqual(hook.wants_review("gh pr create --title x --body \"$(cat <<'EOF'\nit's\nEOF\n)\""), "create")
        self.assertEqual(hook.wants_review("url=$(gh pr create --fill)"), "create")
        self.assertEqual(hook.wants_review("gh pr ready 165"), "ready")
        self.assertIsNone(hook.wants_review("gh pr view 165"))
        self.assertIsNone(hook.wants_review("echo gh pr create"))

    def test_hook_finds_the_url_only_on_success(self):
        url = "https://github.com/neurodata/prolearn/pull/165"
        self.assertEqual(hook.pr_url("create", url + "\n", ""), url)
        # Another URL printed earlier in the same call is not the new PR.
        self.assertEqual(hook.pr_url("create", f"see {url[:-3]}100\n{url}\n", ""), url)
        # A failed create names the existing PR on stderr: queue nothing.
        self.assertIsNone(hook.pr_url("create", "", f"a pull request for branch \"x\" already exists:\n{url}\n"))
        self.assertEqual(hook.pr_url("ready", "", "✓ Pull request neurodata/prolearn#165 is marked as \"ready for review\"\n"), url)
        self.assertIsNone(hook.pr_url("ready", "", "GraphQL: Could not resolve to a PullRequest"))
        self.assertEqual(hook.label(url), "review neurodata/prolearn#165")

    def test_hook_reads_pueue_statuses_as_strings_or_dicts(self):
        tasks = {"1": {"label": "review o/r#1", "status": {"Done": {"result": "Success"}}},
                 "2": {"label": "review o/r#2", "status": {"Running": {"start": "t"}}},
                 "3": {"label": "review o/r#3", "status": "Queued"}}

        def run(*a, **k):
            return hook.subprocess.CompletedProcess(a, 0, hook.json.dumps({"tasks": tasks}), "")

        saved = hook.subprocess.run
        hook.subprocess.run = run
        try:
            self.assertFalse(hook.already_queued("review o/r#1"))
            self.assertTrue(hook.already_queued("review o/r#2"))
            self.assertTrue(hook.already_queued("review o/r#3"))
            self.assertFalse(hook.already_queued("review o/r#4"))
        finally:
            hook.subprocess.run = saved


if __name__ == "__main__":
    unittest.main()


class OneReview(unittest.TestCase):
    def run_with_labels(self, labels):
        calls = []
        info = {"title": "T", "body": "", "baseRefName": "main", "headRefName": "x", "commits": [],
                "state": "OPEN", "labels": [{"name": n} for n in labels]}

        def gh(*a, **k):
            calls.append(a)
            if a[:2] == ("pr", "view"):
                return pr.json.dumps(info)
            raise RuntimeError("stop after the label check")

        saved = pr.gh, pr.STATE
        pr.gh, pr.STATE = gh, tmpdir(self)
        try:
            code = pr.main(["o/r#5", "--no-post"])
        finally:
            pr.gh, pr.STATE = saved
        return code, calls

    def test_a_reviewed_pr_is_skipped(self):
        for lab in ("reviewed-codex", "reviewed-gemini"):
            code, calls = self.run_with_labels([lab, "question"])
            self.assertEqual(code, 0)
            self.assertEqual(len(calls), 1)  # only gh pr view, no clone and no review

    def test_a_failed_or_unreviewed_pr_is_reviewed(self):
        for labels in ([], ["review-failed"]):
            code, _ = self.run_with_labels(labels)
            self.assertEqual(code, 1)  # went past the check and hit the stub's stop

    def test_pr_lock_serializes_one_pr(self):
        saved = pr.STATE
        pr.STATE = tmpdir(self)
        order = []

        def hold(tag):
            with pr.pr_lock("o/r", 5):
                order.append(f"{tag} in")
                time.sleep(0.2)
                order.append(f"{tag} out")

        try:
            ts = [threading.Thread(target=hold, args=(t,)) for t in "ab"]
            for t in ts:
                t.start()
            for t in ts:
                t.join()
        finally:
            pr.STATE = saved
        self.assertEqual([o.split()[1] for o in order], ["in", "out", "in", "out"])

class PromptTest(unittest.TestCase):
    def test_inlines_diff_description_and_rules(self):
        work = tmpdir(self)
        (work / "AGENTS.md").write_text("Rule: no {braces} lost.\n")
        (work / "CLAUDE.md").write_text("@AGENTS.md\n")
        p = pr.build_prompt("o/r#1", "T", work, "main", "Fixes {x}.", "+a = {1}\n", work / "pr.diff")
        self.assertIn("Fixes {x}.", p)
        self.assertIn("Rule: no {braces} lost.", p)
        self.assertNotIn("### CLAUDE.md", p)  # an import-only file adds nothing
        self.assertIn("```diff\n+a = {1}\n```", p)

    def test_long_diff_points_to_file(self):
        work = tmpdir(self)
        p = pr.build_prompt("o/r#1", "T", work, "main", "", "x" * (pr.MAX_PROMPT + 1), work / "pr.diff")
        self.assertIn(str(work / "pr.diff"), p)
        self.assertNotIn("x" * 1000, p)
        self.assertIn("(no description)", p)
        self.assertIn("(none)", p)

    def test_long_body_moves_the_diff_out(self):
        work = tmpdir(self)
        p = pr.build_prompt("o/r#1", "T", work, "main", "é" * 200_000, "y" * 150_000, work / "pr.diff")
        self.assertLessEqual(len(p.encode()), pr.MAX_PROMPT)
        self.assertIn(str(work / "pr.diff"), p)

    def test_rules_outside_the_checkout_are_skipped(self):
        work, outside = tmpdir(self), tmpdir(self)
        (outside / "secret").write_text("PRIVATE KEY")
        (work / "AGENTS.md").symlink_to(outside / "secret")
        (work / "CLAUDE.md").write_text("Real rule.")
        p = pr.build_prompt("o/r#1", "T", work, "main", "", "+a\n", work / "pr.diff")
        self.assertNotIn("PRIVATE KEY", p)
        self.assertIn("Real rule.", p)
