import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export_skill.py")


class ExportSkill(unittest.TestCase):
    def make_skill(self, root, name="demo-skill", frontmatter=None):
        folder = os.path.join(root, name)
        os.makedirs(os.path.join(folder, "examples"))
        fm = frontmatter or (
            "---\nname: demo-skill\ndescription: Demo.\nwhy: Saves time.\n"
            "source: https://example.com/skill\n---\n"
        )
        with open(os.path.join(folder, "SKILL.md"), "w", encoding="utf-8") as handle:
            handle.write(fm + "\nRun the steps.\n")
        with open(os.path.join(folder, "LICENSE"), "w", encoding="utf-8") as handle:
            handle.write("MIT\n")
        with open(os.path.join(folder, "examples", "sample.txt"), "w", encoding="utf-8") as handle:
            handle.write("ok\n")
        return folder

    def run_export(self, src, dst):
        return subprocess.run([sys.executable, SCRIPT, src, dst], capture_output=True, text=True)

    def test_ordinary_export_moves_why_and_preserves_source_and_files(self):
        with tempfile.TemporaryDirectory() as root:
            src = self.make_skill(root)
            dst = os.path.join(root, "out-skill")
            res = self.run_export(src, dst)
            self.assertEqual(res.returncode, 0, res.stderr)

            with open(os.path.join(src, "SKILL.md"), encoding="utf-8") as handle:
                orig = handle.read()
            self.assertIn("\nwhy: Saves time.\n", orig)

            with open(os.path.join(dst, "SKILL.md"), encoding="utf-8") as handle:
                exported = handle.read()
            self.assertNotIn("\nwhy: Saves time.\n", exported)
            self.assertIn("metadata:\n", exported)
            self.assertIn("  why: Saves time.\n", exported)
            self.assertIn("  source: https://example.com/skill\n", exported)
            self.assertTrue(os.path.isfile(os.path.join(dst, "LICENSE")))
            self.assertTrue(os.path.isfile(os.path.join(dst, "examples", "sample.txt")))

    def test_existing_metadata_is_preserved_and_conflict_refused(self):
        with tempfile.TemporaryDirectory() as root:
            fm_ok = (
                "---\nname: demo-skill\ndescription: Demo.\nwhy: Saves time.\n"
                "metadata:\n  author: Tester\n---\n"
            )
            src_ok = self.make_skill(root, name="ok-skill", frontmatter=fm_ok)
            dst_ok = os.path.join(root, "ok-out")
            res_ok = self.run_export(src_ok, dst_ok)
            self.assertEqual(res_ok.returncode, 0, res_ok.stderr)
            with open(os.path.join(dst_ok, "SKILL.md"), encoding="utf-8") as handle:
                exported = handle.read()
            self.assertIn("  author: Tester\n", exported)
            self.assertIn("  why: Saves time.\n", exported)

            fm_bad = (
                "---\nname: demo-skill\ndescription: Demo.\nwhy: Saves time.\n"
                "metadata:\n  why: Different value\n---\n"
            )
            src_bad = self.make_skill(root, name="bad-skill", frontmatter=fm_bad)
            dst_bad = os.path.join(root, "bad-out")
            res_bad = self.run_export(src_bad, dst_bad)
            self.assertEqual(res_bad.returncode, 1)
            self.assertIn("conflicting metadata", res_bad.stderr)
            self.assertFalse(os.path.exists(dst_bad))

    def test_existing_destination_is_refused(self):
        with tempfile.TemporaryDirectory() as root:
            src = self.make_skill(root)
            dst = os.path.join(root, "existing")
            os.mkdir(dst)
            res = self.run_export(src, dst)
            self.assertEqual(res.returncode, 1)
            self.assertIn("already exists", res.stderr)


if __name__ == "__main__":
    unittest.main()
