"""Exercise the real shell runner against a disposable synthetic skill tree."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class TestRunner(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        scripts = self.root / "scripts"
        scripts.mkdir()
        for name in ("test.sh", "check_skills.py"):
            shutil.copyfile(ROOT / "scripts" / name, scripts / name)
        (self.root / "skills").mkdir()

    def skill(self, name):
        skill = self.root / "skills" / name
        skill.mkdir()
        (skill / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Synthetic skill\nwhy: Test discovery\n---\n\nDo the thing.\n",
            encoding="utf-8",
        )
        return skill

    def run_script(self, path=None):
        return subprocess.run(
            ["sh", "scripts/test.sh"], cwd=self.root,
            env={
                "PATH": os.environ["PATH"] if path is None else path, "HOME": str(self.root),
                "PYTHON": sys.executable, "PYTHONDONTWRITEBYTECODE": "1",
            }, capture_output=True, text=True, timeout=30,
        )

    def test_inherited_cdpath_cannot_select_another_checkout(self):
        # Both trees have the same checkout/skill names and runnable tests.
        # A successful run alone cannot tell us which tree was actually tested.
        roots = {
            "actual": self.root / "real" / "checkout",
            "decoy": self.root / "decoys" / "checkout",
        }
        for name, root in roots.items():
            shutil.copytree(self.root / "scripts", root / "scripts")
            skill = root / "skills" / "identity"
            tests = skill / "tests"
            tests.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\nname: identity\ndescription: Synthetic skill\n"
                "why: Test checkout selection\n---\n\nDo the thing.\n",
                encoding="utf-8",
            )
            (tests / "__init__.py").touch()
            (tests / "test_identity.py").write_text(
                "import unittest\nclass Identity(unittest.TestCase):\n"
                "    def test_identity(self):\n"
                f"        print({name!r} + '-checkout-test')\n",
                encoding="utf-8",
            )

        actual, decoy = roots["actual"], roots["decoy"]
        invocations = (
            (actual, "scripts/test.sh", decoy),
            (actual.parent, "checkout/scripts/test.sh", decoy.parent),
            (actual.parent, str(actual / "scripts/test.sh"), decoy),
        )
        for cwd, script, cdpath in invocations:
            with self.subTest(script=script, cwd=cwd):
                result = subprocess.run(
                    ["sh", script], cwd=cwd,
                    env={
                        "PATH": os.environ["PATH"], "HOME": str(self.root),
                        "PYTHON": sys.executable, "PYTHONDONTWRITEBYTECODE": "1",
                        "CDPATH": str(cdpath),
                    }, capture_output=True, text=True, timeout=30,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("actual-checkout-test", result.stdout)
                self.assertNotIn("decoy-checkout-test", result.stdout)
                self.assertIn("Ran 1 test", result.stderr)

    def test_nested_failure_reaches_exit_status_and_passing_test_runs(self):
        skill = self.skill("nested-only")
        nested = skill / "tests" / "parser"
        nested.mkdir(parents=True)
        (skill / "tests" / "__init__.py").touch()
        (nested / "__init__.py").touch()
        test = nested / "test_sample.py"
        prefix = "import unittest\nclass Sample(unittest.TestCase):\n    def test_nested(self):\n"
        test.write_text(prefix + "        self.fail('synthetic nested failure')\n",
                        encoding="utf-8")
        failed = self.run_script()
        self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
        self.assertIn("== skills/nested-only", failed.stdout)
        self.assertIn("synthetic nested failure", failed.stderr)
        self.assertIn("Ran 1 test", failed.stderr)

        test.write_text(prefix + "        self.assertTrue(True)\n", encoding="utf-8")
        passed = self.run_script()
        self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
        self.assertIn("== skills/nested-only", passed.stdout)
        self.assertIn("Ran 1 test", passed.stderr)
        self.assertIn("OK", passed.stderr)

    def test_optional_and_empty_test_directories_are_skipped(self):
        self.skill("no-tests")
        (self.skill("empty-tests") / "tests").mkdir()
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("skills: shape ok", result.stdout)
        self.assertNotIn("==", result.stdout)

    def test_top_level_test_still_runs(self):
        tests = self.skill("top-level") / "tests"
        tests.mkdir()
        (tests / "__init__.py").touch()
        (tests / "test_basic.py").write_text(
            "import unittest\nclass Basic(unittest.TestCase):\n"
            "    def test_ok(self):\n        self.assertTrue(True)\n",
            encoding="utf-8",
        )
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("== skills/top-level", result.stdout)
        self.assertIn("Ran 1 test", result.stderr)

    def test_symlinked_top_level_test_still_runs(self):
        skill = self.skill("linked-test")
        tests = skill / "tests"
        tests.mkdir()
        (tests / "__init__.py").touch()
        target = skill / "basic.py"
        target.write_text(
            "import unittest\nclass Basic(unittest.TestCase):\n"
            "    def test_ok(self):\n        self.assertTrue(True)\n",
            encoding="utf-8",
        )
        (tests / "test_basic.py").symlink_to(target)
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("== skills/linked-test", result.stdout)
        self.assertIn("Ran 1 test", result.stderr)

    def test_file_discovery_error_is_not_a_successful_skip(self):
        (self.skill("scan-error") / "tests").mkdir()
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        find = bin_dir / "find"
        find.write_text("#!/bin/sh\nprintf 'synthetic find error\\n' >&2\nexit 1\n",
                        encoding="utf-8")
        find.chmod(0o700)
        result = self.run_script(str(bin_dir) + os.pathsep + os.environ["PATH"])
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("synthetic find error", result.stderr)
        self.assertNotIn("== skills/scan-error", result.stdout)

    def test_nested_missing_package_marker_fails_before_discovery(self):
        skill = self.skill("unmarked-nested")
        tests = skill / "tests"
        nested = tests / "parser"
        nested.mkdir(parents=True)
        (tests / "__init__.py").touch()
        (nested / "test_sample.py").write_text(
            "import unittest\nclass Sample(unittest.TestCase):\n"
            "    def test_nested(self):\n        self.fail('hidden failure')\n",
            encoding="utf-8",
        )
        result = self.run_script()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("test discovery: missing package marker "
                      "skills/unmarked-nested/tests/parser/__init__.py", result.stderr)
        self.assertNotIn("== skills/unmarked-nested", result.stdout)
        # A passing top-level test must not hide an unmarked nested test.
        (tests / "test_top.py").write_text(
            "import unittest\nclass Top(unittest.TestCase):\n"
            "    def test_ok(self):\n        self.assertTrue(True)\n",
            encoding="utf-8",
        )
        mixed = self.run_script()
        self.assertEqual(mixed.returncode, 1, mixed.stdout + mixed.stderr)
        self.assertIn("test discovery: missing package marker "
                      "skills/unmarked-nested/tests/parser/__init__.py", mixed.stderr)
        (nested / "__init__.py").touch()
        (nested / "test_sample.py").write_text(
            "import unittest\nclass Sample(unittest.TestCase):\n"
            "    def test_nested(self):\n        self.assertTrue(True)\n",
            encoding="utf-8",
        )
        repaired = self.run_script()
        self.assertEqual(repaired.returncode, 0, repaired.stdout + repaired.stderr)
        self.assertIn("Ran 2 tests", repaired.stderr)

    def test_missing_tests_root_marker_fails_before_discovery(self):
        tests = self.skill("unmarked-root") / "tests"
        tests.mkdir()
        (tests / "test_sample.py").write_text(
            "import unittest\nclass Sample(unittest.TestCase):\n"
            "    def test_ok(self):\n        self.assertTrue(True)\n",
            encoding="utf-8",
        )
        result = self.run_script()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("test discovery: missing package marker "
                      "skills/unmarked-root/tests/__init__.py", result.stderr)
        self.assertNotIn("== skills/unmarked-root", result.stdout)

    def test_symlinked_tests_directory_is_discovered(self):
        skill = self.skill("linked-root")
        real_tests = skill / "real-tests"
        real_tests.mkdir()
        (real_tests / "__init__.py").touch()
        (skill / "tests").symlink_to(real_tests, target_is_directory=True)
        test = real_tests / "test_linked.py"
        prefix = "import unittest\nclass Linked(unittest.TestCase):\n    def test_linked(self):\n"
        test.write_text(prefix + "        self.fail('synthetic linked-root failure')\n",
                        encoding="utf-8")
        failed = self.run_script()
        self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
        self.assertIn("== skills/linked-root", failed.stdout)
        self.assertIn("synthetic linked-root failure", failed.stderr)
        self.assertIn("Ran 1 test", failed.stderr)

        test.write_text(prefix + "        self.assertTrue(True)\n", encoding="utf-8")
        passed = self.run_script()
        self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
        self.assertIn("== skills/linked-root", passed.stdout)
        self.assertIn("Ran 1 test", passed.stderr)

    def test_symlinked_nested_package_is_discovered(self):
        skill = self.skill("linked-package")
        tests = skill / "tests"
        tests.mkdir()
        (tests / "__init__.py").touch()
        real = skill / "real-package"
        real.mkdir()
        (tests / "parser").symlink_to(real, target_is_directory=True)
        test = real / "test_sample.py"
        prefix = "import unittest\nclass Linked(unittest.TestCase):\n    def test_linked(self):\n"
        test.write_text(prefix + "        self.fail('synthetic linked-package failure')\n",
                        encoding="utf-8")

        unmarked = self.run_script()
        self.assertEqual(unmarked.returncode, 1, unmarked.stdout + unmarked.stderr)
        self.assertIn("test discovery: missing package marker "
                      "skills/linked-package/tests/parser/__init__.py", unmarked.stderr)
        self.assertNotIn("== skills/linked-package", unmarked.stdout)

        (real / "__init__.py").touch()
        failed = self.run_script()
        self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
        self.assertIn("== skills/linked-package", failed.stdout)
        self.assertIn("synthetic linked-package failure", failed.stderr)
        self.assertIn("Ran 1 test", failed.stderr)

        test.write_text(prefix + "        self.assertTrue(True)\n", encoding="utf-8")
        passed = self.run_script()
        self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
        self.assertIn("== skills/linked-package", passed.stdout)
        self.assertIn("Ran 1 test", passed.stderr)

    def test_relative_python_with_space_absolute_and_default(self):
        skill = self.skill("interp-check")
        tests = skill / "tests"
        tests.mkdir()
        (tests / "__init__.py").touch()
        test_file = tests / "test_interp.py"
        test_file.write_text(
            "import unittest\nclass Ok(unittest.TestCase):\n"
            "    def test_ok(self):\n        self.assertTrue(True)\n",
            encoding="utf-8",
        )
        log = self.root / "calls.log"
        # Relative path containing a space
        venv_dir = self.root / "my venv"
        venv_dir.mkdir()
        wrapper = venv_dir / "py"
        wrapper.write_text(
            f'#!/bin/sh\nprintf "%s\\n" "$PWD|$*" >> "{log}"\nexec "{sys.executable}" "$@"\n',
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        res = subprocess.run(
            ["sh", "scripts/test.sh"], cwd=self.root,
            env={"PATH": os.environ["PATH"], "HOME": str(self.root),
                 "PYTHON": "./my venv/py", "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        lines = log.read_text(encoding="utf-8").splitlines()
        self.assertTrue(any("check_skills.py" in line for line in lines), lines)
        self.assertTrue(any("interp-check" in line for line in lines), lines)

        # Absolute path still works and propagates test failures
        test_file.write_text(
            "import unittest\nclass Bad(unittest.TestCase):\n"
            "    def test_bad(self):\n        self.fail('relative-interp-failure')\n",
            encoding="utf-8",
        )
        failed = subprocess.run(
            ["sh", "scripts/test.sh"], cwd=self.root,
            env={"PATH": os.environ["PATH"], "HOME": str(self.root),
                 "PYTHON": str(wrapper), "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
        self.assertIn("relative-interp-failure", failed.stderr)

        # Default command (PYTHON unset) uses bare python3 from PATH
        test_file.write_text(
            "import unittest\nclass Ok(unittest.TestCase):\n"
            "    def test_ok(self):\n        self.assertTrue(True)\n",
            encoding="utf-8",
        )
        bin_dir = self.root / "fake-bin"
        bin_dir.mkdir()
        default_log = self.root / "default.log"
        fake_py3 = bin_dir / "python3"
        fake_py3.write_text(
            f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{default_log}"\nexec "{sys.executable}" "$@"\n',
            encoding="utf-8",
        )
        fake_py3.chmod(0o755)
        default_res = subprocess.run(
            ["sh", "scripts/test.sh"], cwd=self.root,
            env={"PATH": str(bin_dir) + os.pathsep + os.environ["PATH"],
                 "HOME": str(self.root), "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(default_res.returncode, 0, default_res.stdout + default_res.stderr)
        default_lines = default_log.read_text(encoding="utf-8").splitlines()
        self.assertTrue(any("check_skills.py" in line for line in default_lines), default_lines)
