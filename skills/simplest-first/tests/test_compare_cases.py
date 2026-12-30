import unittest
from compare_cases import compare


def row(case, result):
    return dict(case=case, result=result)


class CasesTests(unittest.TestCase):
    def test_skipped_hard_case(self):
        left = [row("easy", "pass"), row("hard", "fail")]
        right = [row("easy", "pass"), row("other", "pass")]
        result = compare(["easy", "hard"], left, right)
        self.assertEqual(result["missing_right"], ["hard"])
        self.assertEqual(result["extra_right"], ["other"])
        self.assertEqual(result["mismatches"], [])
        self.assertFalse(result["complete_tie"])

    def test_tie(self):
        rows = [row("easy", {"a": 1, "b": 2}), row("hard", None)]
        self.assertTrue(compare(["easy", "hard"], rows, rows[::-1])["complete_tie"])
        self.assertFalse(compare([], [], [])["complete_tie"])

    def test_different_result(self):
        result = compare(["a"], [row("a", True)], [row("a", 1)])
        self.assertEqual(result["mismatches"], ["a"])
        self.assertFalse(result["complete_tie"])

    def test_duplicates_rejected(self):
        duplicate = [row("a", 1), row("a", 2)]
        for args in ((["a", "a"], [], []), (["a"], duplicate, []), (["a"], [], duplicate)):
            with self.assertRaises(ValueError):
                compare(*args)
