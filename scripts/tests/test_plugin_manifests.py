import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "check_skills.py")


class PluginManifests(unittest.TestCase):
    def run_check(self, root):
        return subprocess.run([sys.executable, SCRIPT, root], capture_output=True, text=True)

    def write_skill(self, root, name="demo-skill"):
        folder = os.path.join(root, name)
        os.mkdir(folder)
        with open(os.path.join(folder, "SKILL.md"), "w", encoding="utf-8") as handle:
            handle.write(f"---\nname: {name}\ndescription: Demo.\nwhy: Tests.\n---\n\nRun it.\n")

    def write_plugin(self, root, name, raw):
        plugin_dir = os.path.join(root, name, ".claude-plugin")
        os.makedirs(plugin_dir)
        with open(os.path.join(plugin_dir, "plugin.json"), "w", encoding="utf-8") as handle:
            handle.write(raw)

    def test_broken_plugin_manifest_fails_and_names_file(self):
        with tempfile.TemporaryDirectory() as root:
            self.write_skill(root)
            self.write_plugin(root, "valid-plugin", json.dumps({"name": "valid-plugin", "description": "Works."}))
            self.write_plugin(root, "broken-plugin", "{not valid json")
            result = self.run_check(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("broken-plugin: .claude-plugin/plugin.json", result.stderr)
            self.assertNotIn("valid-plugin", result.stderr)
            self.assertNotIn("demo-skill", result.stderr)

    def test_valid_plugin_and_skill_pass(self):
        with tempfile.TemporaryDirectory() as root:
            self.write_skill(root)
            self.write_plugin(root, "valid-plugin", json.dumps({"name": "valid-plugin", "description": "Works."}))
            result = self.run_check(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("skills: shape ok", result.stdout)

    def test_missing_name_or_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as root:
            self.write_plugin(root, "my-plugin", json.dumps({"name": "other", "description": ""}))
            result = self.run_check(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("my-plugin: .claude-plugin/plugin.json", result.stderr)
            self.assertIn("must match folder name", result.stderr)
            self.assertIn("description", result.stderr)


if __name__ == "__main__":
    unittest.main()
