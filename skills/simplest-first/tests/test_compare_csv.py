import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "examples" / "compare_csv.py"
SPEC = importlib.util.spec_from_file_location("compare_csv", SCRIPT)
EXAMPLE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EXAMPLE)


class CompareCSVTests(unittest.TestCase):
    def test_fixture_has_exact_logical_fields(self):
        shortcut, standard = EXAMPLE.compare(EXAMPLE.FIXTURE)
        self.assertEqual([
            ["item", "note", "status"],
            ["paper", "blue, green", "ready"],
            ["lamp", "top\nshelf", ""],
        ], standard)
        self.assertEqual([
            ["item", "note", "status"],
            ["paper", '"blue', ' green"', "ready"],
            ["lamp", '"top'],
            ['shelf"', ""],
        ], shortcut)
        self.assertNotEqual(standard, shortcut)

    def test_simple_input_matches_both_routes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "plain.csv"
            path.write_text("item,note,status\npaper,blue,ready\n", encoding="utf-8")
            expected = [["item", "note", "status"], ["paper", "blue", "ready"]]
            self.assertEqual((expected, expected), EXAMPLE.compare(path))

    def test_changed_fixture_fails_the_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "changed.csv"
            path.write_bytes(EXAMPLE.FIXTURE.read_bytes().replace(b"ready", b"done"))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(1, EXAMPLE.main(path))

    def test_missing_negative_control_fails(self):
        # If both routes meet the same known answer, the exercise has not
        # demonstrated a failing shortcut and must not report success.
        with patch.object(EXAMPLE, "compare", return_value=(EXAMPLE.EXPECTED, EXAMPLE.EXPECTED)):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(1, EXAMPLE.main())

    def test_command_works_from_skill_folder(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT.relative_to(SKILL))],
            cwd=SKILL, capture_output=True, text=True, check=True,
        )
        self.assertIn("comma split: 4 rows (including header); matches expected: False", result.stdout)
        self.assertIn("csv.reader: 3 rows (including header); matches expected: True", result.stdout)
        self.assertEqual("", result.stderr)


if __name__ == "__main__":
    unittest.main()
