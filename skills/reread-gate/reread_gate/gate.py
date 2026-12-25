"""While the marker is open: let reads of the required files through, block everything else.

A read is let through before the tool runs and counted only after it succeeded, so a denied
or failed read never opens the gate.
"""
import os

from reread_gate import shell, state

# A subagent with neither Read nor Bash could never finish the reread. After this many blocked calls
# with no new file read, the gate gives up rather than leave it stuck.
GIVE_UP_AFTER = 20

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
    """After a tool call that succeeded: count the required files it read."""
    done = read_by(event, marker["unread"])
    if not done:
        return
    marker["unread"] = [path for path in marker["unread"] if path not in done]
    marker["open"] = bool(marker["unread"])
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
    unread = marker["unread"]
    return BLOCKED.format(files="\n".join(f"  {path}" for path in unread), next=unread[0])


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
