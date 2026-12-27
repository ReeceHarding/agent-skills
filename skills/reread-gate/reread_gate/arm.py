"""SessionStart after a compaction: write the reread file and close the gate."""
import os

from reread_gate import report, state

NOTICE = """This chat was just compacted, so you are working from a summary and have lost the exact words.
reread-gate blocks every other tool call until you have read these, in full (in pieces if long):
{files}
The first one is built from the real transcript. Read it now, before anything else."""


def own_transcript(session, event):
    """A subagent's own transcript when it exists, else the event's transcript_path (the main session's)."""
    path = str(event.get("transcript_path") or "")
    if path and session.agent_id:
        stem = path[:-len(".jsonl")] if path.endswith(".jsonl") else path
        own = os.path.join(stem, "subagents", f"agent-{session.agent_id}.jsonl")
        if os.path.isfile(own):
            return own
    return path


def extra_files(event):
    """The files in REREAD_GATE_FILES that exist. Relative names start at the project folder."""
    base = os.environ.get("CLAUDE_PROJECT_DIR") or str(event.get("cwd") or "")
    found = []
    for name in os.environ.get("REREAD_GATE_FILES", "").split(os.pathsep):
        path = os.path.join(base, os.path.expanduser(name.strip()))
        if name.strip() and os.path.isfile(path):
            found.append(os.path.realpath(path))
    return found


def arm(session, event):
    """Return the text to show the agent. Raises when there is nothing to reread, which leaves the gate open."""
    transcript = own_transcript(session, event)
    text = report.build(transcript)
    state.write(session.report_path, text)
    state.prune(session.state_folder, keep_key=session.key)
    report_path = os.path.realpath(session.report_path)
    required = list(dict.fromkeys([report_path, *extra_files(event)]))
    session.save({"open": True, "required": required, "unread": required, "blocked": 0, "stop_blocked": False})
    state.log(session.key, f"armed; {len(required)} file(s) to read")
    return NOTICE.format(files="\n".join(f"  {path}" for path in required))
