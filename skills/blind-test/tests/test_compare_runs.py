import unittest
from compare_runs import report


def row(candidate, revision, case, outcome):
    return dict(candidate=candidate, revision=revision, case=case, outcome=outcome)


class RunTests(unittest.TestCase):
    def test_corrected_case_preserves_history(self):
        rows = [row("a", "v1", "case", "fail"), row("b", "v2", "case", "pass")]
        result = report(rows, "v2", ["case"])
        self.assertFalse(result["comparisons"][0]["comparable"])
        self.assertEqual(result["needs_rerun"], ["a"])
        self.assertEqual(result["history"][0]["outcome"], "fail")
        rows.append(row("a", "v2", "case", "pass"))
        result = report(rows, "v2", ["case"])
        self.assertEqual(result["needs_rerun"], [])
        self.assertEqual(result["history"][0]["outcome"], "fail")
        self.assertTrue(any(c["comparable"] for c in result["comparisons"]))

    def test_missing_case_and_unchanged_revision(self):
        rows = [row("a", "v1", "easy", "pass"), row("a", "v1", "hard", "fail"),
                row("b", "v1", "easy", "pass")]
        result = report(rows, "v1", ["easy", "hard"])
        self.assertFalse(result["comparisons"][0]["comparable"])
        self.assertEqual(result["needs_rerun"], ["b"])
        rows.append(row("b", "v1", "hard", "pass"))
        result = report(rows, "v1", ["easy", "hard"])
        self.assertTrue(result["comparisons"][0]["comparable"])
        self.assertEqual(result["needs_rerun"], [])

    def test_extra_case_does_not_require_rerun(self):
        rows = [row("a", "v2", "easy", "pass"), row("a", "v2", "hard", "fail"),
                row("a", "v2", "extra", "pass"), row("b", "v2", "easy", "pass"),
                row("b", "v2", "hard", "pass")]
        result = report(rows, "v2", ["easy", "hard"])
        self.assertEqual(result["needs_rerun"], [])
        self.assertFalse(result["comparisons"][0]["comparable"])
        self.assertEqual(result["history"], rows)

    def test_duplicate_never_overwrites_failure(self):
        with self.assertRaises(ValueError):
            report([row("a", "v1", "c", "fail"), row("a", "v1", "c", "pass")], "v1", ["c"])
