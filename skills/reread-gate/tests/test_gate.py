import json
import os
import subprocess
import sys
import unittest

from tests.support import ROOT, SESSION, HookCase, user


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

    def test_duplicate_extra_files_are_listed_once_in_order(self):
        plan = os.path.join(self.dir, "plan.md")
        notes = os.path.join(self.dir, "notes.md")
        for path in (plan, notes):
            open(path, "w").close()
        self.env["REREAD_GATE_FILES"] = os.pathsep.join(["plan.md", "./plan.md", "notes.md"])
        armed = self.compact()
        real_report = os.path.realpath(self.report())
        real_plan = os.path.realpath(plan)
        real_notes = os.path.realpath(notes)
        expected = [real_report, real_plan, real_notes]
        listed = [line.strip() for line in armed.stdout.splitlines() if line.startswith("  ")]
        self.assertEqual(listed, expected)
        with open(os.path.join(self.state, SESSION + ".json")) as handle:
            marker = json.load(handle)
        self.assertEqual(marker["required"], expected)
        self.assertEqual(marker["unread"], expected)
        self.read(real_report)
        self.assertEqual(self.edit().returncode, 2)
        self.read(real_plan)
        self.assertEqual(self.edit().returncode, 2)
        self.read(real_notes)
        self.assertEqual(self.edit().returncode, 0)

    def test_reads_that_finish_at_once_are_all_counted(self):
        names = [f"note{n}.md" for n in range(8)]
        for name in names:
            open(os.path.join(self.dir, name), "w").close()
        self.env["REREAD_GATE_FILES"] = os.pathsep.join(names)
        self.compact()
        paths = [self.report(), *(os.path.join(self.dir, name) for name in names)]
        running = [subprocess.Popen([sys.executable, os.path.join(ROOT, "reread.py")], env=self.env,
                                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    text=True) for _ in paths]
        for process, path in zip(running, paths):
            process.stdin.write(json.dumps({"hook_event_name": "PostToolUse", "session_id": SESSION, "cwd": self.dir,
                                            "transcript_path": self.transcript, "tool_name": "Read",
                                            "tool_input": {"file_path": path}}))
        for process in running:
            process.stdin.close()  # all of them start reading the event together
        for process in running:
            process.wait(timeout=30)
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
