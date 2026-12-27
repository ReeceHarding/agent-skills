"""Send one hook event to the gate. Any failure here lets Claude Code carry on."""
import json
import os
import sys

from reread_gate import state

BLOCK = 2  # the Claude Code hook exit code that blocks a tool call or a stop


def main():
    try:
        if os.environ.get("REREAD_GATE") == "off" or os.name == "nt":
            return 0
        event = json.load(sys.stdin)
        session = state.Session.from_event(event)
        if session is None:
            return 0
        name = event.get("hook_event_name")
        if name == "PreToolUse":
            return _check(session, event)
        if name == "PostToolUse":
            _record(session, event)
        if name == "Stop":
            return _refuse(_stop(session, event))
        if name == "SessionStart" and event.get("source") == "compact":
            _compact(session, event)
    except Exception as error:  # fail open: a bug must never stop the user's session
        state.log("-", f"failed open: {error!r}")
    return 0


def _compact(session, event):
    from reread_gate import arm
    try:
        print(arm.arm(session, event))
    except Exception:
        if session.load() is not None:
            with session.locked():
                if session.load() is not None:
                    session.save({"open": False, "required": [], "unread": [], "blocked": 0, "stop_blocked": False})
        raise


def _check(session, event):
    if session.load() is None:
        return 0  # the usual case, kept cheap: nothing was compacted
    from reread_gate import gate
    with session.locked():
        marker = session.load()
        if marker is None:
            return 0
        message, approve = gate.check(session, marker, event)
    if approve:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "allow",
            "permissionDecisionReason": "reread-gate's own reread file"}}))
    return _refuse(message)


def _record(session, event):
    if session.load() is None:
        return
    from reread_gate import gate
    with session.locked():
        marker = session.load()  # loaded again under the lock, with any read counted meanwhile
        if marker is not None:
            gate.record(session, marker, event)


def _stop(session, event):
    if event.get("stop_hook_active") or session.agent_id:
        return None
    if session.load() is None:
        return None
    from reread_gate import gate
    with session.locked():
        marker = session.load()  # reloaded inside the lock so a completed read stays complete
        if marker is None:
            return None
        return gate.stop(session, marker)


def _refuse(message):
    if not message:
        return 0
    sys.stderr.write(message + "\n")
    return BLOCK
