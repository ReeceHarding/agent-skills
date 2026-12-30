import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from check_rollback import compare


class RollbackTests(unittest.TestCase):
    def test_three_way(self):
        before = {"removed": None, "shared": 1, "restored": "a", "unchanged": 3}
        applied = {"added": 2, "shared": 2, "restored": "b", "unchanged": 3}
        current = {"added": 2, "shared": 7, "restored": "a", "unchanged": 4, "other": 8}
        expected = {"restorable": ["added", "removed"], "conflicts": ["shared"],
                    "already_restored": ["restored"]}
        self.assertEqual(compare(before, applied, current), expected)

    def test_missing_and_null_are_distinct(self):
        self.assertEqual(compare({}, {"x": None}, {})["already_restored"], ["x"])
        self.assertEqual(compare({"x": None}, {}, {"x": 1})["conflicts"], ["x"])
        self.assertEqual(compare({"x": True}, {"x": 1}, {"x": 1})["restorable"], ["x"])

    def test_read_only_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = [Path(directory) / (str(i) + ".json") for i in range(3)]
            originals = [json.dumps(v) for v in ({}, {"x": 1}, {"x": 1})]
            for path, content in zip(paths, originals):
                path.write_text(content, encoding="utf-8")
            output = subprocess.check_output([sys.executable, "check_rollback.py",
                                             *map(str, paths)], text=True)
            self.assertEqual(json.loads(output)["restorable"], ["x"])
            self.assertEqual([p.read_text(encoding="utf-8") for p in paths], originals)

    def test_nested_settings_rejected(self):
        with self.assertRaises(ValueError):
            compare({"x": {}}, {}, {})
