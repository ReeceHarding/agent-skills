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
SPLIT = re.compile(r"""("[^"\n]*"|'[^'\n]*')|(&&|\|\||[;\n]|(?<!>)\|)""")
REDIRECTS = {">", ">>", ">|", "&>", "&>>"}
HERE_DOCUMENT = re.compile(r"""(?<!<)<<(?!<)(-?)[ \t]*(?:'([^'\n]*)'|"([^"\n]*)"|\\?([^\s;&|<>()'"]+))""")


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
    # A || chain runs only one side, so no file in it can be credited.
    if any(match.group(2) == "||" for match in SPLIT.finditer(line)):
        return []
    found = []
    for command in commands(line):
        if SED.fullmatch(command) or PRINT.fullmatch(command):
            found += [os.path.join(cwd, os.path.expanduser(word)) for word in shlex.split(command)[1:]]
        elif CD.fullmatch(command):
            cwd = os.path.join(cwd, os.path.expanduser(shlex.split(command)[1]))
        elif not PLAIN.fullmatch(command):
            return []
    return found


def _tokenize(command):
    """Split one shell command preserving quotes, backslash escapes, and redirect operators."""
    tokens, buf, i, n = [], [], 0, len(command)
    quote = None
    while i < n:
        ch = command[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < n:
                i += 1
                buf.append(command[i])
            elif ch == quote:
                quote = None
            i += 1
        elif ch in ("'", '"'):
            quote = ch
            buf.append(ch)
            i += 1
        elif ch == "\\" and i + 1 < n:
            buf.append(ch)
            buf.append(command[i + 1])
            i += 2
        elif ch.isspace():
            if buf:
                tokens.append("".join(buf))
                buf = []
            i += 1
        elif ch == "#" and not buf:
            break
        elif ch in "()":
            if buf:
                tokens.append("".join(buf))
                buf = []
            i += 1
        elif ch in "<>&|":
            if buf:
                tokens.append("".join(buf))
                buf = []
            start = i
            while i < n and command[i] in "<>&|":
                i += 1
            tokens.append(command[start:i])
        else:
            buf.append(ch)
            i += 1
    if quote:
        raise ValueError("No closing quotation")
    if buf:
        tokens.append("".join(buf))
    return tokens


def files_written(line, cwd=""):
    """Files a Bash command writes with >, >>, tee or sed -i. Reading a file does not count."""
    found = []
    for command in commands(_without_here_documents(line)):
        if CD.fullmatch(command):
            cwd = os.path.join(cwd, os.path.expanduser(shlex.split(command)[1]))
            continue
        try:
            # Keep quotes so a quoted '>' is not taken for a redirect, and keep escaped spaces & adjacent quotes glued.
            tokens = _tokenize(command)
        except ValueError:
            continue
        words, at = [], 0
        while at < len(tokens):
            token = tokens[at]
            if set(token) <= set("<>&|") and set(token) & set("<>"):
                if words and words[-1].isdigit():
                    words.pop()  # the file descriptor of 2> or 1>>
                if token in REDIRECTS:  # <, >&2 and the like read or duplicate, and write no file
                    found += [os.path.join(cwd, _unquote(word)) for word in tokens[at + 1:at + 2]]
                at += 2
            else:
                words.append(_unquote(token))
                at += 1
        if words and words[0] == "tee":
            found += [os.path.join(cwd, word) for word in words[1:] if word and not word.startswith("-")]
        elif words and words[0] == "sed" and any(_in_place(word) for word in words[1:]):
            found += [os.path.join(cwd, word) for word in _sed_files(words[1:])]
        elif words and words[0] in ("cp", "mv"):
            found += [os.path.join(cwd, word) for word in _copy_dest(words[1:])]
    return [path for path in found if path and not path.startswith("/dev/")]


def _without_here_documents(line):
    """The command line without the text of its here-documents; what comes after each one stays."""
    kept, lines = [], iter(line.split("\n"))
    for text in lines:
        kept.append(text)
        for match in HERE_DOCUMENT.finditer(text):
            delimiter = next(group for group in match.groups()[1:] if group is not None)
            for body in lines:
                if (body.lstrip("\t") if match.group(1) else body) == delimiter:
                    break
    return "\n".join(kept)


def _unquote(word):
    """A shell word with its quotes removed, or as it is when its quotes do not close."""
    try:
        parts = shlex.split(word)
    except ValueError:
        return word
    return parts[0] if len(parts) == 1 else word


def _in_place(word):
    return word == "--in-place" or word.startswith("--in-place=") or (
        word.startswith("-") and not word.startswith("--") and "i" in word[1:])


def _copy_dest(args):
    """The destination operand of a cp or mv command."""
    operands, target, skip = [], None, False
    for word in args:
        if skip:
            target, skip = word, False
        elif word in ("-t", "--target-directory"):
            skip = True
        elif word.startswith("--target-directory="):
            target = word.split("=", 1)[1]
        elif word.startswith("-") and word != "-":
            pass
        elif word:
            operands.append(word)
    if target:
        return [target]
    return [operands[-1]] if len(operands) >= 2 else []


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
