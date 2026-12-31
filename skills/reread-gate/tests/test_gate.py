import json
import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from reread_gate import state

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

    def test_reads_that_add_no_lines_do_not_hold_off_giving_up(self):
        self.compact()
        for _ in range(25):  # more than GIVE_UP_AFTER: head -1 adds nothing after the first time
            self.call("Bash", {"command": f"head -1 {self.report()}"})
            last = self.edit()
        self.assertEqual(last.returncode, 0)

    def test_a_read_that_came_back_cut_off_counts_only_the_lines_returned(self):
        self.compact()
        self.call("Read", {"file_path": self.report()}, tool_response={"file": {"startLine": 1, "numLines": 1}})
        blocked = self.edit()
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("read so far: lines 1-1", blocked.stderr)

    def test_piped_and_empty_reads_do_not_count(self):
        self.compact()
        for command in (f"cat {self.report()} | head -1", f"cat {self.report()} | wc -l", f"tail -n 0 {self.report()}"):
            self.call("Bash", {"command": command})
        blocked = self.edit()
        self.assertEqual(blocked.returncode, 2)
        self.assertNotIn("read so far", blocked.stderr)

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
        with open(self.state_file(".json")) as handle:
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
        with open(self.report(agent_id="a1")) as handle:
            text = handle.read()
        self.assertIn("the subagent brief", text)
        self.assertNotIn("keep the tests green", text)
        self.read(self.report(agent_id="a1"), agent_id="a1")
        self.assertEqual(self.edit(agent_id="a1").returncode, 0)

    def test_a_main_compaction_does_not_gate_subagents(self):
        self.compact()
        self.assertEqual(self.edit(agent_id="a1").returncode, 0)


class SessionIsolation(HookCase):
    def arm_text(self, text, **fields):
        path = os.path.join(self.dir, text + ".jsonl")
        self.write_transcript([user(text)], path)
        armed = self.compact(transcript_path=path, **fields)
        self.assertEqual(armed.returncode, 0)
        files = [line.strip() for line in armed.stdout.splitlines() if line.startswith("  ")]
        self.assertEqual(len(files), 1, armed.stdout)
        return files[0]

    def test_dotted_main_session_and_subagent_are_independent(self):
        main = {"session_id": "work.abc"}
        sub = {"session_id": "work", "agent_id": "abc"}
        main_path = self.arm_text("main brief", **main)
        sub_path = self.arm_text("sub brief", **sub)

        self.assertNotEqual(main_path, sub_path)
        with open(main_path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("main brief", text)
        self.assertNotIn("sub brief", text)
        with open(sub_path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("sub brief", text)
        self.assertNotIn("main brief", text)
        self.assertEqual(self.edit(**main).returncode, 2)
        self.assertEqual(self.edit(**sub).returncode, 2)

        self.assertEqual(self.read(main_path, **main).returncode, 0)
        self.assertEqual(self.edit(**main).returncode, 0)
        self.assertEqual(self.edit(**sub).returncode, 2)
        self.assertEqual(self.read(sub_path, **sub).returncode, 0)
        self.assertEqual(self.edit(**sub).returncode, 0)

    def test_dotted_components_of_two_subagents_are_independent(self):
        first = {"session_id": "work.abc", "agent_id": "x"}
        second = {"session_id": "work", "agent_id": "abc.x"}
        first_path = self.arm_text("first brief", **first)
        second_path = self.arm_text("second brief", **second)
        self.assertNotEqual(first_path, second_path)
        with open(first_path, encoding="utf-8") as handle:
            self.assertIn("first brief", handle.read())
        with open(second_path, encoding="utf-8") as handle:
            self.assertIn("second brief", handle.read())
        self.assertEqual(self.edit(**first).returncode, 2)
        self.assertEqual(self.edit(**second).returncode, 2)
        self.assertEqual(self.read(second_path, **second).returncode, 0)
        self.assertEqual(self.edit(**second).returncode, 0)
        self.assertEqual(self.edit(**first).returncode, 2)
        self.assertEqual(self.read(first_path, **first).returncode, 0)
        self.assertEqual(self.edit(**first).returncode, 0)

    def test_long_accepted_ids_arm_and_clear(self):
        fields = {"session_id": "s" * 128, "agent_id": "a" * 128}
        path = self.arm_text("long brief", **fields)
        self.assertEqual(self.edit(**fields).returncode, 2)
        self.assertEqual(self.read(path, **fields).returncode, 0)
        self.assertEqual(self.edit(**fields).returncode, 0)

    def test_long_ids_fit_marker_report_lock_and_atomic_write_names(self):
        session = state.Session.from_event({"session_id": "s" * 128, "agent_id": "a" * 128})
        self.assertIsNotNone(session)
        scratch_paths = []
        replace = os.replace

        def observe_replace(source, dest):
            # Capture the actual temporary file while the real atomic write is in flight.
            self.assertTrue(os.path.isfile(source))
            self.assertEqual(os.path.dirname(source), os.path.dirname(dest))
            scratch_paths.append(source)
            return replace(source, dest)

        with patch.dict(os.environ, self.env, clear=True):
            with patch.object(state.os, "replace", side_effect=observe_replace):
                with session.locked():
                    state.write(session.report_path, "synthetic report")
                    session.save({"open": True})
                    paths = [session.report_path, session.marker_path, session.marker_path + ".lock"]
                    self.assertTrue(all(os.path.isfile(path) for path in paths))
                self.assertEqual(len(scratch_paths), 2)
                self.assertTrue(all(not os.path.exists(path) for path in scratch_paths))
                self.assertEqual(session.load(), {"open": True})
                limit = min(255, os.pathconf(os.path.dirname(session.marker_path), "PC_NAME_MAX"))
                for path in paths + scratch_paths:
                    with self.subTest(path=path):
                        self.assertLessEqual(len(os.fsencode(os.path.basename(path))), limit)

    def test_case_distinct_ids_work_on_case_insensitive_filesystems(self):
        upper = {"session_id": "Work", "agent_id": "ABC"}
        lower = {"session_id": "work", "agent_id": "abc"}
        upper_path = self.arm_text("upper brief", **upper)
        lower_path = self.arm_text("lower brief", **lower)
        self.assertNotEqual(upper_path.casefold(), lower_path.casefold())
        self.assertEqual(self.read(upper_path, **upper).returncode, 0)
        self.assertEqual(self.edit(**upper).returncode, 0)
        self.assertEqual(self.edit(**lower).returncode, 2)
        self.assertEqual(self.read(lower_path, **lower).returncode, 0)

    def test_old_ambiguous_marker_is_not_reused(self):
        os.makedirs(self.state)
        old_report = os.path.join(self.state, "work.abc.md")
        old_marker = os.path.join(self.state, "work.abc.json")
        with open(old_report, "w", encoding="utf-8") as handle:
            handle.write("ambiguous old brief")
        old_text = json.dumps({"open": True, "required": [old_report], "unread": [old_report],
                               "blocked": 0, "stop_blocked": False})
        with open(old_marker, "w", encoding="utf-8") as handle:
            handle.write(old_text)
        main = {"session_id": "work.abc"}
        sub = {"session_id": "work", "agent_id": "abc"}
        for fields in (main, sub):
            self.assertEqual(self.edit(**fields).returncode, 0)
            self.assertEqual(self.hook("Stop", **fields).returncode, 0)

        fresh = self.arm_text("fresh brief", **main)
        self.assertNotEqual(fresh, old_report)
        self.assertEqual(self.edit(**main).returncode, 2)
        self.assertEqual(self.edit(**sub).returncode, 0)
        with open(old_marker, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), old_text)
        with open(old_report, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "ambiguous old brief")
        self.assertEqual(self.read(fresh, **main).returncode, 0)
        self.assertEqual(self.edit(**main).returncode, 0)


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

    def test_late_stop_does_not_overwrite_completed_reread(self):
        import contextlib
        from reread_gate import gate, hook

        class LockingSession:
            key = "lock-test"
            agent_id = ""

            def __init__(self, marker):
                self.marker = dict(marker)
                self.lock_depth = 0
                self.on_first_load = None

            def load(self):
                snapshot = dict(self.marker) if self.marker.get("open") else None
                if self.on_first_load is not None:
                    callback, self.on_first_load = self.on_first_load, None
                    callback()
                return snapshot

            def save(self, marker):
                self.marker = dict(marker)

            @contextlib.contextmanager
            def locked(self):
                self.lock_depth += 1
                try:
                    yield
                finally:
                    self.lock_depth -= 1

        report_path = os.path.realpath(self.report())
        session = LockingSession({
            "open": True,
            "required": [report_path],
            "unread": [report_path],
            "blocked": 0,
            "stop_blocked": False,
        })

        # Simulate the final Read finishing between Stop's initial load and lock acquisition.
        def finish_read():
            with session.locked():
                gate.record(session, session.load(), {"tool_name": "Read", "tool_input": {"file_path": report_path}})

        session.on_first_load = finish_read
        self.assertIsNone(hook._stop(session, {}))
        self.assertFalse(session.marker["open"])
        self.assertEqual(session.marker["unread"], [])

        # Confirm Stop still refuses a premature reply exactly once when open.
        open_session = LockingSession({
            "open": True,
            "required": [report_path],
            "unread": [report_path],
            "blocked": 0,
            "stop_blocked": False,
        })
        self.assertIsNotNone(hook._stop(open_session, {}))
        self.assertIsNone(hook._stop(open_session, {}))
        self.assertTrue(open_session.marker["stop_blocked"])


class OffSwitch(HookCase):
    def test_off_neither_arms_nor_blocks(self):
        self.compact()
        self.env["REREAD_GATE"] = "off"
        self.assertEqual(self.edit().returncode, 0)
        self.assertEqual(self.compact().stdout, "")


if __name__ == "__main__":
    unittest.main()
