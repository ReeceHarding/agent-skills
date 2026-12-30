from datetime import date
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from review_decisions import due_decisions, parse_date


def record(id_, review_on, status="active"):
    return dict(id=id_, choice="keep columns", evidence="fixture-v2",
                trigger="old client retires", review_on=review_on, status=status)


class ReviewTests(unittest.TestCase):
    def test_due_future_and_superseded(self):
        rows = [record("future", "2027-01-01"), record("due", "2026-12-30"),
                record("old", "2026-12-01", "superseded"),
                record("overdue", "2026-12-01")]
        self.assertEqual([r["id"] for r in due_decisions(rows, date(2026, 12, 30))],
                         ["overdue", "due"])

    def test_malformed_date(self):
        for value in ("2026-02-30", "20261230", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_date(value)
        with self.assertRaises(ValueError):
            due_decisions([record("bad", "2026-13-01")], date(2026, 12, 30))

    def test_cli_preserves_file_and_shows_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "decisions.json"
            original = json.dumps([record("due", "2026-12-30")])
            path.write_text(original, encoding="utf-8")
            output = subprocess.check_output([sys.executable, "review_decisions.py",
                                             str(path), "--as-of", "2026-12-30"], text=True)
            self.assertEqual(json.loads(output)[0]["trigger"], "old client retires")
            self.assertEqual(json.loads(output)[0]["evidence"], "fixture-v2")
            self.assertEqual(path.read_text(encoding="utf-8"), original)
