"""A read counts only after it succeeded, also when other calls are sent in the same batch."""
import os
import unittest

from tests.support import HookCase


class Results(HookCase):
    def setUp(self):
        super().setUp()
        self.compact()

    def start_read(self):
        """PreToolUse of a Read of the reread file, with no result yet."""
        started = self.hook("PreToolUse", tool_name="Read", tool_input={"file_path": self.report()})
        self.assertEqual(started.returncode, 0)

    def finish_read(self):
        self.hook("PostToolUse", tool_name="Read", tool_input={"file_path": self.report()})

    def block(self, times):
        self.assertEqual([self.edit().returncode for _ in range(times)], [2] * times)

    def test_work_sent_in_parallel_waits_for_the_read_to_finish(self):
        self.start_read()
        self.assertEqual(self.edit().returncode, 2)
        self.finish_read()
        self.assertEqual(self.edit().returncode, 0)

    def test_a_pending_read_is_not_overtaken_by_giving_up(self):
        self.block(20)
        self.start_read()
        self.assertEqual(self.edit().returncode, 2)

    def test_reads_that_keep_failing_cannot_lock_the_session(self):
        self.block(20)
        for _ in range(20):
            self.read(self.report(), succeeds=False)
            self.block(1)
        self.read(self.report(), succeeds=False)
        self.assertEqual(self.edit().returncode, 0)

    def test_a_failed_read_or_command_is_not_counted(self):
        self.read(self.report(), succeeds=False)
        self.call("Bash", {"command": f"cat {self.report()} /no/such/file"}, succeeds=False)
        self.assertEqual(self.edit().returncode, 2)

    def test_a_background_command_is_not_a_read(self):
        # It "succeeds" as soon as it starts, before anything was read.
        args = {"command": f"cat {self.report()}", "run_in_background": True}
        self.assertEqual(self.call("Bash", args).returncode, 2)
        self.assertEqual(self.edit().returncode, 2)

    def test_a_partial_read_does_not_count_as_the_readme_says(self):
        self.call("Read", {"file_path": self.report(), "limit": 1})
        self.assertEqual(self.edit().returncode, 2)


    def test_a_fallback_read_does_not_count(self):
        todo = os.path.join(self.dir, "TODO.md")
        self.call("Bash", {"command": f"cat {todo} || cat {self.report()}"})
        self.assertEqual(self.edit().returncode, 2)

    def test_a_simple_read_still_counts(self):
        self.call("Bash", {"command": f"cat {self.report()}"})
        self.assertEqual(self.edit().returncode, 0)


if __name__ == "__main__":
    unittest.main()
