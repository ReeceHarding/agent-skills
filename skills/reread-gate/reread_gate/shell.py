"""Which files a Bash command reads, when reading is all it does."""
import os
import re
import shlex

ARG = r"""(?:[\w@%+=:,./~-]+|'[^']*'|"[^"$`\\]*")"""
PATH_ARG = r"""(?!['"]?-)""" + ARG  # sed must not take a later option such as -i
SED = re.compile(r"sed[ \t]+-n[ \t]+(['\"]?)\d+(?:,(?:\d+|\$))?p\1(?:[ \t]+" + PATH_ARG + r")+")
PRINT = re.compile(r"(?!tail\b.*[ \t]-(?:\w*[fF]|-follow|-retry))(?:cat|head|tail)(?:[ \t]+" + ARG + r")+")
CD = re.compile(r"cd[ \t]+" + ARG)
PLAIN = re.compile(r"(?:ls|wc|cut|date|echo|true)(?:[ \t]+" + ARG + r")*")  # harmless alongside a read
QUIET = re.compile(r"[ \t]+2>(?:&1|/dev/null)(?=$|[\s;|&])")
SPLIT = re.compile(r"""("[^"\n]*"|'[^'\n]*')|(?:&&|\|\||[;|\n])""")


def commands(line):
    """The single commands of one Bash call, split outside quotes."""
    line = QUIET.sub("", line)
    parts, start = [], 0
    for match in SPLIT.finditer(line):
        if not match.group(1):
            parts.append(line[start:match.start()])
            start = match.end()
    return [part.strip() for part in (*parts, line[start:]) if part.strip()]


def files_read(line, cwd):
    """Paths named by cat, head, tail or sed -n. Empty if any command could write or run something else."""
    found = []
    for command in commands(line):
        if SED.fullmatch(command) or PRINT.fullmatch(command):
            found += [os.path.join(cwd, os.path.expanduser(word)) for word in shlex.split(command)[1:]]
        elif CD.fullmatch(command):
            cwd = os.path.join(cwd, os.path.expanduser(shlex.split(command)[1]))
        elif not PLAIN.fullmatch(command):
            return []
    return found
