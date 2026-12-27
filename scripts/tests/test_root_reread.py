import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT_SCRIPT = os.path.join(REPO_ROOT, "reread.py")
SESSION = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"


class RootRereadEntryPoint(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "reread-gate hook is a no-op on Windows")
    def test_root_script_arms_blocks_and_releases_from_other_cwd(self):
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.path.join(tmp, "work")
            state = os.path.join(tmp, "state")
            os.mkdir(cwd)
            transcript = os.path.join(cwd, SESSION + ".jsonl")
            with open(transcript, "w", encoding="utf-8") as handle:
                handle.write(json.dumps({
                    "type": "user",
                    "timestamp": "2026-01-01T00:00:00Z",
                    "message": {"content": "keep root entry point working"},
                }) + "\n")
            env = {"PATH": os.environ["PATH"], "HOME": tmp, "REREAD_GATE_STATE": state}

            def send(event_name, **extra):
                payload = {
                    "hook_event_name": event_name,
                    "session_id": SESSION,
                    "cwd": cwd,
                    "transcript_path": transcript,
                    **extra,
                }
                return subprocess.run(
                    [sys.executable, ROOT_SCRIPT],
                    cwd=cwd,
                    env=env,
                    input=json.dumps(payload),
                    capture_output=True,
                    text=True,
                    timeout=30,
                )

            armed = send("SessionStart", source="compact")
            self.assertEqual(armed.returncode, 0)
            report = next(
                line.strip() for line in armed.stdout.splitlines() if line.strip().endswith(".md")
            )
            self.assertTrue(os.path.isfile(report))

            blocked = send("PreToolUse", tool_name="Edit", tool_input={"file_path": "/x.py"})
            self.assertEqual(blocked.returncode, 2)

            self.assertEqual(send("PreToolUse", tool_name="Read", tool_input={"file_path": report}).returncode, 0)
            self.assertEqual(send("PostToolUse", tool_name="Read", tool_input={"file_path": report}).returncode, 0)

            released = send("PreToolUse", tool_name="Edit", tool_input={"file_path": "/x.py"})
            self.assertEqual(released.returncode, 0)


if __name__ == "__main__":
    unittest.main()
