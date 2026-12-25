import unittest
from reread_gate import shell

from reread_gate.shell import files_read

FILE = "/s/r.md"


class Lines(unittest.TestCase):
    def test_the_lines_each_shape_prints(self):
        for command, span in ((f"cat {FILE}", (1, None)), (f"head -1 {FILE}", (1, 1)), (f"head {FILE}", (1, 10)),
                              (f"head -n 5 {FILE}", (1, 5)), (f"head --lines=4 {FILE}", (1, 4)),
                              (f"tail -n +100 {FILE}", (100, None)), (f"tail -20 {FILE}", (-20, None)),
                              (f"tail {FILE}", (-10, None)), (f"sed -n '1,150p' {FILE}", (1, 150)),
                              (f"sed -n '151,$p' \"{FILE}\"", (151, None)), (f"sed -n 7p {FILE}", (7, 7)),
                              (f"head -c 600 {FILE}", (1, 0)), ("cd /s && head -3 r.md", (1, 3))):
            self.assertEqual(shell.lines_read(command, "/"), [(FILE, *span)], command)

    def test_nothing_for_a_command_that_does_more_than_read(self):
        self.assertEqual(shell.lines_read(f"rm x; cat {FILE}", "/"), [])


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
