"""Which files a Bash command reads, when reading is all it does, and which files it writes."""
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
REDIRECTS = {">", ">>", ">|", "&>", "&>>"}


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


def files_written(line, cwd=""):
    """Files a Bash command writes with >, >>, tee or sed -i. Reading a file does not count."""
    heredoc = line.find("<<")
    if heredoc >= 0 and "\n" in line[heredoc:]:
        line = line[:line.index("\n", heredoc)]  # the lines after it are the here-document's text
    found = []
    for command in commands(line):
        if CD.fullmatch(command):
            cwd = os.path.join(cwd, os.path.expanduser(shlex.split(command)[1]))
            continue
        try:
            lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
            lexer.whitespace_split = True
            tokens = list(lexer)
        except ValueError:
            continue
        words, at = [], 0
        while at < len(tokens):
            if tokens[at] in REDIRECTS:
                if words and words[-1].isdigit():
                    words.pop()  # the file descriptor of 2> or 1>>
                found += [os.path.join(cwd, word) for word in tokens[at + 1:at + 2]]
                at += 2
            else:
                words.append(tokens[at])
                at += 1
        if words and words[0] == "tee":
            found += [os.path.join(cwd, word) for word in words[1:] if word and not word.startswith("-")]
        elif words and words[0] == "sed" and any(_in_place(word) for word in words[1:]):
            found += [os.path.join(cwd, word) for word in _sed_files(words[1:])]
    return [path for path in found if path and not path.startswith("/dev/")]


def _in_place(word):
    return word == "--in-place" or word.startswith("--in-place=") or (
        word.startswith("-") and not word.startswith("--") and "i" in word[1:])


def _sed_files(args):
    """The files of a sed command: every operand after the script, or every operand when -e or -f gives it."""
    operands, scripted, skip = [], False, False
    for word in args:
        if skip:
            skip = False
        elif word in ("-e", "-f", "--expression", "--file"):
            scripted, skip = True, True
        elif word.startswith(("--expression=", "--file=")):
            scripted = True
        elif word.startswith("-") and word != "-":
            pass
        elif word:
            operands.append(word)
    return operands if scripted else operands[1:]
