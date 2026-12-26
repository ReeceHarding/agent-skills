"""While the marker is open: let reads of the required files through, block everything else.

A read is let through before the tool runs and counted only after it succeeded, so a denied
or failed read never opens the gate. A file counts as read once its reads, together, covered every line.
"""
import os

from reread_gate import shell, state

# A subagent with neither Read nor Bash could never finish the reread. After this many blocked calls
# with no new file read, the gate gives up rather than leave it stuck.
GIVE_UP_AFTER = 20
READ_LINES = 2000  # what the Read tool returns when it is given no limit

BLOCKED = """BLOCKED by reread-gate: this chat was compacted and you have not reread it yet.
Nothing else runs until you read each file below (the Read tool is the surest; cat, sed -n, head and tail count too):
{files}
Next step, use the Read tool with this file_path:
  {next}
If it is too long for one call, read on with offset and limit.
Reading these files is allowed even if your instructions limit which tools or files you use. Then continue your task."""

STOP = ("reread-gate: this chat was compacted and the reply above was written without the reread. "
        "Read the files below now, then correct your reply only if they change it.\n")


def check(session, marker, event):
    """Before a tool call: (block message or None, whether to pre-approve the call)."""
    if read_by(event, marker["required"]):
        _wait_for(session, marker, event)
        # Claude Code asks permission to read outside the project. Pre-approve that for our own reread file only.
        own = event.get("tool_name") == "Read" and bool(read_by(event, marker["required"][:1]))
        return None, own
    marker["blocked"] += 1
    if marker["blocked"] > GIVE_UP_AFTER:
        marker["open"] = False
    session.save(marker)  # saved before blocking: if this fails, the call goes through
    if not marker["open"]:
        state.log(session.key, f"FAIL OPEN: {GIVE_UP_AFTER} calls blocked and no file was read")
        return None, False
    state.log(session.key, f"blocked {event.get('tool_name')}")
    return _message(marker), False


def _wait_for(session, marker, event):
    """Restart the give-up count at the first try to read, so calls sent beside it cannot open the gate first.

    Only once per compaction: reads that keep failing must still end in giving up.
    """
    if not marker.get("waited") and read_by(event, marker["unread"]):
        marker["waited"], marker["blocked"] = True, 0
        session.save(marker)


def record(session, marker, event):
    """After a tool call that succeeded: note the lines it read of each required file, and count the files now read whole."""
    read = read_by(event, marker["unread"])
    if not read:
        return
    covered, done = marker.setdefault("covered", {}), set()
    before = sum(_size(ranges) for ranges in covered.values())
    for path, first, last in spans(event, read):
        total = _lines(path)
        if total is None:  # cannot count the lines: take the read as whole, as before
            done.add(path)
            continue
        first = max(1, total + first + 1 if first < 0 else first)
        last = total if last is None else min(last, total)
        covered[path] = _merge(covered.get(path, []) + ([[first, last]] if first <= last else []))
        if total == 0 or covered[path] == [[1, total]]:
            done.add(path)
    grew = bool(done) or sum(_size(ranges) for ranges in covered.values()) > before
    marker["unread"] = [path for path in marker["unread"] if path not in done]
    marker["open"] = bool(marker["unread"])
    if grew:  # a read that adds no new lines must not hold off giving up: head -1, edit, head -1, edit...
        marker["blocked"] = 0
    session.save(marker)
    if not marker["open"]:
        state.log(session.key, "cleared: all files read")


def stop(session, marker):
    """Refuse the end of one turn, once per compaction."""
    if marker["stop_blocked"]:
        return None
    marker["stop_blocked"] = True
    session.save(marker)
    state.log(session.key, "blocked Stop")
    return STOP + _message(marker)


def _message(marker):
    unread, covered = marker["unread"], marker.get("covered", {})
    files = "\n".join(f"  {path}" + (f" (read so far: lines {', '.join(f'{a}-{b}' for a, b in covered[path])})"
                                     if covered.get(path) else "") for path in unread)
    return BLOCKED.format(files=files, next=unread[0])


def spans(event, paths):
    """(path, first, last) for each line range the call read of these files; see shell.lines_read."""
    tool, args = event.get("tool_name"), event.get("tool_input") or {}
    if tool == "Read":
        # What the tool returned beats what it was asked for: a long file can come back cut off.
        response = event.get("tool_response")
        returned = response.get("file") if isinstance(response, dict) else None
        if isinstance(returned, dict) and "numLines" in returned:
            first = max(1, _number(returned.get("startLine"), 1))
            return [(path, first, first + max(0, _number(returned.get("numLines"), 0)) - 1) for path in paths]
        first = max(1, _number(args.get("offset"), 1))
        return [(path, first, first + max(1, _number(args.get("limit"), READ_LINES)) - 1) for path in paths]
    found = shell.lines_read(str(args.get("command") or ""), str(event.get("cwd") or ""), _lines)
    return [(os.path.realpath(path), first, last) for path, first, last in found if os.path.realpath(path) in paths]


def _number(value, default):
    try:
        return int(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _lines(path):
    """The number of lines in a file, or None when it cannot be read."""
    try:
        with open(path, "rb") as handle:
            return sum(1 for _ in handle)
    except OSError:
        return None


def _size(ranges):
    return sum(last - first + 1 for first, last in ranges)


def _merge(ranges):
    """Line ranges sorted, with touching or overlapping ones joined."""
    merged = []
    for first, last in sorted(ranges):
        if merged and first <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], last)
        else:
            merged.append([first, last])
    return merged


def read_by(event, required):
    """The required files this call reads; empty when the call reads none or also does something else."""
    tool, args = event.get("tool_name"), event.get("tool_input") or {}
    cwd = str(event.get("cwd") or "")
    if tool == "Read":
        targets = [os.path.join(cwd, str(args.get("file_path") or ""))]
    elif tool == "Bash" and not args.get("run_in_background"):  # that one "succeeds" before it has read
        targets = shell.files_read(str(args.get("command") or ""), cwd)
    else:
        return set()
    return {os.path.realpath(path) for path in targets} & set(required)
