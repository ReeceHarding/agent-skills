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


def lines_read(line, cwd, count=None):
    """(path, first, last) for each file files_read finds: the lines printed, counted from 1.

    last is None for the end of the file. A negative first counts back from the end (tail -n 20).
    A file printed by bytes (head -c), or into a pipe (cat f | head -1), gets an empty span, since
    which lines reach the reader is unknown. count(path) gives a file's number of lines, or None;
    sed needs it to tell which lines of a second file it printed, as it numbers the files as one."""
    if not files_read(line, cwd):
        return []
    found = []
    for command, piped in _with_pipes(line):
        if CD.fullmatch(command):
            cwd = os.path.join(cwd, os.path.expanduser(shlex.split(command)[1]))
            continue
        words = shlex.split(command)
        if SED.fullmatch(command):
            start, _, end = words[2].rstrip("p").partition(",")
            spans = _sed_spans(int(start), None if end == "$" else int(end or start),
                               [os.path.join(cwd, os.path.expanduser(word)) for word in words[3:]], count)
        elif PRINT.fullmatch(command):
            span, names = _span(words[0], words[1:])
            spans = [(os.path.join(cwd, os.path.expanduser(word)), *span) for word in names]
        else:
            continue
        found += [(path, 1, 0) if piped else (path, first, last) for path, first, last in spans]
    return found


def _with_pipes(line):
    """The single commands of one Bash call, each with whether its output goes into a pipe."""
    line = QUIET.sub("", line)
    parts, start = [], 0
    for match in SPLIT.finditer(line):
        if not match.group(1):
            parts.append((line[start:match.start()].strip(), match.group(0) == "|"))
            start = match.end()
    parts.append((line[start:].strip(), False))
    return [(command, piped) for command, piped in parts if command]


def _sed_spans(start, end, paths, count):
    """sed -n 'a,bp' numbers the lines of all its files as one stream; give each file its own part."""
    spans, offset = [], 0
    for path in paths:
        if offset is None:  # an earlier file could not be counted: claim nothing
            spans.append((path, 1, 0))
            continue
        spans.append((path, max(1, start - offset), None if end is None else end - offset))
        if len(paths) > 1:
            size = count(path) if count else None
            offset = None if size is None else offset + size
    return spans


def _span(tool, args):
    """The lines cat, head or tail prints, and the file names it was given."""
    if tool == "cat":  # no option of cat takes a value, so the word after -n is a file
        return (1, None), [word for word in args if not word.startswith("-")]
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
    if by_bytes or not count.lstrip("+").isdigit() or int(count.lstrip("+")) == 0:  # tail -n 0 prints nothing
        return (1, 0), names
    if tool == "head":
        return (1, int(count)), names
    return ((int(count), None) if count.startswith("+") else (-int(count), None)), names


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
