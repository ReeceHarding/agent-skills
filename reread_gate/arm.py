"""SessionStart after a compaction: write the reread file and close the gate."""
import os

from reread_gate import report, state

NOTICE = """This chat was just compacted, so you are working from a summary and have lost the exact words.
reread-gate blocks every other tool call until you have read these, in full (in pieces if long):
{files}
The first {built} built from the real transcript. Read {it} now, before anything else."""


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
    pieces = report.parts(report.build(transcript))
    own = []
    for number, piece in enumerate(pieces, 1):
        state.write(session.part_path(number), piece)
        own.append(os.path.realpath(session.part_path(number)))
    stale = len(pieces) + 1
    while os.path.exists(session.part_path(stale)):  # parts left from a longer reread before this one
        os.remove(session.part_path(stale))
        stale += 1
    required = [*own, *extra_files(event)]
    session.save({"open": True, "required": required, "unread": required, "own": own,
                  "blocked": 0, "stop_blocked": False})
    state.log(session.key, f"armed; {len(required)} file(s) to read")
    built, it = ("one is", "it") if len(own) == 1 else (f"{len(own)} are parts of one file", "them")
    return NOTICE.format(files="\n".join(f"  {path}" for path in required), built=built, it=it)
