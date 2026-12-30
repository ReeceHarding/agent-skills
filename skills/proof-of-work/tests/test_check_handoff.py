import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from check_handoff import check


def task(outcome="rows", target="table", revision="r2"):
    return dict(outcome=outcome, target=target, revision=revision)


def observation(*covers, stage="verified", label="read"):
    return dict(id=label, stage=stage, covers=list(covers))


class HandoffTests(unittest.TestCase):
    def test_shared_result_covers_only_the_named_combinations(self):
        tasks = [task(), task("labels", "chart"), task("labels"), task(target="chart")]
        result = check(tasks, [observation(*tasks[:2])])
        self.assertEqual([r["status"] for r in result], ["verified", "verified", "missing", "missing"])
        self.assertEqual([r["evidence"] for r in result], [["read"], ["read"], [], []])

    def test_current_attempt_and_old_verification_are_both_visible(self):
        old = observation(task(revision="r1"), label="old")
        now = observation(task(), label="now", stage="attempt")
        for records in ([old, now], [now, old]):
            row, = check([task()], records)
            self.assertEqual(row["status"], "attempt_only")
            self.assertEqual(row["evidence"], ["now"])
            self.assertEqual(row["other_revisions"], [{"id": "old", "stage": "verified", "revision": "r1"}])

    def test_receipts_and_preparation_do_not_verify_a_result(self):
        for stage in ("preparation", "receipt", "attempt"):
            row, = check([task()], [observation(task(), stage=stage)])
            self.assertEqual(row["status"], stage + "_only")

    def test_verified_result_survives_a_weaker_record_in_either_order(self):
        read = observation(task())
        sent = observation(task(), stage="receipt", label="sent")
        for records in ([read, sent], [sent, read]):
            row, = check([task()], records)
            self.assertEqual((row["status"], row["evidence"]), ("verified", ["read"]))

    def test_missing_and_invalid_inputs_do_not_pass(self):
        self.assertEqual(check([task()], [])[0]["status"], "missing")
        good = observation(task())
        for tasks, records in [
            ([], []), ([task(), task()], []), ([task(revision=None)], []),
            ([task()], [good, good]), ([task()], [observation()]),
            ([task()], [observation(task(), stage="complete")]),
            ([task()], [observation(task(target=" "))]),
            ([task()], [observation(task(), task())]),
        ]:
            with self.subTest(tasks=tasks, records=records), self.assertRaises(ValueError):
                check(tasks, records)

    def test_read_only_cli(self):
        folder = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "tasks.json", Path(tmp) / "observations.json"
            for path in (a, b):
                path.write_bytes((folder / "examples" / path.name).read_bytes())
            command = [sys.executable, str(folder / "check_handoff.py"), str(a), str(b)]
            before = (a.read_bytes(), b.read_bytes())
            done = subprocess.run(command, cwd=tmp, capture_output=True, text=True)
            self.assertEqual(done.returncode, 1, done.stderr)
            self.assertEqual([row["status"] for row in json.loads(done.stdout)],
                             ["verified", "verified", "attempt_only", "revision_mismatch", "missing"])
            self.assertEqual(before, (a.read_bytes(), b.read_bytes()))
            self.assertEqual(set(Path(tmp).iterdir()), {a, b})

            b.write_text(json.dumps([observation(*json.loads(a.read_bytes()))]), encoding="utf-8")
            rows = json.loads(subprocess.check_output(command, cwd=tmp))
            self.assertEqual([r["status"] for r in rows], ["verified"] * 5)

            b.write_text('[{"stage":"receipt","stage":"verified"}]', encoding="utf-8")
            bad = subprocess.run(command, cwd=tmp, capture_output=True, text=True)
            self.assertEqual(bad.returncode, 2)
            self.assertEqual(bad.stdout, "")
            self.assertIn("duplicate", bad.stderr)
