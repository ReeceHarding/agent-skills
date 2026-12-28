import json
import os
import tempfile
import time
import unittest

from reread_gate import state
from tests.support import HookCase


class Prune(unittest.TestCase):
    def test_removes_old_closed_files_keeps_open_and_trims_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_ts = time.time() - 10 * 86400
            fresh_ts = time.time() - 1 * 86400

            old_md = os.path.join(tmp, "old-session.md")
            old_closed_json = os.path.join(tmp, "old-session.json")
            open_md = os.path.join(tmp, "still-open.md")
            open_json = os.path.join(tmp, "still-open.json")
            fresh_md = os.path.join(tmp, "fresh.md")
            log_path = os.path.join(tmp, "gate.log")

            with open(old_md, "w", encoding="utf-8") as handle:
                handle.write("old report")
            with open(old_closed_json, "w", encoding="utf-8") as handle:
                handle.write(json.dumps({"open": False}))
            with open(open_md, "w", encoding="utf-8") as handle:
                handle.write("open report")
            with open(open_json, "w", encoding="utf-8") as handle:
                handle.write(json.dumps({"open": True}))
            with open(fresh_md, "w", encoding="utf-8") as handle:
                handle.write("fresh report")
            with open(log_path, "w", encoding="utf-8") as handle:
                handle.writelines(f"line {i}\n" for i in range(600))

            for path in (old_md, old_closed_json, open_md, open_json):
                os.utime(path, (old_ts, old_ts))
            os.utime(fresh_md, (fresh_ts, fresh_ts))

            prev_state = os.environ.get("REREAD_GATE_STATE")
            os.environ["REREAD_GATE_STATE"] = tmp
            os.environ["REREAD_GATE_MAX_AGE_DAYS"] = "7"
            try:
                state.prune(tmp, keep_key="current")
            finally:
                os.environ.pop("REREAD_GATE_MAX_AGE_DAYS", None)
                if prev_state is None:
                    os.environ.pop("REREAD_GATE_STATE", None)
                else:
                    os.environ["REREAD_GATE_STATE"] = prev_state

            self.assertFalse(os.path.exists(old_md))
            self.assertFalse(os.path.exists(old_closed_json))
            self.assertTrue(os.path.exists(open_md))
            self.assertTrue(os.path.exists(open_json))
            self.assertTrue(os.path.exists(fresh_md))

            with open(log_path, encoding="utf-8") as handle:
                lines = handle.readlines()
            self.assertEqual(len(lines), state.LOG_MAX_LINES)
            self.assertEqual(lines[-1], "line 599\n")


class PruneOnCompaction(HookCase):
    @unittest.skipIf(os.name == "nt", "reread-gate hook is a no-op on Windows")
    def test_compaction_prunes_sessions_v2_and_trims_parent_gate_log(self):
        sessions_dir = os.path.join(self.state, "sessions-v2")
        os.makedirs(sessions_dir, exist_ok=True)
        old_ts = time.time() - 10 * 86400
        old_md = os.path.join(sessions_dir, "old-session.md")
        old_json = os.path.join(sessions_dir, "old-session.json")
        with open(old_md, "w", encoding="utf-8") as handle:
            handle.write("old report")
        with open(old_json, "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"open": False}))
        os.utime(old_md, (old_ts, old_ts))
        os.utime(old_json, (old_ts, old_ts))

        log_path = os.path.join(self.state, "gate.log")
        with open(log_path, "w", encoding="utf-8") as handle:
            handle.writelines(f"line {i}\n" for i in range(600))

        self.assertEqual(self.compact().returncode, 0)
        self.assertFalse(os.path.exists(old_md))
        self.assertFalse(os.path.exists(old_json))
        with open(log_path, encoding="utf-8") as handle:
            lines = handle.readlines()
        # Trimmed to LOG_MAX_LINES, plus the "armed" log line written right after prune.
        self.assertLessEqual(len(lines), state.LOG_MAX_LINES + 1)
        self.assertIn("armed;", lines[-1])


if __name__ == "__main__":
    unittest.main()
