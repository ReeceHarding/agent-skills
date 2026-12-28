import os
import unittest

from reread_gate import report
from tests.support import HookCase, assistant, tool_use, user


class Report(HookCase):
    def build(self, records):
        self.write_transcript(records)
        return report.build(self.transcript)

    def test_the_users_latest_messages_come_first_and_whole(self):
        long = "long-start " + "x" * 50_000 + " long-end"
        text = self.build([user(f"ask-{n:02d}") for n in range(12)] + [user(long), assistant("my reply"), user("newest")])
        order = [text.index(word) for word in ("newest", "long-start", "long-end", "ask-11", "my reply")]
        self.assertEqual(order, sorted(order))
        self.assertNotIn("characters cut", text)
        latest = text.split("## YOUR NEWEST")[0]
        self.assertNotIn("ask-02", latest)
        self.assertIn("ask-02", text)  # older: one line

    def test_harness_text_is_not_the_users(self):
        text = self.build([user("real ask <system-reminder>hidden</system-reminder>"),
                           user("<task-notification> notice"), user("skill text", isMeta=True),
                           user("summary text", isCompactSummary=True), user("[Request interrupted by user]"),
                           user([{"type": "tool_result", "content": "output"}]),
                           user("<command-name>/x</command-name><command-args>fix the bug</command-args>"),
                           {"type": "attachment", "attachment": {"type": "queued_command", "prompt": "queued ask"}}])
        for word in ("real ask", "fix the bug", "queued ask"):
            self.assertIn(word, text)
        for word in ("hidden", "notice", "skill text", "summary text", "interrupted", "output"):
            self.assertNotIn(word, text)

    def test_messages_from_agents_are_not_shown_as_the_users(self):
        text = self.build([user("from a peer " + "y" * 5000, origin={"kind": "peer"}), user("mine", origin={"kind": "human"}),
                           user("later peer " + "z" * 5000, origin={"kind": "coordinator"})])
        self.assertNotIn("peer", text.split("## YOUR NEWEST")[0])
        self.assertIn("characters cut", text)

    def test_identical_human_and_peer_messages_keep_their_sections(self):
        human = user("ship it", origin={"kind": "human"})
        peer = user("ship it", origin={"kind": "peer"})
        for records in ([human, peer], [peer, human]):
            with self.subTest(first=records[0]["origin"]["kind"]):
                text = self.build(records)
                latest = text.split("## YOUR NEWEST")[0]
                agents = text.split("## FROM AGENTS AND BRIEFS")[1].split("## OLDER MESSAGES")[0]
                self.assertEqual(latest.count("ship it"), 1)
                self.assertEqual(agents.count("ship it"), 1)

    def test_repeated_user_message_appears_once_at_its_latest_position(self):
        text = self.build([user("ship it"), user("wait"), user("ship it", timestamp="2026-01-01T00:01:00Z")])
        latest = text.split("## YOUR NEWEST")[0]
        self.assertEqual(text.count("ship it"), 1)
        self.assertLess(latest.index("ship it"), latest.index("wait"))

    def test_files_newest_first_and_changed_stays_changed(self):
        text = self.build([user("go"), assistant(tool_use("Edit", "/a/one.py"), tool_use("Read", "/a/two.py")),
                           assistant(tool_use("Read", "/a/one.py"))])
        self.assertIn("- changed /a/one.py\n- read /a/two.py\n", text)

    def test_failed_edit_is_excluded_without_dropping_prior_success_or_legacy_calls(self):
        def edit(call_id, path):
            return {"type": "tool_use", "id": call_id, "name": "Edit", "input": {"file_path": path}}

        def result(call_id, is_error):
            return {"type": "tool_result", "tool_use_id": call_id, "is_error": is_error, "content": "x"}

        # Single failed edit across an intervening message.
        text = self.build([user("go"), assistant(edit("e1", "notes.md")), user("wait"), user([result("e1", True)])])
        self.assertNotIn("notes.md", text.split("## FILES WORKED ON")[1])

        # Success followed by a failed retry keeps the earlier success.
        text = self.build([user("go"), assistant(edit("e1", "notes.md")), user([result("e1", False)]),
                           assistant(edit("e2", "notes.md")), user([result("e2", True)])])
        self.assertIn("- changed notes.md\n", text.split("## FILES WORKED ON")[1])

        # Interleaved calls: failed first call excluded, successful second call kept.
        text = self.build([user("go"), assistant(edit("a1", "fail.md"), edit("a2", "ok.md")),
                           user("note"), user([result("a2", False), result("a1", True)])])
        files_section = text.split("## FILES WORKED ON")[1]
        self.assertNotIn("fail.md", files_section)
        self.assertIn("- changed ok.md\n", files_section)

        # Legacy transcript without any tool_result keeps existing behavior.
        text = self.build([user("go"), assistant(tool_use("Edit", "legacy.md"))])
        self.assertIn("- changed legacy.md\n", text.split("## FILES WORKED ON")[1])

        # A failing Bash command can still have written its target file.
        bash_call = {"type": "tool_use", "id": "b1", "name": "Bash", "input": {"command": "echo x > out.log; false"}}
        text = self.build([user("go"), assistant(bash_call), user([result("b1", True)])])
        self.assertIn("- changed out.log\n", text.split("## FILES WORKED ON")[1])

    def test_files_a_shell_command_changed_are_listed(self):
        def bash(command):
            return {"type": "tool_use", "name": "Bash", "input": {"command": command}}
        record = assistant(bash("echo x > /a/out.txt"), bash("ls | tee /a/log.txt"),
                           bash("sed -i 's/a/b/' /a/conf.py"), bash("cat /a/only-read.txt"))
        text = self.build([user("go"), record])
        for name in ("/a/out.txt", "/a/log.txt", "/a/conf.py"):
            self.assertIn(f"- changed {name}\n", text)
        self.assertNotIn("only-read", text)

    def test_a_scheduled_run_keeps_its_prompt_as_the_brief(self):
        text = self.build([user("<scheduled-task name=\"nightly\">tidy the logs</scheduled-task>",
                                origin={"kind": "task-notification"}), assistant("working")])
        self.assertIn("tidy the logs", text.split("## FROM AGENTS AND BRIEFS")[1])

    def test_no_message_raises(self):
        self.assertRaises(ValueError, self.build, [assistant("alone")])

    def test_first_line_indentation_is_preserved_for_real_messages(self):
        text = self.build([user("   \n  "), user("    x = 2\n    y = 3"), assistant("ok")])
        user_section = text.split("## YOUR NEWEST")[0]
        self.assertIn("    x = 2\n    y = 3", user_section)

    def test_human_caveat_instruction_is_preserved_and_generated_notice_dropped(self):
        caveat_notice = "Caveat: The messages below were generated by the user while running local commands."
        text = self.build([
            user("Caveat: keep the original file", origin={"kind": "human"}),
            user(caveat_notice),
            user("Please review this. Caveat: leave tests untouched."),
            assistant("ok"),
        ])
        user_section = text.split("## YOUR NEWEST")[0]
        self.assertIn("Caveat: keep the original file", user_section)
        self.assertIn("Please review this. Caveat: leave tests untouched.", user_section)
        self.assertNotIn(caveat_notice, user_section)

    def test_oversized_latest_reply_keeps_marked_excerpt(self):
        for body in ("LATEST " + "a" * 5000, "LATEST " + "人" * 1500):
            with self.subTest(prefix=body[:12]):
                text = self.build([user("go"), assistant("short"), assistant(body)])
                replies_section = text.split("## YOUR NEWEST REPLIES\n")[1].split("\n## FILES WORKED ON")[0]
                self.assertIn("LATEST", replies_section)
                self.assertIn("truncated to fit reply budget", replies_section)
                self.assertLessEqual(len(replies_section.encode("utf-8")), report.REPLIES_MAX)
        fit = self.build([user("go"), assistant("fits fine")])
        replies_section = fit.split("## YOUR NEWEST REPLIES\n")[1].split("\n## FILES WORKED ON")[0]
        self.assertIn("fits fine", replies_section)
        self.assertNotIn("truncated to fit reply budget", replies_section)

    def test_env_settings_override_limits_and_ignore_bad_values(self):
        records = (
            [user(f"msg-{n:02d}") for n in range(12)]
            + [assistant("reply-" + "r" * 400)]
            + [assistant(tool_use("Edit", f"/f/{n}.py")) for n in range(5)]
        )
        overrides = {
            "REREAD_GATE_LAST": "2",
            "REREAD_GATE_REPLIES_MAX": "200",
            "REREAD_GATE_OLDER_MAX": "120",
            "REREAD_GATE_FILES_MAX": "2",
        }
        saved = {k: os.environ.get(k) for k in overrides}
        try:
            os.environ.update(overrides)
            text = self.build(records)
            latest = text.split("## YOUR NEWEST REPLIES")[0]
            self.assertIn("last 2 messages are whole", latest)
            self.assertIn("msg-11", latest)
            self.assertNotIn("msg-09", latest)
            replies_sec = text.split("## YOUR NEWEST REPLIES\n")[1].split("\n## FILES WORKED ON")[0]
            self.assertLessEqual(len(replies_sec.encode("utf-8")), 200)
            files_sec = text.split("## FILES WORKED ON")[1].split("## FROM AGENTS")[0]
            self.assertEqual(files_sec.count("- changed "), 2)
            older_sec = text.split("## OLDER MESSAGES, first characters only\n")[1]
            self.assertLessEqual(len(older_sec.encode("utf-8")), 120)

            os.environ.update({k: "not-a-number" for k in overrides})
            bad_text = self.build(records)
            self.assertIn("last 10 messages are whole", bad_text)
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


class PluginFiles(unittest.TestCase):
    def test_hook_command_is_harmless_when_the_script_is_gone(self):
        import json
        import subprocess
        from tests.support import ROOT
        with open(os.path.join(ROOT, "hooks", "hooks.json")) as handle:
            hooks = json.load(handle)["hooks"]
        for entries in hooks.values():
            command = entries[0]["hooks"][0]["command"]
            done = subprocess.run(["sh", "-c", command], input="{}", text=True, capture_output=True,
                                  env={"PATH": os.environ["PATH"], "CLAUDE_PLUGIN_ROOT": "/no/such folder"})
            self.assertEqual(done.returncode, 0, command)

    def test_manual_hook_example_matches_plugin_hooks(self):
        import json
        import re
        import shutil
        import subprocess
        import tempfile
        from tests.support import ROOT

        with open(os.path.join(ROOT, "hooks", "hooks.json"), encoding="utf-8") as handle:
            plugin_hooks = json.load(handle)["hooks"]
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
            readme = handle.read()
        section = readme.split("## Without the plugin system", 1)[1]
        block = re.search(r"```json\s*(\{.*?\})\s*```", section, re.S)
        self.assertIsNotNone(block)
        manual_hooks = json.loads(block.group(1))["hooks"]

        def shape(hooks):
            return {
                name: [
                    (entry.get("matcher"), [h.get("timeout") for h in entry["hooks"]])
                    for entry in entries
                ]
                for name, entries in hooks.items()
            }

        self.assertEqual(shape(manual_hooks), shape(plugin_hooks))
        if not shutil.which("sh"):
            self.skipTest("sh is required to run the manual hook shell commands")

        placeholder = "/path/to/agent-skills/skills/reread-gate/reread.py"
        with tempfile.TemporaryDirectory() as tmp:
            spaced = os.path.join(tmp, "dir with space")
            os.mkdir(spaced)
            stub = os.path.join(spaced, "reread.py")
            marker = os.path.join(spaced, "reached.txt")
            with open(stub, "w", encoding="utf-8") as handle:
                handle.write(f"open({marker!r}, 'a', encoding='utf-8').write('ok\\n')\n")
            for event_name, entries in manual_hooks.items():
                command = entries[0]["hooks"][0]["command"].replace(placeholder, stub)
                if os.path.exists(marker):
                    os.remove(marker)
                done = subprocess.run(["sh", "-c", command], input="{}", text=True, capture_output=True)
                self.assertEqual(done.returncode, 0, f"{event_name}: {done.stderr}")
                self.assertTrue(os.path.isfile(marker), event_name)
            os.remove(stub)
            for event_name, entries in manual_hooks.items():
                command = entries[0]["hooks"][0]["command"].replace(placeholder, stub)
                done = subprocess.run(["sh", "-c", command], input="{}", text=True, capture_output=True)
                self.assertEqual(done.returncode, 0, f"{event_name} missing: {done.stderr}")


if __name__ == "__main__":
    unittest.main()
