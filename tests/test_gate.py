import os
import unittest

from tests.support import SESSION, HookCase, user


class Flow(HookCase):
    def test_no_compaction_never_blocks(self):
        self.assertEqual(self.edit().returncode, 0)
        self.assertEqual(self.hook("Stop").returncode, 0)

    def test_compaction_blocks_until_the_reread_file_is_read(self):
        armed = self.compact()
        self.assertIn(self.report(), armed.stdout)
        blocked = self.edit()
        self.assertEqual(blocked.returncode, 2)
        self.assertIn(f"file_path:\n  {self.report()}", blocked.stderr)
        self.assertEqual(self.read(self.report()).returncode, 0)
        self.assertEqual(self.edit().returncode, 0)

    def test_a_denied_or_failed_read_does_not_clear(self):
        self.compact()
        self.call("Read", {"file_path": self.report()}, succeeds=False)
        self.call("Bash", {"command": f"cat {self.report()}"}, succeeds=False)
        self.assertEqual(self.edit().returncode, 2)

    def test_a_partial_read_keeps_the_gate_closed(self):
        self.compact()
        self.call("Read", {"file_path": self.report(), "limit": 1})
        blocked = self.edit()
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("read so far: lines 1-1", blocked.stderr)
        self.call("Read", {"file_path": self.report(), "offset": 2})
        self.assertEqual(self.edit().returncode, 0)

    def test_shell_reads_that_cover_the_file_together_open_the_gate(self):
        self.compact()
        self.call("Bash", {"command": f"head -1 {self.report()}"})
        self.call("Bash", {"command": f"head -c 50000 {self.report()}"})
        self.assertEqual(self.edit().returncode, 2)
        self.call("Bash", {"command": f"tail -n +2 {self.report()}"})
        self.assertEqual(self.edit().returncode, 0)

    def test_only_reading_the_reread_file_is_pre_approved(self):
        open(os.path.join(self.dir, "TODO.md"), "w").close()
        self.env["REREAD_GATE_FILES"] = "TODO.md"
        self.compact()
        self.assertIn('"allow"', self.read(self.report()).stdout)
        self.compact()
        for tool, args in (("Read", {"file_path": os.path.join(self.dir, "TODO.md")}),
                           ("Bash", {"command": f"cat {self.report()}"}), ("Read", {"file_path": "/etc/hosts"})):
            self.assertNotIn("allow", self.call(tool, args).stdout, tool)

    def test_a_startup_session_start_does_not_arm(self):
        self.hook("SessionStart", source="startup")
        self.assertEqual(self.edit().returncode, 0)

    def test_a_new_compaction_blocks_again(self):
        self.compact()
        self.read(self.report())
        self.compact()
        self.assertEqual(self.edit().returncode, 2)

    def test_other_sessions_are_not_blocked(self):
        self.compact()
        self.assertEqual(self.edit(session_id="other").returncode, 0)

    def test_extra_files_must_be_read_too(self):
        with open(os.path.join(self.dir, "TODO.md"), "w") as handle:
            handle.write("- ship it\n")
        self.env["REREAD_GATE_FILES"] = os.pathsep.join(["TODO.md", "missing.md"])
        self.compact()
        self.read(self.report())
        self.assertEqual(self.edit().returncode, 2)
        self.assertEqual(self.call("Bash", {"command": "cat TODO.md"}).returncode, 0)
        self.assertEqual(self.edit().returncode, 0)


class Subagents(HookCase):
    def setUp(self):
        super().setUp()
        folder = os.path.join(self.dir, SESSION, "subagents")
        os.makedirs(folder)
        self.write_transcript([user("the subagent brief", isSidechain=True)], os.path.join(folder, "agent-a1.jsonl"))

    def test_a_subagent_compaction_gates_only_that_subagent(self):
        self.compact(agent_id="a1")
        self.assertEqual(self.edit(agent_id="a1").returncode, 2)
        self.assertEqual(self.edit().returncode, 0)
        self.assertEqual(self.edit(agent_id="a2").returncode, 0)
        with open(self.report(SESSION + ".a1")) as handle:
            text = handle.read()
        self.assertIn("the subagent brief", text)
        self.assertNotIn("keep the tests green", text)
        self.read(self.report(SESSION + ".a1"), agent_id="a1")
        self.assertEqual(self.edit(agent_id="a1").returncode, 0)

    def test_a_main_compaction_does_not_gate_subagents(self):
        self.compact()
        self.assertEqual(self.edit(agent_id="a1").returncode, 0)


class Stop(HookCase):
    def test_a_reply_without_the_reread_is_stopped_once(self):
        self.compact()
        first = self.hook("Stop")
        self.assertEqual(first.returncode, 2)
        self.assertIn(self.report(), first.stderr)
        self.assertEqual(self.hook("Stop").returncode, 0)
        self.assertEqual(self.edit().returncode, 2)

    def test_a_continued_stop_and_a_finished_reread_pass(self):
        self.compact()
        self.assertEqual(self.hook("Stop", stop_hook_active=True).returncode, 0)
        self.read(self.report())
        self.assertEqual(self.hook("Stop").returncode, 0)


class OffSwitch(HookCase):
    def test_off_neither_arms_nor_blocks(self):
        self.compact()
        self.env["REREAD_GATE"] = "off"
        self.assertEqual(self.edit().returncode, 0)
        self.assertEqual(self.compact().stdout, "")


if __name__ == "__main__":
    unittest.main()
