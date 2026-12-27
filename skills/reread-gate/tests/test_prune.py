import json
import os
import tempfile
import time
import unittest

from reread_gate import state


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

            open(old_md, "w", encoding="utf-8").write("old report")
            open(old_closed_json, "w", encoding="utf-8").write(json.dumps({"open": False}))
            open(open_md, "w", encoding="utf-8").write("open report")
            open(open_json, "w", encoding="utf-8").write(json.dumps({"open": True}))
            open(fresh_md, "w", encoding="utf-8").write("fresh report")
            with open(log_path, "w", encoding="utf-8") as handle:
                handle.writelines(f"line {i}\n" for i in range(600))

            for path in (old_md, old_closed_json, open_md, open_json):
                os.utime(path, (old_ts, old_ts))
            os.utime(fresh_md, (fresh_ts, fresh_ts))

            os.environ["REREAD_GATE_MAX_AGE_DAYS"] = "7"
            try:
                state.prune(tmp, keep_key="current")
            finally:
                os.environ.pop("REREAD_GATE_MAX_AGE_DAYS", None)

            self.assertFalse(os.path.exists(old_md))
            self.assertFalse(os.path.exists(old_closed_json))
            self.assertTrue(os.path.exists(open_md))
            self.assertTrue(os.path.exists(open_json))
            self.assertTrue(os.path.exists(fresh_md))

            with open(log_path, encoding="utf-8") as handle:
                lines = handle.readlines()
            self.assertEqual(len(lines), state.LOG_MAX_LINES)
            self.assertEqual(lines[-1], "line 599\n")


if __name__ == "__main__":
    unittest.main()
