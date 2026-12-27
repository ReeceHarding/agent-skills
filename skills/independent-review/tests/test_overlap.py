import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "overlap.py")
EXAMPLE = os.path.join(ROOT, "examples", "shared-run.json")


def run(raw=None, path=None):
    command = [sys.executable, "-I", SCRIPT]
    if path:
        command.append(path)
    return subprocess.run(command, input=raw, capture_output=True, text=True)


def trail(gaps):
    return '{"result":{"id":"R"},"verifications":[],"gaps":[%s]}' % gaps


class NonJsonConstants(unittest.TestCase):
    def test_bare_constants_on_stdin_are_refused(self):
        for constant in ("NaN", "Infinity", "-Infinity"):
            done = run(trail(constant))
            self.assertEqual(done.returncode, 2, constant)
            self.assertEqual(done.stdout, "", constant)
            self.assertIn(constant.lstrip("-"), done.stderr)

    def test_bare_constant_in_a_file_is_refused(self):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False
        ) as handle:
            handle.write(trail("NaN"))
            path = handle.name
        try:
            done = run(path=path)
        finally:
            os.unlink(path)

        self.assertEqual(done.returncode, 2)
        self.assertEqual(done.stdout, "")
        self.assertIn("NaN", done.stderr)

    def test_quoted_constant_names_are_valid_json(self):
        done = run(trail('"NaN", "Infinity", "-Infinity"'))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(
            json.loads(done.stdout)["reported_gap_count"], 3
        )

    def test_bundled_example_still_works(self):
        done = run(path=EXAMPLE)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(
            json.loads(done.stdout)["result_id"], "RES-0001"
        )


class InvalidEvidenceInputs(unittest.TestCase):
    def test_duplicate_nested_json_keys_are_refused(self):
        raw = """
        {
            "result": {"id": "R"},
            "verifications": [
                {
                    "id": "VER-A",
                    "verifier": "reviewer",
                    "evidence": {
                        "ci_run": "run-1",
                        "ci_run": "run-2"
                    }
                }
            ],
            "gaps": []
        }
        """

        done = run(raw)

        self.assertEqual(done.returncode, 2)
        self.assertEqual(done.stdout, "")
        self.assertIn("duplicate key", done.stderr)
        self.assertIn("ci_run", done.stderr)

    def test_duplicate_verification_ids_are_refused(self):
        def payload(second_id):
            return json.dumps({
                "result": {"id": "R"},
                "verifications": [
                    {
                        "id": "VER-A",
                        "verifier": "reviewer-one",
                        "evidence": {
                            "ci_run": "suite-1/run-42"
                        }
                    },
                    {
                        "id": second_id,
                        "verifier": "reviewer-two",
                        "evidence": {
                            "ci_run": "suite-1/run-42"
                        }
                    }
                ],
                "gaps": []
            })

        # First verify that distinct IDs are accepted.
        valid = run(payload("VER-B"))

        self.assertEqual(valid.returncode, 0, valid.stderr)

        valid_groups = json.loads(valid.stdout)["repeated_references"]

        ci_run_group = next(
            group for group in valid_groups
            if group["field"] == "ci_run"
        )

        self.assertEqual(
            ci_run_group["records"],
            ["VER-A", "VER-B"]
        )

        # Now verify that duplicate IDs are rejected.
        invalid = run(payload("VER-A"))

        self.assertEqual(invalid.returncode, 2)
        self.assertEqual(invalid.stdout, "")
        self.assertIn("duplicate verification", invalid.stderr)
        self.assertIn("VER-A", invalid.stderr)


class OverlapGroups(unittest.TestCase):
    def test_overlapping_evidence_stays_in_separate_groups(self):
        records = [
            {
                "id": "VER-A",
                "verifier": "shared-verifier",
                "evidence": {}
            },
            {
                "id": "VER-B",
                "verifier": "shared-verifier",
                "evidence": {
                    "ci_run": "suite-1/run-42"
                },
            },
            {
                "id": "VER-C",
                "verifier": "other-verifier",
                "evidence": {
                    "ci_run": "suite-1/run-42"
                },
            },
        ]

        expected = [
            {
                "field": "ci_run",
                "records": ["VER-B", "VER-C"]
            },
            {
                "field": "verifier",
                "records": ["VER-A", "VER-B"]
            },
        ]

        for ordered in (records, list(reversed(records))):
            payload = json.dumps({
                "result": {"id": "RES-1"},
                "verifications": ordered,
                "gaps": []
            })

            done = run(payload)

            self.assertEqual(done.returncode, 0, done.stderr)

            groups = json.loads(done.stdout)["repeated_references"]

            self.assertEqual(groups, expected)


if __name__ == "__main__":
    unittest.main()