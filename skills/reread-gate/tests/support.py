"""Run the real entry point the way Claude Code does, with its own HOME and state folder."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

from reread_gate.state import Session

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESSION = "11111111-2222-3333-4444-555555555555"


def user(text, **more):
    return {"type": "user", "timestamp": "2026-01-01T00:00:00Z", "message": {"content": text}, **more}


def assistant(*blocks):
    content = [{"type": "text", "text": b} if isinstance(b, str) else b for b in blocks]
    return {"type": "assistant", "timestamp": "2026-01-01T00:00:00Z", "message": {"content": content}}


def tool_use(name, path):
    return {"type": "tool_use", "name": name, "input": {"file_path": path}}


class HookCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = os.path.realpath(folder.name)
        self.state = os.path.join(self.dir, "state")
        self.transcript = os.path.join(self.dir, SESSION + ".jsonl")
        self.env = {"PATH": os.environ["PATH"], "HOME": self.dir, "REREAD_GATE_STATE": self.state}
        self.write_transcript([user("please keep the tests green")])

    def write_transcript(self, records, path=None):
        with open(path or self.transcript, "w", encoding="utf-8") as handle:
            handle.writelines(json.dumps(record) + "\n" for record in records)

    def hook(self, event_name, raw=None, **fields):
        event = {"hook_event_name": event_name, "session_id": SESSION, "cwd": self.dir,
                 "transcript_path": self.transcript, **fields}
        return subprocess.run([sys.executable, os.path.join(ROOT, "reread.py")], env=self.env,
                              input=json.dumps(event) if raw is None else raw,
                              capture_output=True, text=True, timeout=30)

    def compact(self, **fields):
        return self.hook("SessionStart", source="compact", **fields)

    def call(self, tool, tool_input=None, succeeds=True, **fields):
        """One tool call as Claude Code runs it: PreToolUse, then PostToolUse only if it ran and succeeded."""
        before = self.hook("PreToolUse", tool_name=tool, tool_input=tool_input or {}, **fields)
        if before.returncode == 0 and succeeds:
            self.hook("PostToolUse", tool_name=tool, tool_input=tool_input or {}, **fields)
        return before

    def edit(self, **fields):
        return self.call("Edit", {"file_path": "/x.py"}, **fields)

    def read(self, path, **fields):
        return self.call("Read", {"file_path": path}, **fields)

    def state_file(self, suffix, session_id=SESSION, agent_id=""):
        return os.path.join(self.state, "sessions-v2", Session(session_id, agent_id).key + suffix)

    def report(self, session_id=SESSION, agent_id=""):
        return self.state_file(".md", session_id, agent_id)
