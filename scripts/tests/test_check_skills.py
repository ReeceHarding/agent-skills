import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "check_skills.py")
GOOD = "---\nname: my-skill\ndescription: Use when testing.\nwhy: It saves a step.\n---\n\nDo the thing.\n"


class CheckSkills(unittest.TestCase):
    def check(self, text, folder="my-skill", filename="SKILL.md"):
        with tempfile.TemporaryDirectory() as root:
            os.mkdir(os.path.join(root, folder))
            with open(os.path.join(root, folder, filename), "w", encoding="utf-8") as handle:
                handle.write(text)
            return subprocess.run([sys.executable, SCRIPT, root], capture_output=True, text=True)

    def test_a_minimal_skill_passes(self):
        self.assertEqual(self.check(GOOD).returncode, 0)

    def test_folded_and_quoted_values_and_crlf_pass(self):
        text = '---\r\nname: "my-skill"\r\ndescription: >-\r\n  Use when\r\n  testing.\r\nwhy: It helps.\r\n---\r\n\r\nDo the thing.\r\n'
        self.assertEqual(self.check(text).returncode, 0)

    def test_name_length(self):
        name = "a" * 64
        self.assertEqual(self.check(GOOD.replace("my-skill", name), folder=name).returncode, 0)
        name += "a"
        result = self.check(GOOD.replace("my-skill", name), folder=name)
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"{name}: name must be at most 64 characters", result.stderr)

    def test_long_name_in_short_folder_reports_both_problems(self):
        declared = "b" * 65
        result = self.check(GOOD.replace("my-skill", declared), folder="my-skill")
        self.assertEqual(result.returncode, 1)
        self.assertIn("name must be at most 64 characters", result.stderr)
        self.assertIn("must match the folder name", result.stderr)

    def test_folded_description_length(self):
        # Folding adds one space between the two lines.
        description = ">-\n  " + "é" * 512 + "\n  " + "b" * 511
        text = GOOD.replace("Use when testing.", description)
        self.assertEqual(self.check(text).returncode, 0)
        result = self.check(GOOD.replace("Use when testing.", description + "b"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("my-skill: description must be at most 1024 characters", result.stderr)

    def test_compatibility_length(self):
        self.assertEqual(self.check(GOOD).returncode, 0)
        at_limit = GOOD.replace("why:", "compatibility: " + "é" * 500 + "\nwhy:")
        self.assertEqual(self.check(at_limit).returncode, 0)
        over_limit = GOOD.replace("why:", "compatibility: " + "é" * 501 + "\nwhy:")
        result = self.check(over_limit)
        self.assertEqual(result.returncode, 1)
        self.assertIn("my-skill: compatibility must be at most 500 characters", result.stderr)

    def test_each_required_key(self):
        for key in ("name", "description", "why"):
            text = "\n".join(line for line in GOOD.splitlines() if not line.startswith(key + ":"))
            result = self.check(text)
            self.assertEqual(result.returncode, 1, key)
            self.assertIn(f"missing '{key}:'", result.stderr)

    def test_duplicate_required_keys(self):
        text = "---\nname: wrong\nname: demo\ndescription: Use when testing.\nwhy: It saves a step.\n---\n"
        result = self.check(text, folder="demo")
        self.assertEqual(result.returncode, 1)
        self.assertIn("demo:", result.stderr)
        self.assertIn("name", result.stderr)
        self.assertIn("line 3", result.stderr)

        same = "---\nname: demo\ndescription: Use when testing.\nwhy: It helps.\nwhy: It helps.\n---\n"
        result = self.check(same, folder="demo")
        self.assertEqual(result.returncode, 1)
        self.assertIn("demo:", result.stderr)
        self.assertIn("why", result.stderr)
        self.assertIn("line 5", result.stderr)

        control = "---\nname: demo\ndescription: >-\n  Use when testing.\n  name: inner\nwhy: It helps.\n---\n\nDo the thing.\n"
        self.assertEqual(self.check(control, folder="demo").returncode, 0)

    def test_blank_required_value_and_empty_body_fail(self):
        blank = '---\nname: my-skill\ndescription: "   "\nwhy: It helps.\n---\n\nDo the thing.\n'
        result = self.check(blank)
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing 'description:'", result.stderr)

        empty_body = "---\nname: my-skill\ndescription: Use when testing.\nwhy: It helps.\n---\n   \n"
        result = self.check(empty_body)
        self.assertEqual(result.returncode, 1)
        self.assertIn("instructions below the closing ---", result.stderr)

    def test_bad_shapes(self):
        self.assertEqual(self.check("no block here").returncode, 1)
        self.assertEqual(self.check(GOOD[:40]).returncode, 1)
        self.assertEqual(self.check(GOOD, filename="skill.txt").returncode, 1)
        self.assertEqual(self.check(GOOD, folder="other-name").returncode, 1)
        self.assertEqual(self.check(GOOD.replace("my-skill", "My Skill"), folder="My Skill").returncode, 1)

    def test_missing_and_non_directory_roots(self):
        with tempfile.TemporaryDirectory() as root:
            missing = os.path.join(root, "missing-folder")
            result = subprocess.run([sys.executable, SCRIPT, missing], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertIn(missing, result.stderr)
            self.assertNotIn("Traceback", result.stderr)

            plain = os.path.join(root, "README.md")
            with open(plain, "w", encoding="utf-8") as handle:
                handle.write("not a folder\n")
            result = subprocess.run([sys.executable, SCRIPT, plain], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertIn(plain, result.stderr)
            self.assertNotIn("Traceback", result.stderr)

            valid_dir = os.path.join(root, "valid-skills")
            os.mkdir(valid_dir)
            result = subprocess.run([sys.executable, SCRIPT, valid_dir], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn("skills: shape ok", result.stdout)
            self.assertEqual(result.stderr, "")

    def test_private_home_folder_paths_fail_and_placeholders_pass(self):
        for path in ("/Users/alice/notes.md", "/home/bob/.config/app", "file:///Users/alice/"):
            result = self.check(GOOD + f"\nRead {path}\n")
            self.assertEqual(result.returncode, 1, path)
            self.assertIn("SKILL.md:9", result.stderr)
            self.assertIn("home folder path", result.stderr)

        for ok in (
            "/Users/<name>/notes.md",
            "/home/<user>/.config/app",
            "https://example.com/home/docs/",
            "src/home/components/Button.tsx",
        ):
            result = self.check(GOOD + f"\nRead {ok}\n")
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
