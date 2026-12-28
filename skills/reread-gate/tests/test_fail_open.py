import os
import unittest

from tests.support import HookCase, user


class FailOpen(HookCase):
    def marker(self, text):
        os.makedirs(os.path.dirname(self.state_file(".json")), exist_ok=True)
        with open(self.state_file(".json"), "w") as handle:
            handle.write(text)

    def test_garbage_on_stdin(self):
        for raw in ("", "not json", "[1,2]", "null", '{"session_id": 5}', "\x00\x01"):
            self.assertEqual(self.hook("PreToolUse", raw=raw).returncode, 0, repr(raw))

    def test_missing_or_empty_transcript_does_not_arm(self):
        for path in ("", "/no/such.jsonl", self.dir):
            self.assertEqual(self.compact(transcript_path=path).returncode, 0, path)
            self.assertEqual(self.edit().returncode, 0, path)
        self.write_transcript([])
        self.compact()
        self.assertEqual(self.edit().returncode, 0)

    def test_malformed_records_are_skipped_without_losing_neighbors(self):
        self.write_transcript([user("first"), {"type": "user", "message": 42}, user("last")])
        self.assertEqual(self.compact().returncode, 0)
        with open(self.report(), encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("first", text)
        self.assertIn("last", text)
        self.assertEqual(self.edit().returncode, 2)

        # Bad tool input / non-string tool name alongside valid text and tool call should be skipped.
        mixed = {
            "type": "assistant",
            "timestamp": "2026-01-01T00:00:01Z",
            "message": {
                "content": [
                    {"type": "text", "text": "checking files"},
                    {"type": "tool_use", "name": [], "input": {}},
                    {"type": "tool_use", "name": "Read", "input": "not-a-dict"},
                    {"type": "tool_use", "name": "Edit", "input": {"file_path": "/a.py"}},
                ]
            },
        }
        self.write_transcript([mixed, user("after")])
        self.assertEqual(self.compact().returncode, 0)
        with open(self.report(), encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("checking files", text)
        self.assertIn("/a.py", text)
        self.assertIn("after", text)

        # A transcript with only malformed records still fails open.
        self.write_transcript([{"type": "user", "message": 42}])
        self.assertEqual(self.compact().returncode, 0)
        self.assertEqual(self.edit().returncode, 0)

    def test_failed_second_compaction_clears_previous_marker(self):
        missing = os.path.join(self.dir, "missing.jsonl")
        empty = os.path.join(self.dir, "empty.jsonl")
        open(empty, "w", encoding="utf-8").close()
        for bad_path in (missing, empty):
            self.compact()
            self.assertEqual(self.edit().returncode, 2)
            self.compact(session_id="other")
            self.assertEqual(self.compact(transcript_path=bad_path).returncode, 0, bad_path)
            self.assertEqual(self.edit().returncode, 0, bad_path)
            self.assertEqual(self.hook("Stop").returncode, 0, bad_path)
            self.assertEqual(self.edit(session_id="other").returncode, 2, bad_path)
        self.compact()
        self.assertEqual(self.edit().returncode, 2)
    def test_broken_transcript_lines_are_skipped(self):
        with open(self.transcript, "wb") as handle:
            handle.write(b'\xff\xfe\n[1]\n"x"\n{"type":"user","message":{"content":"hi \\ud800"}}\n')
        self.assertEqual(self.compact().returncode, 0)
        self.assertEqual(self.edit().returncode, 2)

    def test_unwritable_state_folder(self):
        blocker = os.path.join(self.dir, "a-file")
        open(blocker, "w").close()
        self.env["REREAD_GATE_STATE"] = os.path.join(blocker, "state")
        self.assertEqual(self.compact().returncode, 0)
        self.assertEqual(self.edit().returncode, 0)

    def test_state_folder_turns_read_only_after_arming(self):
        if os.geteuid() == 0:
            self.skipTest("root can write anywhere")
        self.compact()
        state_folder = os.path.dirname(self.state_file(".json"))
        os.chmod(state_folder, 0o500)
        self.addCleanup(os.chmod, state_folder, 0o700)
        self.assertEqual(self.edit().returncode, 0)
        self.assertEqual(self.hook("Stop").returncode, 0)

    def test_unreadable_marker(self):
        for text in ("{broken", "[]", '{"open": true}', ""):
            self.marker(text)
            self.assertEqual(self.edit().returncode, 0, text)
            self.assertEqual(self.hook("Stop").returncode, 0, text)
        os.remove(self.state_file(".json"))
        os.mkdir(self.state_file(".json"))
        self.assertEqual(self.edit().returncode, 0)

    def test_odd_ids(self):
        for bad in ("../../etc/x", "a b", "x" * 300, "é", ""):
            self.assertEqual(self.compact(session_id=bad).returncode, 0, bad)
            self.assertEqual(self.edit(session_id=bad).returncode, 0, bad)
        self.assertEqual(self.compact(agent_id="../x").returncode, 0)
        self.assertEqual(self.edit(agent_id="../x").returncode, 0)
        self.assertFalse(os.path.exists(self.state))

    def test_odd_tool_input(self):
        self.compact()
        for value in ("text", [1], {"command": 5}):
            self.assertIn(self.call("Bash", value).returncode, (0, 2), value)

    def test_an_agent_that_cannot_read_is_not_stuck_forever(self):
        self.compact()
        codes = [self.edit().returncode for _ in range(21)]
        self.assertEqual(codes, [2] * 20 + [0])
        self.assertEqual(self.edit().returncode, 0)

    def test_reading_a_file_restarts_the_count_before_giving_up(self):
        open(os.path.join(self.dir, "TODO.md"), "w").close()
        self.env["REREAD_GATE_FILES"] = "TODO.md"
        self.compact()
        for _ in range(15):
            self.edit()
        self.read(self.report())
        self.assertEqual([self.edit().returncode for _ in range(21)], [2] * 20 + [0])


if __name__ == "__main__":
    unittest.main()
