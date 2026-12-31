import unittest

from reread_gate.shell import files_read, files_written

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
                        f"echo cat {FILE}", f"cp {FILE} /x", f"cat {FILE} || cat /s/other.md",
                        f"cat /nope || cat {FILE}"):
            self.assertEqual(files_read(command, "/"), [], command)


class Writes(unittest.TestCase):
    def test_redirects_tee_and_sed_in_place(self):
        for command, written in (("echo hi > /w/a.txt", ["/w/a.txt"]), ("echo hi >> b.txt", ["/s/b.txt"]),
                                 ("make 2> err.log", ["/s/err.log"]), ("ls | tee -a c.txt d.txt", ["/s/c.txt", "/s/d.txt"]),
                                 ("sed -i 's/a/b/' e.py", ["/s/e.py"]), ("sed -i '' 's/a/b/' e.py", ["/s/e.py"]),
                                 ("sed -i.bak -e 's/a/b/' e.py f.py", ["/s/e.py", "/s/f.py"]),
                                 ("cd /w && echo hi > g.txt", ["/w/g.txt"]),
                                 ("cat > h.md <<'EOF'\nline > not-a-file\nEOF", ["/s/h.md"]),
                                 ("python3 - <<'PY'\nprint(1)\nPY\nsed -i 's/a/b/' conf.py", ["/s/conf.py"]),
                                 ("cat <<-EOF > i.txt\n\tbody > nope\n\tEOF\necho hi > j.txt", ["/s/i.txt", "/s/j.txt"]),
                                 ("echo hi | tee /w/k.txt >&2", ["/w/k.txt"]),
                                 ("sort < in.txt > out.txt", ["/s/out.txt"]),
                                 ("echo hi >| force.txt", ["/s/force.txt"]),
                                 ("echo hi >|force.txt", ["/s/force.txt"]),
                                 ("echo hi | tee log", ["/s/log"]),
                                 ("echo ok > my\\ notes.txt", ["/s/my notes.txt"]),
                                 ("echo ok > 'part'2.txt", ["/s/part2.txt"]),
                                 ("echo ok > 'full name.txt'", ["/s/full name.txt"]),
                                 ("(echo hi > out.txt)", ["/s/out.txt"]),
                                 ("(echo hi | tee log)", ["/s/log"]),
                                 ("echo hi > out.txt # don't", ["/s/out.txt"]),
                                 ("echo hi > issue#2.txt", ["/s/issue#2.txt"]),
                                 ("cp a.txt b.txt", ["/s/b.txt"]),
                                 ("mv a.txt b.txt", ["/s/b.txt"]),
                                 ("cp -r src dest", ["/s/dest"]),
                                 ("cp -t out a.txt b.txt", ["/s/out"])):
            self.assertEqual(files_written(command, "/s"), written, command)

    def test_reads_and_quoted_arrows_are_not_writes(self):
        for command in (f"cat {FILE}", f"sed -n '1,5p' {FILE}", f"cat {FILE} 2>&1", f"cat {FILE} > /dev/null",
                        "echo 'a > b'", "echo 'a >| b'", 'echo "a >| b"',
                        "echo hi # > ghost.txt",
                        "cmd >&2", "echo 'unclosed", "grep -n '>' /a/x.html",
                        "cat <<< 'here > string'"):
            self.assertEqual(files_written(command, "/s"), [], command)


if __name__ == "__main__":
    unittest.main()
