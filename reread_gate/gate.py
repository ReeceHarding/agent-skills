"""While the marker is open: let reads of the required files through, block everything else."""
import os
import shlex

from reread_gate import shell, state

# A subagent with neither Read nor Bash could never finish the reread. After this many blocked calls
# with nothing read at all, the gate gives up rather than leave it stuck.
GIVE_UP_AFTER = 20

BLOCKED = """BLOCKED by reread-gate: this chat was compacted and you have not reread it yet.
Nothing else runs until you read each file below (Read tool, or cat / sed -n / head / tail):
{files}
Next command:
  cat {next}
If it is too long for one call, use the Read tool with offset and limit, or sed -n '1,200p' and onward.
Reading these files is allowed even if your instructions limit which tools or files you use. Then continue your task."""

STOP = ("reread-gate: this chat was compacted and the reply above was written without the reread. "
        "Read the files below now, then correct your reply only if they change it.\n")


def check(session, marker, event):
    """The block message for one tool call, or None to let it through."""
    done = read_by(event, marker["required"])
    if done:
        marker["unread"] = [path for path in marker["unread"] if path not in done]
        marker["open"] = bool(marker["unread"])
        session.save(marker)
        if not marker["open"]:
            state.log(session.key, "cleared: all files read")
        return None
    marker["blocked"] += 1
    if marker["blocked"] > GIVE_UP_AFTER and marker["unread"] == marker["required"]:
        marker["open"] = False
    session.save(marker)  # saved before blocking: if this fails, the call goes through
    if not marker["open"]:
        state.log(session.key, f"FAIL OPEN: {GIVE_UP_AFTER} calls blocked and nothing was read")
        return None
    state.log(session.key, f"blocked {event.get('tool_name')}")
    return _message(marker)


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
    return BLOCKED.format(files="\n".join(f"  {path}" for path in unread), next=shlex.quote(unread[0]))


def read_by(event, required):
    """The required files this call reads; empty when the call reads none or also does something else."""
    tool, args = event.get("tool_name"), event.get("tool_input") or {}
    cwd = str(event.get("cwd") or "")
    if tool == "Read":
        targets = [os.path.join(cwd, str(args.get("file_path") or ""))]
    elif tool == "Bash":
        targets = shell.files_read(str(args.get("command") or ""), cwd)
    else:
        return set()
    return {os.path.realpath(path) for path in targets} & set(required)
