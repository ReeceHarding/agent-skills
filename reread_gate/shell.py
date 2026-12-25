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


def lines_read(line, cwd):
    """(path, first, last) for each file files_read finds: the lines printed, counted from 1.

    last is None for the end of the file. A negative first counts back from the end (tail -n 20).
    A file printed by bytes (head -c) gets an empty span, since which lines it covers is unknown."""
    if not files_read(line, cwd):
        return []
    found = []
    for command in commands(line):
        if CD.fullmatch(command):
            cwd = os.path.join(cwd, os.path.expanduser(shlex.split(command)[1]))
            continue
        words = shlex.split(command)
        if SED.fullmatch(command):
            start, _, end = words[2].rstrip("p").partition(",")
            span = (int(start), None if end == "$" else int(end or start))
            found += [(os.path.join(cwd, os.path.expanduser(word)), *span) for word in words[3:]]
        elif PRINT.fullmatch(command):
            span, names = _span(words[0], words[1:])
            found += [(os.path.join(cwd, os.path.expanduser(word)), *span) for word in names]
    return found


def _span(tool, args):
    """The lines cat, head or tail prints, and the file names it was given."""
    count, by_bytes, names, at = "10", False, [], 0
    while at < len(args):
        word = args[at]
        if word in ("-n", "-c", "--lines", "--bytes") and at + 1 < len(args):
            count, by_bytes, at = args[at + 1], word in ("-c", "--bytes"), at + 1
        elif re.fullmatch(r"-[nc]\+?\d+|--(?:lines|bytes)=\+?\d+", word):
            count, by_bytes = word.split("=")[-1].lstrip("-nc"), "c" in word[:3] or "bytes" in word
        elif re.fullmatch(r"-\d+", word):
            count = word[1:]
        elif not word.startswith("-"):
            names.append(word)
        at += 1
    if tool == "cat":
        return (1, None), names
    if by_bytes or not count.lstrip("+").isdigit():
        return (1, 0), names
    if tool == "head":
        return (1, int(count)), names
    return ((int(count), None) if count.startswith("+") else (-int(count), None)), names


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
