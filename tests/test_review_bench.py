import json
import sys
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# review-bench loads unified-review and its runtime module, which reads the model
# CLIs' paths once, on import. Drop both afterwards, so test_unified_review loads
# its own copies with its fake CLIs in place.
LOADED = ("unified_review", "unified_review_runtime")
before = {name: sys.modules.pop(name, None) for name in LOADED}
rb = SourceFileLoader("review_bench", str(ROOT / "bin" / "review-bench")).load_module()
for name, mod in before.items():
    sys.modules.pop(name, None)
    if mod:
        sys.modules[name] = mod


class Bench(unittest.TestCase):
    TEXT = "# T\n\nThe first sentence holds. The planted claim overreaches badly. The last sentence holds.\n"
    PASSAGE = "The planted claim overreaches badly."

    def results(self, groups, findings):
        return {"groups": groups, "findings": findings}

    def group(self, quote, severity="Major", title="Overclaim", body="The claim overreaches the data.", **kw):
        return {"rep": {"title": title, "quote": quote, "body": body}, "severity": severity, "members": [],
                "rejected": False, **kw}

    def finding(self, quote, title="Overclaim", body="The claim overreaches the data."):
        return {"id": "A1", "quote": quote, "title": title, "body": body}

    def test_every_case_places_once_and_has_signals(self):
        cases = json.loads((ROOT / "bench" / "plants.json").read_text())["cases"]
        self.assertEqual(len({c["id"] for c in cases}), len(cases))
        for c in cases:
            text = (ROOT / "bench" / "drafts" / c["draft"]).read_text()
            self.assertIn(c["new"], rb.plant(text, c))
            self.assertIn(c["tier"], rb.TIERS)
            self.assertTrue(c["signals"], c["id"])

    def test_plant_needs_one_match(self):
        with self.assertRaises(ValueError):
            rb.plant("a a", {"id": "x", "draft": "d", "old": "a", "new": "b"})

    def test_reported_with_tier(self):
        r = self.results([self.group("planted claim overreaches")], [self.finding("planted claim overreaches")])
        self.assertEqual(rb.match(r, self.TEXT, self.PASSAGE, ["overreach"]),
                         {"raised": True, "reported": True, "tier": "Major", "finding": "Overclaim"})

    def test_a_finding_on_the_passage_about_something_else_does_not_count(self):
        r = self.results([self.group("planted claim overreaches", title="Wordy", body="Cut a word.")],
                         [self.finding("planted claim overreaches", title="Wordy", body="Cut a word.")])
        self.assertEqual(rb.match(r, self.TEXT, self.PASSAGE, ["overreach"]),
                         {"raised": False, "reported": False, "tier": None, "finding": None})

    def test_signal_in_the_point_not_the_diff(self):
        body = "Cut a word.\n\nThe ~~planted~~ claim overreaches badly."
        self.assertFalse(rb.says({"title": "Wordy", "body": body}, ["overreach"]))
        self.assertTrue(rb.says({"title": "Wordy", "body": "This OVERREACHES.\n\ndiff"}, ["overreach"]))

    def test_raised_but_rejected_or_elsewhere(self):
        r = self.results([self.group("planted claim overreaches", rejected=True), self.group("The first sentence holds.")],
                         [self.finding("planted claim overreaches")])
        self.assertEqual(rb.match(r, self.TEXT, self.PASSAGE, ["overreach"])["raised"], True)
        self.assertEqual(rb.match(r, self.TEXT, self.PASSAGE, ["overreach"])["reported"], False)
        r = self.results([self.group("")], [self.finding("")])  # a whole-draft finding does not count
        self.assertEqual(rb.match(r, self.TEXT, self.PASSAGE, ["overreach"])["raised"], False)

    def test_summary_and_report(self):
        rows = [{"id": "a", "planted_tier": "Major", "ok": True, "raised": True, "reported": True, "tier": "Major",
                 "control": False, "finding": "F"},
                {"id": "b", "planted_tier": "Major", "ok": True, "raised": True, "reported": False, "tier": None,
                 "control": False, "finding": None},
                {"id": "c", "planted_tier": "Nitpick", "ok": False}]
        s = rb.summarize(rows)
        self.assertEqual(s["Major"], {"n": 2, "raised": 2, "reported": 1, "tier_correct": 1, "lost_at_vote": 1, "control": 0})
        self.assertEqual(s["All"]["n"], 2)
        meta = {"date": "d", "commit": "abc", "dirty": False, "panel": ["claude"], "drafts": 1, "minutes": 3,
                "control": True, "failed": ["c"], "reviewers": [[["claude"], 2]]}
        md = rb.report(meta, rows, s)
        self.assertIn("| Major | 2/2 | 1/2 | 1/1 | 1/2 | 0/2 |", md)
        self.assertIn("| c | Nitpick | review failed |", md)
        self.assertNotIn("Warning", md)

    def test_report_names_who_reviewed_and_warns_when_the_panel_changed(self):
        got = rb.reviewers({"a": ({"reviewers_ok": ["gpt"]}, 1), "b": ({"reviewers_ok": ["gpt"]}, 1),
                            "c": ({"reviewers_ok": ["gpt", "argon"]}, 1), "d": (None, 1)})
        self.assertEqual(got, [[["gpt"], 2], [["gpt", "argon"], 1]])
        meta = {"date": "d", "commit": "abc", "dirty": False, "panel": ["gpt", "argon"], "drafts": 1, "minutes": 3,
                "control": True, "failed": [], "reviewers": got}
        md = rb.report(meta, [], rb.summarize([]))
        self.assertIn("Reviewed by: `gpt` (2), `gpt,argon` (1).", md)
        self.assertIn("**Warning:**", md)
        md = rb.report({**meta, "reviewers": []}, [], rb.summarize([]))  # every review failed
        self.assertIn("Reviewed by: no model", md)
        self.assertIn("**Warning:**", md)


if __name__ == "__main__":
    unittest.main()
