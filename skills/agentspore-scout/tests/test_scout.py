import json
import subprocess
import sys
import unittest
from pathlib import Path

ROW = dict(
    id="1",
    title="Play",
    repo_url="https://example.org",
    acceptance_criteria="Start demo",
    status="open",
    blocked=False,
)


def run(data):
    return subprocess.run(
        [sys.executable, "-I", Path(__file__).resolve().parents[1] / "scout.py"],
        input=data,
        capture_output=True,
    )


class TestPreview(unittest.TestCase):
    def test_filter(self):
        for bad in (
            None,
            {},
            "row",
            dict(ROW, status="closed"),
            dict(ROW, blocked=True),
            dict(ROW, blocked=None),
            dict(ROW, check_pr_number=1),
            dict(ROW, title=" "),
            dict(ROW, id=1),
        ):
            with self.subTest(bad=bad):
                res = run(json.dumps([bad] * 5 + [ROW]).encode())
                self.assertEqual((res.returncode, res.stdout), (0, b"[]\n"))

    def test_order(self):
        res = run(
            json.dumps(
                [
                    dict(ROW, id=i, check_pr_number=None)
                    for i in ("1", " 1", "3", "2", "4")
                ]
            ).encode()
        )
        self.assertEqual(res.returncode, 0)
        rows = json.loads(res.stdout)
        self.assertEqual([r["id"] for r in rows], ["1", "3", "2"])
        self.assertEqual(
            set(rows[0]), {"id", "title", "repo_url", "acceptance_criteria"}
        )

    def test_limit(self):
        data = b"[]" + b" " * 1048574
        self.assertEqual(run(data).returncode, 0)
        for raw in (data + b" ", b"{}", b"[", b"\xff", b"[" * 5000 + b"]" * 5000):
            with self.subTest(size=len(raw)):
                result = run(raw)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(b"Traceback", result.stderr)

    def test_fifth(self):
        result = run(json.dumps([None] * 4 + [ROW]).encode())
        self.assertEqual(json.loads(result.stdout)[0]["title"], "Play")

    def test_conflict_in_either_order(self):
        for hint in ({"blocked": True}, {"check_pr_number": 0}, {"check_pr_number": 2}):
            conflict = {"id": " 1 ", **hint}
            for rows in ([ROW, conflict], [conflict, ROW]):
                with self.subTest(rows=rows):
                    result = run(json.dumps(rows).encode())
                    self.assertEqual((result.returncode, result.stdout), (0, b"[]\n"))

    def test_conflict_in_fifth_but_not_sixth(self):
        rows: list[object] = [dict(ROW, id=i) for i in ("1", "2", "3", "4")]
        rows.extend(
            [dict(ROW, id=" 1 ", blocked=True), dict(ROW, id="2", check_pr_number=1)]
        )
        result = run(json.dumps(rows).encode())
        self.assertEqual(result.returncode, 0)
        self.assertEqual([r["id"] for r in json.loads(result.stdout)], ["2", "3", "4"])
