"""Build the reread file: the user's latest messages first and whole, then the agent's recent work.

The size limits keep the token cost of one reread bounded. The user's own latest messages are never cut.
"""
import os
import shlex

from reread_gate import transcript

LAST = 10             # user messages shown whole, and latest messages from agents or briefs
BRIEF_MAX = 20_000    # characters kept of the first brief or of one of your replies
OTHER_MAX = 1_000     # characters kept of a later message from another agent
REPLIES_MAX = 4_000   # bytes of your newest replies
OLDER_MAX = 6_000     # bytes of one-line summaries of older messages
LINE_MAX = 100        # characters in one such line
FILES_MAX = 20        # newest files listed


def _env_int(name, default, minimum=1):
    """Read a positive integer setting from os.environ, falling back to default on bad values."""
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return value if value >= minimum else default


def build(path):
    """The reread file text. Raises when the transcript is missing or holds no message."""
    last = _env_int("REREAD_GATE_LAST", LAST)
    replies_max = _env_int("REREAD_GATE_REPLIES_MAX", REPLIES_MAX)
    older_max = _env_int("REREAD_GATE_OLDER_MAX", OLDER_MAX)
    files_max = _env_int("REREAD_GATE_FILES_MAX", FILES_MAX)
    sent, replies, files = _collect(path)
    if not sent:
        raise ValueError(f"no messages in {path!r}")
    theirs = [m for m in sent if m[0] == transcript.USER][-last:]
    others = [m for m in sent if m[0] != transcript.USER and (m in sent[-last:] or m is sent[0])]
    rest = [m for m in sent if m not in theirs and m not in others]
    older = _newest([f"- {when} {' '.join(body.split())[:LINE_MAX]}\n" for _, body, when in rest], older_max)
    newest_replies = _newest([_block(m, BRIEF_MAX) for m in replies], replies_max)
    if replies and not newest_replies:
        newest_replies = [_fit_utf8(replies[-1], replies_max)]
    listing = "".join(f"- {verb} {name}\n" for name, verb in files[:files_max])
    return "".join([
        "# Reread after compaction\n",
        f"This is NOT the whole chat. The user's last {len(theirs)} messages are whole. "
        f"{len(older)} of {len(rest)} older messages show their first {LINE_MAX} characters.\n",
        f"Full transcript: {path}\nSearch it: grep -n 'words' {shlex.quote(path)} | cut -c1-600\n",
        "\n## THE USER'S LATEST MESSAGES, newest first\n",
        "".join(_block(m, len(m[1])) for m in reversed(theirs)) or "None: only agents wrote in this thread.\n",
        "\n## YOUR NEWEST REPLIES\n", "".join(newest_replies),
        f"\n## FILES WORKED ON, newest first, {len(files)} in all\n", listing,
        "\n## FROM AGENTS AND BRIEFS: the first message and the latest\n",
        "".join(_block(m, BRIEF_MAX if m is sent[0] else OTHER_MAX) for m in others),
        "\n## OLDER MESSAGES, first characters only\n", "".join(older),
    ])


def _collect(path):
    """(messages sent to the agent, its replies, files worked on newest first). A repeated message counts once."""
    sent, replies, files, calls, failed_ids = {}, {}, {}, [], set()
    for record in transcript.records(path):
        found = transcript.message(record)
        if found:
            kind = replies if found[0] == transcript.AGENT else sent
            key = (found[0], found[1])
            kind.pop(key, None)
            kind[key] = found
        for call_id, name, verb in transcript.file_calls(record):
            calls.append((call_id, name, verb))
        for call_id, is_error in transcript.tool_results(record):
            if is_error:
                failed_ids.add(call_id)
    # Calls without a matching error result (including legacy transcripts without tool_result records) remain listed.
    for call_id, name, verb in calls:
        if call_id is not None and call_id in failed_ids:
            continue
        files[name] = "changed" if files.pop(name, "") == "changed" else verb
    return list(sent.values()), list(replies.values()), list(reversed(files.items()))


def _block(message, limit):
    who, body, when = message
    if len(body) > limit:
        half = limit // 2
        body = f"{body[:half]}\n[... {len(body) - limit} characters cut ...]\n{body[-half:]}"
    return f"\n### {who} {when}\n{body}\n"


def _fit_utf8(message, budget):
    """A marked excerpt of one reply that fits in budget UTF-8 bytes, including its heading."""
    who, body, when = message
    head = f"\n### {who} {when}\n"
    marker = "\n[... truncated to fit reply budget ...]\n"
    room = budget - len((head + marker + "\n").encode("utf-8", "replace"))
    if room <= 0:
        return head.encode("utf-8", "replace")[:budget].decode("utf-8", "ignore")
    encoded = body.encode("utf-8", "replace")
    excerpt = encoded[:room].decode("utf-8", "ignore")
    return f"{head}{excerpt}{marker}\n"


def _newest(entries, budget):
    """The newest entries that fit in the byte budget, oldest first."""
    kept, used = [], 0
    for entry in reversed(entries):
        used += len(entry.encode("utf-8", "replace"))
        if used > budget:
            break
        kept.append(entry)
    return kept[::-1]
