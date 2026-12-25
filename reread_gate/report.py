"""Build the reread file: the user's latest messages first and whole, then the agent's recent work.

The size limits keep the token cost of one reread bounded. The user's own latest messages are never cut.
"""
import shlex

from reread_gate import transcript

LAST = 10             # user messages shown whole, and latest messages from agents or briefs
BRIEF_MAX = 20_000    # characters kept of the first brief or of one of your replies
OTHER_MAX = 1_000     # characters kept of a later message from another agent
REPLIES_MAX = 4_000   # bytes of your newest replies
OLDER_MAX = 6_000     # bytes of one-line summaries of older messages
LINE_MAX = 100        # characters in one such line
FILES_MAX = 20        # newest files listed
PART_CHARS = 60_000   # characters in one part of the reread file, so one Read call returns it whole
PART_LINES = 1_500    # lines in one part; a Read call returns 2,000 lines unless told otherwise


def build(path):
    """The reread file text. Raises when the transcript is missing or holds no message."""
    sent, replies, files = _collect(path)
    if not sent:
        raise ValueError(f"no messages in {path!r}")
    theirs = [m for m in sent if m[0] == transcript.USER][-LAST:]
    others = [m for m in sent if m[0] != transcript.USER and (m in sent[-LAST:] or m is sent[0])]
    rest = [m for m in sent if m not in theirs and m not in others]
    older = _newest([f"- {when} {' '.join(body.split())[:LINE_MAX]}\n" for _, body, when in rest], OLDER_MAX)
    listing = "".join(f"- {verb} {name}\n" for name, verb in files[:FILES_MAX])
    return "".join([
        "# Reread after compaction\n",
        f"This is NOT the whole chat. The user's last {len(theirs)} messages are whole. "
        f"{len(older)} of {len(rest)} older messages show their first {LINE_MAX} characters.\n",
        f"Full transcript: {path}\nSearch it: grep -n 'words' {shlex.quote(path)} | cut -c1-600\n",
        "\n## THE USER'S LATEST MESSAGES, newest first\n",
        "".join(_block(m, len(m[1])) for m in reversed(theirs)) or "None: only agents wrote in this thread.\n",
        "\n## YOUR NEWEST REPLIES\n", "".join(_newest([_block(m, BRIEF_MAX) for m in replies], REPLIES_MAX)),
        f"\n## FILES WORKED ON, newest first, {len(files)} in all\n", listing,
        "\n## FROM AGENTS AND BRIEFS: the first message and the latest\n",
        "".join(_block(m, BRIEF_MAX if m is sent[0] else OTHER_MAX) for m in others),
        "\n## OLDER MESSAGES, first characters only\n", "".join(older),
    ])


def _collect(path):
    """(messages sent to the agent, its replies, files worked on newest first). A repeated message counts once."""
    sent, replies, files = {}, {}, {}
    for record in transcript.records(path):
        found = transcript.message(record)
        if found:
            kind = replies if found[0] == transcript.AGENT else sent
            kind.pop(found[1], None)
            kind[found[1]] = found
        for name, verb in transcript.files_touched(record):
            files[name] = "changed" if files.pop(name, "") == "changed" else verb
    return list(sent.values()), list(replies.values()), list(reversed(files.items()))


def _block(message, limit):
    who, body, when = message
    if len(body) > limit:
        half = limit // 2
        body = f"{body[:half]}\n[... {len(body) - limit} characters cut ...]\n{body[-half:]}"
    return f"\n### {who} {when}\n{body}\n"


def _newest(entries, budget):
    """The newest entries that fit in the byte budget, oldest first."""
    kept, used = [], 0
    for entry in reversed(entries):
        used += len(entry.encode("utf-8", "replace"))
        if used > budget:
            break
        kept.append(entry)
    return kept[::-1]


def parts(text):
    """The reread file cut into parts that each fit in one Read call. Joined, they are the text again."""
    pieces, current, size = [], [], 0
    for line in text.splitlines(keepends=True):
        if len(current) >= PART_LINES:
            pieces.append("".join(current))
            current, size = [], 0
        while len(line) > PART_CHARS:  # a long message on one line is cut inside the line
            room = PART_CHARS - size
            current.append(line[:room])
            pieces.append("".join(current))
            current, size, line = [], 0, line[room:]
        if current and size + len(line) > PART_CHARS:
            pieces.append("".join(current))
            current, size = [], 0
        current.append(line)
        size += len(line)
    if current:
        pieces.append("".join(current))
    return pieces or [text]
