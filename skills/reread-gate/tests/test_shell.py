import unittest

from reread_gate.shell import files_read

FILE = "/s/r.md"


class Reads(unittest.TestCase):
    def test_shapes_agents_use(self):
        for command in (f"cat {FILE}", f"cat '{FILE}'", f"cat {FILE} 2>&1", f"cat {FILE} | head -c 6000",
                        f"sed -n '1,150p' {FILE}", f"sed -n '151,$p' \"{FILE}\"", f"sed -n 7p {FILE}",
                        f"head -100 {FILE}", f"tail -n +100 {FILE}", f"wc -l {FILE} && cat {FILE}",
                        f"ls /s; echo ====; cat {FILE}", "cd /s && cat r.md", f"cat {FILE}\nwc -c {FILE}"):
            self.assertIn(FILE, files_read(command, "/"), command)

    def test_anything_that_writes_or_runs_is_refused(self):
        for command in (f"cat {FILE} > /x", f"cat {FILE} >> /x", f"cat {FILE}; rm x", f"cat {FILE} | tee /x",
                        f"cat {FILE} && git commit -m x", f"cat {FILE} & rm x", f"cat {FILE}; python3 x.py",
                        f"cat $(rm x) {FILE}", f"cat `id` {FILE}", f"cat \"$(id)\" {FILE}", f"cat <(id) {FILE}",
                        f"tail -f {FILE}", f"tail -nF {FILE}", f"sed -i 's/a/b/' {FILE}", f"sed -n 1p {FILE} -i",
                        f"sed -n 1p {FILE} -e 'w /x'", f"sed -n 1p {FILE} '-i'", f"cat {FILE} 2>/dev/nullx",
                        f"echo cat {FILE}", f"cp {FILE} /x"):
            self.assertEqual(files_read(command, "/"), [], command)


if __name__ == "__main__":
    unittest.main()
