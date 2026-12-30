import unittest
from compare_sources import compare


def row(source, revision, *decisions):
    return dict(source=source, revision=revision, decisions=list(decisions))


class CompareTests(unittest.TestCase):
    def test_changes_only_affect_reviewed_decisions(self):
        before = [row("a", "r1", "d1"), row("b", "r1", "d2"),
                  row("c", "r1", "d3"), row("u", None, "d4")]
        after = [row("z", "r9", "new"), row("c", "r1"),
                 row("a", "r2"), row("u", None)]
        expected = dict(changed=["a"], missing=["b"], new=["z"], unknown=["u"],
                        affected_decisions=["d1", "d2", "d4"])
        self.assertEqual(compare(before, after), expected)
        self.assertEqual(compare(before[::-1], after[::-1]), expected)

    def test_identical_known_revisions(self):
        rows = [row("a", "1", "d1"), row("b", "2", "d2")]
        self.assertTrue(all(not value for value in compare(rows, rows[::-1]).values()))

    def test_duplicate_ids_rejected(self):
        rows = [row("a", "1"), row("a", "2")]
        for pair in ((rows, []), ([], rows)):
            with self.assertRaises(ValueError):
                compare(*pair)

    def test_unknown_observation(self):
        self.assertEqual(compare([row("a", "r1", "d1")], [row("a", None)])["unknown"], ["a"])
